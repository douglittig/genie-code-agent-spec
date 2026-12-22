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
# Limite de um task value: 48 KiB do valor em JSON. Conta com o escape de acento, o pior caso.
LIMITE_BYTES = 48 * 1024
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


def bytes_no_task_value(texto):
    return len(json.dumps(texto))
