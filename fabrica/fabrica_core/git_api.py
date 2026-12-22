"""git_api.py — PRs, aprovações e merges no GitHub e no Bitbucket Cloud.

Usado pela linha de base (degrau 0, E12) e pela conferência de aprovação (D14, E13).
Cada provedor devolve o mesmo formato:
  {id, titulo, branch, autor, criado, mesclado, estado, commit_merge, aprovacoes: [{autor, quando, commit}]}
Outro provedor (GitLab, Azure DevOps) entra como mais uma classe com os mesmos métodos.
"""

import re

LIMITE_PRS = 2000


def chaves_de_issue(pr, projeto):
    """Chaves de issue do projeto no título ou na branch do PR (meta de velocidade, degrau 0). Só do
    projeto: `UTF-8` e `ISO-8601` têm a mesma cara. Em branch, a chave costuma vir em minúsculas."""
    chave = re.compile(rf"(?<![A-Za-z0-9]){re.escape(projeto)}-[0-9]+(?![0-9])", re.I)
    return sorted({c.upper() for c in chave.findall(f"{pr.get('titulo', '')} {pr.get('branch', '')}")})


def _demais(desde):
    # Cortar calado mediria só os mais recentes.
    return ValueError(f"mais de {LIMITE_PRS} PRs fechados desde {desde}: diminua a janela")


def eh_revert(pr):
    """PR criado pelo botão de reverter do GitHub ou do Bitbucket (título ou branch). Revert feito
    à mão, com outro nome, não aparece aqui."""
    return bool(re.match(r'\s*revert\b[^\w]*["“]', pr.get("titulo") or "", re.I)
                or re.match(r"revert-", pr.get("branch") or "", re.I))


class GitHub:
    """`http` com base https://api.github.com (ou a do GitHub Enterprise) e token Bearer."""

    def __init__(self, http, dono, repo):
        self.http, self.prefixo = http, f"/repos/{dono}/{repo}"

    def _pr(self, p):
        return {"id": str(p["number"]), "titulo": p.get("title", ""), "branch": p.get("head", {}).get("ref", ""),
                "autor": (p.get("user") or {}).get("login", ""), "criado": p.get("created_at"),
                "mesclado": p.get("merged_at"), "estado": "mesclado" if p.get("merged_at") else p.get("state"),
                "commit_merge": p.get("merge_commit_sha"), "base": p.get("base", {}).get("ref", "")}

    def prs_fechados(self, desde):
        """PRs fechados (mesclados ou não) desde `desde` (ISO 8601). A API só ordena por atualização:
        vêm junto os que fecharam antes e receberam um comentário depois. Quem mede filtra pelo merge."""
        saida, pagina = [], 1
        while True:
            r = self.http.get(f"{self.prefixo}/pulls", {"state": "closed", "sort": "updated", "direction": "desc",
                                                         "per_page": 100, "page": pagina})
            if not r:
                return saida
            for p in r:
                if (p.get("updated_at") or "") < desde:
                    return saida
                saida.append(self._pr(p))
            if len(saida) > LIMITE_PRS:
                raise _demais(desde)
            pagina += 1

    def pr(self, numero):
        return self._pr(self.http.get(f"{self.prefixo}/pulls/{numero}"))

    def aprovacoes(self, numero):
        r = self.http.get(f"{self.prefixo}/pulls/{numero}/reviews", {"per_page": 100})
        return [{"autor": (v.get("user") or {}).get("login", ""), "quando": v.get("submitted_at"),
                 "commit": v.get("commit_id")} for v in r if v.get("state") == "APPROVED"]


class BitbucketCloud:
    """`http` com base https://api.bitbucket.org e token Bearer (access token do repo ou do workspace)."""

    def __init__(self, http, workspace, repo):
        self.http, self.prefixo = http, f"/2.0/repositories/{workspace}/{repo}"

    def _pr(self, p):
        estado = {"MERGED": "mesclado", "DECLINED": "fechado", "OPEN": "open", "SUPERSEDED": "fechado"}.get(p.get("state"), p.get("state"))
        return {"id": str(p["id"]), "titulo": p.get("title", ""), "branch": p.get("source", {}).get("branch", {}).get("name", ""),
                "autor": (p.get("author") or {}).get("nickname") or (p.get("author") or {}).get("display_name", ""),
                "criado": p.get("created_on"), "mesclado": p.get("closed_on") if p.get("state") == "MERGED" else None,
                "estado": estado, "commit_merge": (p.get("merge_commit") or {}).get("hash"),
                "base": p.get("destination", {}).get("branch", {}).get("name", "")}

    def prs_fechados(self, desde):
        """PRs MERGED e DECLINED fechados desde `desde`. O `closed_on`, que é a hora do merge, só vem
        em lista quando pedido em `fields`. O `updated_on` muda a cada comentário e não serve."""
        saida, params = [], {"state": ["MERGED", "DECLINED"], "pagelen": 50, "sort": "-closed_on",
                             "q": f"closed_on >= {desde}", "fields": "+values.closed_on"}
        caminho = f"{self.prefixo}/pullrequests"
        while caminho:
            r = self.http.get(caminho, params)
            saida += [self._pr(p) for p in r.get("values", [])]
            if any(p["estado"] == "mesclado" and not p["mesclado"] for p in saida):
                raise ValueError("o Bitbucket não devolveu closed_on, a hora do merge: sem ela não há linha de base")
            if len(saida) > LIMITE_PRS:
                raise _demais(desde)
            proxima = r.get("next")
            caminho, params = (proxima.split("api.bitbucket.org", 1)[-1], None) if proxima else (None, None)
        return saida

    def pr(self, numero):
        return self._pr(self.http.get(f"{self.prefixo}/pullrequests/{numero}", {"fields": "+closed_on"}))

    def aprovacoes(self, numero):
        saida, caminho, params = [], f"{self.prefixo}/pullrequests/{numero}/activity", {"pagelen": 50}
        while caminho:
            r = self.http.get(caminho, params)
            for a in r.get("values", []):
                ap = a.get("approval")
                if ap:
                    saida.append({"autor": (ap.get("user") or {}).get("nickname") or (ap.get("user") or {}).get("display_name", ""),
                                  "quando": ap.get("date"), "commit": None})
            proxima = r.get("next")
            caminho, params = (proxima.split("api.bitbucket.org", 1)[-1], None) if proxima else (None, None)
        return saida


def provedor(nome, http, dono, repo):
    if nome == "github":
        return GitHub(http, dono, repo)
    if nome == "bitbucket_cloud":
        return BitbucketCloud(http, dono, repo)
    raise ValueError(f"provedor de Git não suportado: {nome} (use github ou bitbucket_cloud, ou acrescente uma classe)")
