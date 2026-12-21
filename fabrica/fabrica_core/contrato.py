"""contrato.py — valida o JSON de cada tarefa Genie Code contra o schema dela.

Implementa só o pedaço de JSON Schema que os schemas de `fabrica/schemas/` usam
(type, required, additionalProperties, properties, enum, pattern, maxLength,
minItems, maxItems, items), para não depender do pacote `jsonschema`. Palavra-chave
fora dessa lista é erro do schema, não ignorada: um schema que pede mais do que o
validador confere passaria em silêncio.
"""

import json
import re
from pathlib import Path

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"

SUPORTADAS = {"$schema", "$id", "title", "description", "type", "required", "additionalProperties",
              "properties", "enum", "pattern", "maxLength", "minLength", "minItems", "maxItems", "items"}

TIPOS = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "integer": int,
    "number": (int, float),
}


class SchemaInvalido(Exception):
    """O schema usa algo que este validador não confere."""


def carrega(nome):
    """Schema `fabrica/schemas/<nome>.json`."""
    return json.loads((SCHEMAS / f"{nome}.json").read_text(encoding="utf-8"))


def _tipo_ok(valor, tipo):
    if tipo in ("integer", "number") and isinstance(valor, bool):
        return False
    return isinstance(valor, TIPOS[tipo])


def valida(valor, schema, caminho="$"):
    """Lista de erros (vazia = válido). Cada erro diz o caminho do campo."""
    extras = set(schema) - SUPORTADAS
    if extras:
        raise SchemaInvalido(f"{caminho}: palavra-chave não suportada: {', '.join(sorted(extras))}")
    erros = []
    tipo = schema.get("type")
    if tipo is not None:
        if tipo not in TIPOS:
            raise SchemaInvalido(f"{caminho}: type '{tipo}' não suportado")
        if not _tipo_ok(valor, tipo):
            return [f"{caminho}: esperado {tipo}, veio {type(valor).__name__}"]
    if "enum" in schema and valor not in schema["enum"]:
        erros.append(f"{caminho}: '{valor}' fora de {schema['enum']}")
    if isinstance(valor, str):
        if "maxLength" in schema and len(valor) > schema["maxLength"]:
            erros.append(f"{caminho}: {len(valor)} caracteres, máximo {schema['maxLength']}")
        if "minLength" in schema and len(valor) < schema["minLength"]:
            erros.append(f"{caminho}: {len(valor)} caracteres, mínimo {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], valor):
            erros.append(f"{caminho}: '{valor[:60]}' não casa com {schema['pattern']}")
    if isinstance(valor, list):
        if "maxItems" in schema and len(valor) > schema["maxItems"]:
            erros.append(f"{caminho}: {len(valor)} itens, máximo {schema['maxItems']}")
        if "minItems" in schema and len(valor) < schema["minItems"]:
            erros.append(f"{caminho}: {len(valor)} itens, mínimo {schema['minItems']}")
        if "items" in schema:
            for i, item in enumerate(valor):
                erros += valida(item, schema["items"], f"{caminho}[{i}]")
    if isinstance(valor, dict):
        props = schema.get("properties", {})
        for campo in schema.get("required", []):
            if campo not in valor:
                erros.append(f"{caminho}: falta o campo '{campo}'")
        if schema.get("additionalProperties") is False:
            for campo in valor:
                if campo not in props:
                    erros.append(f"{caminho}: campo '{campo}' não existe no schema")
        for campo, sub in props.items():
            if campo in valor:
                erros += valida(valor[campo], sub, f"{caminho}.{campo}")
    return erros


def le_resposta(texto):
    """(objeto, erros) da resposta final de uma tarefa Genie Code.

    A resposta tem de ser só o JSON (D4). Texto em volta ou bloco ``` é erro, com uma
    mensagem que diz isso: o E2 mede se o agente consegue cumprir, e o gate não adivinha
    onde o JSON começa.
    """
    if texto is None or not texto.strip():
        return None, ["resposta vazia: a tarefa anterior não devolveu nada (ou o parâmetro não foi ligado)"]
    t = texto.strip()
    if t.startswith("{{") and t.endswith("}}"):
        return None, [f"resposta é a referência literal {t[:60]}: o job não resolveu o valor dinâmico"]
    if t.startswith("```"):
        return None, ["resposta dentro de bloco ```: o prompt pede só o JSON, sem cerca de código"]
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        inicio = "texto antes do JSON" if not t.startswith("{") else f"JSON inválido ({e.msg}, posição {e.pos})"
        return None, [f"resposta não é JSON puro: {inicio}; {len(t)} caracteres recebidos (cortada? ver E2)"]
    if not isinstance(obj, dict):
        return None, ["resposta não é um objeto JSON"]
    return obj, []
