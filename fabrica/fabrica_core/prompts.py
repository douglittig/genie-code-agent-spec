"""prompts.py — o prompt de cada tarefa Genie Code, montado a partir do commit (D9).

O prompt mora em `fabrica/prompts/<nome>.md`. A tarefa `entrada` o monta com a issue e o schema da
resposta e grava o texto inteiro num task value; na UI, o campo Prompt fica só com
`{{tasks.entrada.values.prompt}}`. Assim nada é colado à mão, e o agente recebe o prompt e o schema
do mesmo commit que o gate confere.

A `identidade` prova isso: versão mais o hash do texto e do schema. Ela vai no prompt, o agente a
copia na resposta (`versao_prompt`) e o gate compara com a do commit dele. Campo da UI com um prompt
velho colado para no gate.
"""

import hashlib
import json
import re

from . import contrato

PASTA = contrato.SCHEMAS.parent / "prompts"
# Limite de `{{tasks.x.values.y}}`, contado no valor em JSON. Acima dele o valor é gravado, mas a tarefa
# que o cita cai sem rodar: "exceeds the limit of 10000 characters". Não está na documentação, que só
# fala dos 48 KiB de um task value; foi medido em runs (experimento E15).
LIMITE_REFERENCIA = 10_000
CAMPO_NA_UI = "{{tasks.entrada.values.prompt}}"
_ARQUIVO = re.compile(r"versao: (\d+\.\d+\.\d+) .*\n<!--.*?-->\n(.*)", re.S)
_CAMPO = re.compile(r"\{\{(.*?)\}\}")


def _le(nome):
    """(versão, texto, schema da resposta)."""
    m = _ARQUIVO.fullmatch((PASTA / f"{nome}.md").read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"prompts/{nome}.md: esperado 'versao: X.Y.Z · …', um comentário e o texto")
    schema = contrato.carrega(nome)
    return m.group(1), m.group(2).strip(), json.dumps(schema, ensure_ascii=False, separators=(",", ":"))


def identidade(nome):
    """`0.3.0-1a2b3c4d`: muda com qualquer mudança no prompt ou no schema, mesmo sem subir a versão."""
    versao, corpo, schema = _le(nome)
    return f"{versao}-{hashlib.sha256((corpo + schema).encode('utf-8')).hexdigest()[:8]}"


def monta(nome, **valores):
    """O texto do prompt, com `{{campo}}` trocado pelo valor. `schema` e `versao_prompt` saem daqui.
    Uma passada só: `{{…}}` dentro de um valor não é trocado."""
    _, corpo, schema = _le(nome)
    valores = {**valores, "schema": schema, "versao_prompt": identidade(nome)}
    campos = set(_CAMPO.findall(corpo))
    if campos != set(valores):
        raise ValueError(f"prompts/{nome}.md: campos {sorted(campos)}, valores {sorted(valores)}")
    return _CAMPO.sub(lambda m: valores[m.group(1)], corpo)


def tamanho_em_json(texto):
    return len(json.dumps(texto))
