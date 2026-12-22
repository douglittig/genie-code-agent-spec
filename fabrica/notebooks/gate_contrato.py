# Databricks notebook source
# Job A · tarefa "gate_contrato" · depende da tarefa Genie Code "triagem".
# Parâmetro da tarefa (na UI): resposta = {{tasks.triagem.output.response}}. A versão do prompt sai
# deste commit, e a resposta tem de trazer a mesma.
# Do job: issue_id. Sai com o JSON do resultado e grava o task value `segue`.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from fabrica_core import config, prompts, triagem

dbutils.widgets.text("issue_id", "")
dbutils.widgets.text("resposta", "")
issue_id = dbutils.widgets.get("issue_id").strip()
resposta = dbutils.widgets.get("resposta")
classes = config.carrega(RAIZ, "classes.json")

r = triagem.confere(resposta, issue_id, classes, prompts.identidade("triagem"))
dbutils.jobs.taskValues.set(key="segue", value="true" if r["segue"] else "false")
print(json.dumps({k: r[k] for k in ("ok", "segue", "erros", "avisos")}, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(r, ensure_ascii=False))
