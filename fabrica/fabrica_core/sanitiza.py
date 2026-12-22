"""sanitiza.py — texto vindo de fora (issue, comentário, diff) vira dado para o prompt.

Não existe sanitização que impeça injeção de prompt. O que este módulo garante é o
mínimo verificável: nenhum caractere de controle, nenhuma tag que feche o envelope
<issue> do prompt, nenhuma referência {{…}} que o job resolveria, nenhum token de formato
conhecido e tamanho limitado.
O resto vem do desenho: o agente não tem credencial de escrita (handoff, seção 3).
"""

import json
import re
import unicodedata

# Limites contados como em `tamanho`: com o texto fixo do prompt em volta, a issue tem de caber em
# prompts.LIMITE_REFERENCIA (o teste confere). Em português dá de 4.000 a 4.600 caracteres.
LIMITE_ISSUE = 6300
# Dentro do limite acima. Sem a reserva, uma descrição longa apagaria a resposta do time a uma
# pergunta da fábrica, que vem sempre no fim.
LIMITE_COMENTARIOS = 2500
MINIMO_COMENTARIO = 200

CONTROLE_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
TAG_RE = re.compile(r"<\s*/?\s*(issue|diff|sistema|system|instru\w*)\b[^>]*>", re.I)
REFERENCIA_RE = re.compile(r"\{(?=\{)|\}(?=\})")
# Formatos fixos, que quase não dão falso positivo. Senha sem formato conhecido passa.
SEGREDOS = {
    "token do Databricks": re.compile(r"\b(?:dapi|dose)[0-9a-f]{32}", re.I),
    "token da Atlassian": re.compile(r"\bAT(?:ATT|CTT|BB)[A-Za-z0-9_\-=]{16,}"),
    "token do GitHub": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "chave da AWS": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "token do Slack": re.compile(r"\bxox[abeoprs]-[A-Za-z0-9\-]{10,}"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}(?:\.[A-Za-z0-9_\-]*)?"),
    "chave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----)?"),
    "cabeçalho Bearer": re.compile(r"\bBearer\s+[A-Za-z0-9._~+/\-]{20,}=*", re.I),
}
ESPACOS_RE = re.compile(r"[ \t]+")
LINHAS_RE = re.compile(r"\n{3,}")


def segredos(texto_):
    """Nomes dos tipos de segredo achados. Nunca devolve o valor: o nome vai para log e tabela."""
    return [nome for nome, r in SEGREDOS.items() if r.search(texto_ or "")]


def tamanho(t):
    """Quanto o texto ocupa num task value, que é gravado em JSON: letra com acento conta 6, aspas e
    quebra de linha contam 2."""
    return len(json.dumps(t)) - 2


def _corta(t, limite):
    for i, c in enumerate(t):
        limite -= tamanho(c)
        if limite < 0:
            return t[:i]
    return t


def texto(bruto, limite=LIMITE_ISSUE):
    """Texto limpo e truncado, com marca de corte quando cortou. `limite` conta como `tamanho`."""
    t = unicodedata.normalize("NFKC", bruto or "")
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    t = CONTROLE_RE.sub("", t)
    for r in SEGREDOS.values():
        t = r.sub("[segredo removido]", t)
    t = TAG_RE.sub("[tag removida]", t)
    t = REFERENCIA_RE.sub(lambda m: m.group(0) + " ", t)
    t = ESPACOS_RE.sub(" ", t)
    t = LINHAS_RE.sub("\n\n", t).strip()
    if tamanho(t) > limite:
        marca = f"\n[texto cortado: o original tem {len(t)} caracteres]"
        t = _corta(t, limite - tamanho(marca)).rstrip() + marca
    return t


def adf_para_texto(no):
    """Texto simples de um documento ADF (Atlassian Document Format) do Jira Cloud."""
    if no is None:
        return ""
    if isinstance(no, str):
        return no
    partes = []
    tipo = no.get("type")
    if tipo == "text":
        return no.get("text", "")
    if tipo == "hardBreak":
        return "\n"
    if tipo in ("mention", "emoji"):
        return no.get("attrs", {}).get("text", "")
    for filho in no.get("content", []) or []:
        partes.append(adf_para_texto(filho))
    sep = "\n" if tipo in ("doc", "bulletList", "orderedList", "table", "tableRow") else ""
    texto_ = sep.join(partes) if sep else "".join(partes)
    if tipo in ("paragraph", "heading", "codeBlock", "blockquote", "listItem", "tableCell", "tableHeader"):
        prefixo = "- " if tipo == "listItem" else ""
        return prefixo + texto_ + "\n"
    return texto_


def texto_da_issue(issue, comentarios_permitidos=None):
    """Monta o texto que vai para o prompt: chave, título, descrição e, se houver,
    comentários de autores permitidos (respostas às perguntas da fase, seção 3.1)."""
    f = issue.get("fields", {})
    comentarios = _comentarios(comentarios_permitidos or [])
    descricao = texto(f"{issue.get('key', '')}: {f.get('summary', '')}\n\n{adf_para_texto(f.get('description'))}",
                      LIMITE_ISSUE - tamanho(comentarios))
    # De novo sobre o conjunto: uma tag aberta na descrição podia fechar no comentário.
    return texto(descricao + comentarios, LIMITE_ISSUE)


def _comentarios(lista):
    """Os comentários, do mais antigo para o mais novo, em até LIMITE_COMENTARIOS. Quando não cabem
    todos, saem os mais antigos: a resposta mais recente é a que vale."""
    blocos, sobra = [], LIMITE_COMENTARIOS - 60  # a marca de omitidos
    for c in reversed(lista):
        if sobra < MINIMO_COMENTARIO:
            break
        blocos.append("\n\n" + texto(f"Comentário de {c['autor']}:\n{c['texto']}", sobra - 4))
        sobra -= tamanho(blocos[-1])
    fora = len(lista) - len(blocos)
    return (f"\n\n[{fora} comentário(s) mais antigo(s) omitido(s)]" if fora else "") + "".join(reversed(blocos))
