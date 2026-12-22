"""linha_base.py — tempo de cada etapa do time-piloto, antes do primeiro agente (degrau 0).

Calcula o que dá para tirar do Jira e do Git. CI, release e manutenção dependem do
sistema de CI e de incidentes de cada ambiente e ficam para um módulo próprio.

| etapa         | de…                                           | até…                                   | item     |
|---------------|-----------------------------------------------|----------------------------------------|----------|
| ponta_a_ponta | issue criada                                  | último PR mesclado com a chave          | issue    |
| plan          | issue criada                                  | 1ª entrada num status de construção     | issue    |
| build         | 1ª entrada num status de construção           | 1º PR aberto com a chave                | issue    |
| review        | PR aberto                                     | última aprovação antes do merge         | PR       |

PR sem chave de issue no título ou na branch fica fora da ponta a ponta; a fração
fica no `resumo` (`fracao_pr_sem_chave`), para ir ao `ambiente/decisoes.md`. Os reverts da janela
também (`fracao_reverts`): são o ponto de partida da meta de qualidade.
"""

from . import git_api, jira, tempo


def _linha(item, etapa, inicio, fim, fonte):
    h = tempo.horas(inicio, fim)
    if h is None or h < 0:
        return None
    return {"item_id": item, "etapa": etapa, "inicio": inicio, "fim": fim, "horas_espera": h, "fonte": fonte}


def calcula(issues, prs, aprovacoes_por_pr, status_construcao):
    """(linhas, resumo). `prs` no formato de git_api; `aprovacoes_por_pr`: {pr_id: [aprovação]}."""
    construcao = {s.lower() for s in status_construcao}
    por_chave = {}
    sem_chave = 0
    mesclados = [p for p in prs if p.get("estado") == "mesclado"]
    for p in mesclados:
        chaves = git_api.chaves_de_issue(p)
        if not chaves:
            sem_chave += 1
        for c in chaves:
            por_chave.setdefault(c, []).append(p)

    linhas = []
    for i in issues:
        chave = i.get("key")
        criada = tempo.data(i.get("fields", {}).get("created"))
        entrada = next((tempo.data(q) for q, _, para in jira.transicoes_de_status(i)
                        if (para or "").lower() in construcao), None)
        dos_prs = por_chave.get(chave, [])
        ultimo_merge = max((tempo.data(p["mesclado"]) for p in dos_prs if p.get("mesclado")), default=None)
        primeiro_pr = min((tempo.data(p["criado"]) for p in dos_prs if p.get("criado")), default=None)
        linhas += [_linha(chave, "ponta_a_ponta", criada, ultimo_merge, "jira+git"),
                   _linha(chave, "plan", criada, entrada, "jira"),
                   _linha(chave, "build", entrada, primeiro_pr, "jira+git")]
    for p in mesclados:
        fim_merge = tempo.data(p.get("mesclado"))
        aprov = [tempo.data(a["quando"]) for a in aprovacoes_por_pr.get(p["id"], []) if a.get("quando")]
        aprov = [a for a in aprov if fim_merge is None or a <= fim_merge]
        linhas.append(_linha(p["id"], "review", tempo.data(p.get("criado")), max(aprov) if aprov else fim_merge, "git"))
    linhas = [l for l in linhas if l]
    reverts = [p for p in mesclados if git_api.eh_revert(p)]
    resumo = {"issues": len(issues), "prs_mesclados": len(mesclados),
              "fracao_pr_sem_chave": round(sem_chave / len(mesclados), 3) if mesclados else None,
              "reverts": len(reverts),
              "fracao_reverts": round(len(reverts) / len(mesclados), 3) if mesclados else None,
              "issues_com_pr": sum(1 for i in issues if i.get("key") in por_chave)}
    return linhas, resumo


def mediana_p85(valores):
    v = sorted(x for x in valores if x is not None)
    if not v:
        return None, None

    def q(p):
        k = (len(v) - 1) * p
        b = int(k)
        return round(v[b] + (v[min(b + 1, len(v) - 1)] - v[b]) * (k - b), 2)
    return q(0.5), q(0.85)


COLUNAS = [("item_id", "STRING"), ("etapa", "STRING"), ("inicio", "TIMESTAMP"), ("fim", "TIMESTAMP"),
           ("horas_espera", "DOUBLE"), ("fonte", "STRING"), ("data_carga", "TIMESTAMP")]
SCHEMA_DDL = ", ".join(f"{c} {t}" for c, t in COLUNAS)


def ddl(tabela):
    return f"CREATE TABLE IF NOT EXISTS {tabela} ({SCHEMA_DDL})"


def merge(tabela, origem):
    return (f"MERGE INTO {tabela} t USING {origem} s ON t.item_id = s.item_id AND t.etapa = s.etapa "
            f"WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
