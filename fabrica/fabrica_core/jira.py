"""jira.py — leitura de issue, comentário e busca por JQL no Jira Cloud (API REST v3).

O agente nunca usa estas funções (D3): quem lê é a tarefa de entrada, com token só
leitura, e quem comenta é o Job B, com o token do `<sp_entrega>`.
"""

import re

from . import sanitiza

CHAVE_RE = re.compile(r"^[A-Z][A-Z0-9]+-[0-9]+$")
CAMPOS = "summary,description,labels,status,created,creator,issuetype,resolutiondate"


def chave_valida(chave):
    return bool(CHAVE_RE.fullmatch(chave or ""))


def issue(http, chave, changelog=False):
    if not chave_valida(chave):
        raise ValueError(f"chave de issue inválida: {chave!r}")
    params = {"fields": CAMPOS}
    if changelog:
        params["expand"] = "changelog"
    return http.get(f"/rest/api/3/issue/{chave}", params)


def comentarios(http, chave):
    """Lista de {id, autor, conta, texto, criado}, do mais antigo para o mais novo."""
    saida, inicio = [], 0
    while True:
        r = http.get(f"/rest/api/3/issue/{chave}/comment", {"startAt": inicio, "maxResults": 100, "orderBy": "created"})
        for c in r.get("comments", []):
            autor = c.get("author", {})
            saida.append({"id": c.get("id"), "autor": autor.get("displayName", ""), "conta": autor.get("accountId", ""),
                          "texto": sanitiza.adf_para_texto(c.get("body")).strip(), "criado": c.get("created")})
        inicio += len(r.get("comments", []))
        if not r.get("comments") or inicio >= r.get("total", 0):
            return saida


def comenta(http, chave, texto_):
    """Comentário em texto simples (um parágrafo por linha), no formato ADF."""
    paragrafos = [{"type": "paragraph", "content": [{"type": "text", "text": linha}]} if linha else {"type": "paragraph"}
                  for linha in texto_.split("\n")]
    return http.post(f"/rest/api/3/issue/{chave}/comment", {"body": {"type": "doc", "version": 1, "content": paragrafos}})


def busca(http, jql, campos=CAMPOS, changelog=False, limite=5000):
    """Issues da JQL, paginando pelo nextPageToken do /search/jql."""
    saida, token = [], None
    while len(saida) < limite:
        corpo = {"jql": jql, "fields": campos.split(","), "maxResults": 100}
        if changelog:
            corpo["expand"] = "changelog"
        if token:
            corpo["nextPageToken"] = token
        r = http.post("/rest/api/3/search/jql", corpo)
        saida += r.get("issues", [])
        token = r.get("nextPageToken")
        if not token or r.get("isLast"):
            break
    return saida[:limite]


def transicoes_de_status(issue_):
    """Lista de (quando, de, para) das mudanças de status, em ordem."""
    saida = []
    for h in issue_.get("changelog", {}).get("histories", []):
        for item in h.get("items", []):
            if item.get("field") == "status":
                saida.append((h.get("created"), item.get("fromString"), item.get("toString")))
    return sorted(saida)


def label_adicionada_por(issue_, label):
    """accountId de quem pôs a label por último, ou None (precisa do changelog).

    Issue criada já com a label não tem item no changelog: aí quem pôs é o `creator`, que o
    Jira grava e ninguém edita (o `reporter` se edita). Só vale com o changelog inteiro; se a
    API cortou, a resposta é None, e a entrada recusa."""
    autor = None
    log = issue_.get("changelog") or {}
    historico = log.get("histories", [])
    for h in sorted(historico, key=lambda h: h.get("created", "")):
        for item in h.get("items", []):
            if item.get("field") == "labels" and label in (item.get("toString") or "").split() \
                    and label not in (item.get("fromString") or "").split():
                autor = h.get("author", {}).get("accountId")
    if autor is None and "histories" in log and log.get("total", len(historico)) <= len(historico):
        f = issue_.get("fields", {})
        if label in (f.get("labels") or []):
            autor = (f.get("creator") or {}).get("accountId")
    return autor
