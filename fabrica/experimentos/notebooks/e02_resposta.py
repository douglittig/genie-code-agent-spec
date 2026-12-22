# Databricks notebook source
# E2 · A resposta final da tarefa Genie Code chega íntegra num parâmetro de notebook?
# Tarefa deste notebook, depois da tarefa Genie Code "agente":
#   parâmetro resposta = {{tasks.agente.output.response}}
#   parâmetro esperado = número de caracteres que o prompt pediu (1000, 3000, 10000)
# No E15, a mesma tarefa mostra a `versao_prompt` que o agente copiou do prompt.
# Anote em ambiente/experimentos.md o que sai no exit, para cada tamanho.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import hashlib
import json

from fabrica_core import contrato

dbutils.widgets.text("resposta", "")
dbutils.widgets.text("esperado", "0")
bruto = dbutils.widgets.get("resposta")
esperado = int(dbutils.widgets.get("esperado") or 0)
obj, erros = contrato.le_resposta(bruto)
saida = {
    "experimento": "E2",
    "caracteres": len(bruto),
    "esperado": esperado,
    "json_ok": obj is not None,
    "erros": erros,
    "comeca_com": bruto[:40],
    "termina_com": bruto[-40:],
    "sha256": hashlib.sha256(bruto.encode("utf-8")).hexdigest(),
    "chaves": sorted(obj) if obj else [],
    "versao_prompt": (obj or {}).get("versao_prompt"),  # só no E15
}
print(json.dumps(saida, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(saida, ensure_ascii=False))
