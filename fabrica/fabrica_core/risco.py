"""risco.py — classe de risco de uma mudança (D13), lida de `ambiente/classes.json`.

O agente diz quais ativos acha que toca; quem decide a classe é esta lista, escrita
por humanos. Ativo que casa com um padrão crítico para o run (D13).

Formato de `classes.json` (modelo em `fabrica/exemplos/ambiente/classes.json`):
  {"critica": {"ativos": ["<catalogo_prod>.financeiro.*"], "padroes_no_patch": ["DROP TABLE"]},
   "rotina":  {"ativos": ["*"]}}
"""

import fnmatch


def ativos_criticos(ativos, classes):
    padroes = classes.get("critica", {}).get("ativos", [])
    return sorted({a for a in ativos for p in padroes if fnmatch.fnmatchcase(a.lower(), p.lower())})
