"""jira.py — leitura de issue e de comentário no Jira Cloud (API REST v3).

Só é chamado com `jira.fonte` = "api" ou `jira.comenta` = true. No padrão, a issue vem de tabela
(`issues_tabela`) e a fábrica não tem token do Jira. O agente nunca usa estas funções (D3): quem
lê é a tarefa de entrada, com token só leitura, e quem comenta é o Job B, com o token do
`<sp_entrega>`.
"""

import re

from . import sanitiza, tempo
from .http import ErroHttp, Http

CHAVE_RE = re.compile(r"^[A-Z][A-Z0-9]+-[0-9]+$")
CAMPOS = "summary,description,labels,status,created,creator,issuetype,resolutiondate"


def chave_valida(chave):
    return bool(CHAVE_RE.fullmatch(chave or ""))


def prefixo(cfg):
    """'<PROJ>-': o começo da chave de toda issue do projeto da fábrica."""
    return f"{cfg['jira']['projeto']}-"


def cliente(cfg, papel, segredo):
    """Http do Jira para o papel "leitura" (Job A) ou "entrega" (Job B). `segredo` é o
    `dbutils.secrets.get`, que recebe scope e chave."""
    j, s = cfg["jira"], cfg["segredos"]
    faltam = [n for n, v in (("jira.host", j.get("host")), (f"segredos.scope_{papel}", s.get(f"scope_{papel}")),
                             (f"segredos.chave_jira_{papel}", s.get(f"chave_jira_{papel}"))) if not v]
    basico = j.get("auth", "basic") == "basic"
    if basico and not j.get(f"usuario_{papel}"):
        faltam.append(f"jira.usuario_{papel}")
    if faltam:
        raise ValueError(f"variaveis.json: a API do Jira está em uso (jira.fonte ou jira.comenta) e falta {', '.join(faltam)}")
    token = segredo(s[f"scope_{papel}"], s[f"chave_jira_{papel}"])
    return Http.basico(j["host"], j[f"usuario_{papel}"], token) if basico else Http.bearer(j["host"], token)


def issue(http, chave, changelog=False):
    if not chave_valida(chave):
        raise ValueError(f"chave de issue inválida: {chave!r}")
    params = {"fields": CAMPOS}
    if changelog:
        params["expand"] = "changelog"
    return http.get(f"/rest/api/3/issue/{chave}", params)


def por_chaves(http, chaves):
    """As issues dessas chaves, com changelog, uma a uma: na JQL, uma chave que não existe derruba a
    busca inteira. A que não existe mais fica de fora. A que mudou de projeto volta com a chave que
    o PR cita."""
    saida = []
    for chave in chaves:
        try:
            saida.append({**issue(http, chave, changelog=True), "key": chave})
        except ErroHttp as e:
            if e.status != 404:
                raise
    return saida


def historico_cortado(issue_):
    """A issue tem mais mudanças do que as que vieram: a 1ª entrada num status pode estar faltando."""
    log = issue_.get("changelog") or {}
    return "histories" not in log or log.get("total", 0) > len(log["histories"])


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


def transicoes_de_status(issue_):
    """Lista de (quando, de, para) das mudanças de status, em ordem."""
    saida = []
    for h in issue_.get("changelog", {}).get("histories", []):
        for item in h.get("items", []):
            if item.get("field") == "status" and h.get("created"):
                saida.append((h.get("created"), item.get("fromString"), item.get("toString")))
    return sorted(saida, key=lambda t: tempo.data(t[0]))


def label_adicionada_por(issue_, label):
    """accountId de quem pôs a label por último, ou None (precisa do changelog).

    Issue criada já com a label não tem item no changelog: aí quem pôs é o `creator`, que o
    Jira grava e ninguém edita (o `reporter` se edita). Só vale com o changelog inteiro; se a
    API cortou, a resposta é None, e a entrada recusa. Mudança achada sem autor também é None:
    cair no `creator` daria a label a quem não a pôs."""
    autor, achou = None, False
    log = issue_.get("changelog") or {}
    historico = log.get("histories", [])
    for h in sorted(historico, key=lambda h: tempo.data(h["created"]).timestamp() if h.get("created") else 0):
        for item in h.get("items", []):
            if item.get("field") == "labels" and label in (item.get("toString") or "").split() \
                    and label not in (item.get("fromString") or "").split():
                autor, achou = (h.get("author") or {}).get("accountId"), True
    if not achou and "histories" in log and log.get("total", len(historico)) <= len(historico):
        f = issue_.get("fields", {})
        if label in (f.get("labels") or []):
            autor = (f.get("creator") or {}).get("accountId")
    return autor
