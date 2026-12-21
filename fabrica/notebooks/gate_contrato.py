# Databricks notebook source
# Job A · tarefa "gate_contrato" · depende da tarefa Genie Code "triagem".
# Parâmetros da tarefa (na UI): resposta = {{tasks.triagem.output.response}},
#   versao_prompt = a versão no cabeçalho de fabrica/prompts/triagem.md colado na UI.
# Do job: issue_id. Sai com o JSON do resultado e grava o task value `segue`.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from fabrica_core import config, triagem

dbutils.widgets.text("issue_id", "")
dbutils.widgets.text("resposta", "")
dbutils.widgets.text("versao_prompt", "")
issue_id = dbutils.widgets.get("issue_id").strip()
resposta = dbutils.widgets.get("resposta")
classes = config.carrega(RAIZ, "classes.json")

r = triagem.confere(resposta, issue_id, classes)
r["versao_prompt"] = dbutils.widgets.get("versao_prompt").strip()
dbutils.jobs.taskValues.set(key="segue", value="true" if r["segue"] else "false")
print(json.dumps({k: r[k] for k in ("ok", "segue", "erros", "avisos")}, ensure_ascii=False, indent=2))
dbutils.notebook.exit(json.dumps(r, ensure_ascii=False))
