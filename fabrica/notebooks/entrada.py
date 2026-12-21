# Databricks notebook source
# Job A · tarefa "entrada" · Run as <sp_agente> · Git remoto fixado num commit (D7).
# Parâmetros do job: issue_id, fase. Recusa = a tarefa falha e o agente não roda.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from fabrica_core import config, entrada, jira
from fabrica_core.http import Http

dbutils.widgets.text("issue_id", "")
dbutils.widgets.text("fase", "triagem")
issue_id = dbutils.widgets.get("issue_id").strip()
fase = dbutils.widgets.get("fase").strip() or "triagem"
cfg = config.carrega(RAIZ)
j, s = cfg["jira"], cfg["segredos"]
token = dbutils.secrets.get(s["scope_leitura"], s["chave_jira_leitura"])
http = Http.basico(j["host"], j["usuario_leitura"], token) if j.get("auth", "basic") == "basic" else Http.bearer(j["host"], token)

# COMMAND ----------

issue = jira.issue(http, issue_id, changelog=True) if jira.chave_valida(issue_id) else {}
erros = entrada.confere(issue_id, fase, issue, cfg)
if erros:
    raise Exception("entrada recusou o run: " + "; ".join(erros))

texto = entrada.texto(issue, jira.comentarios(http, issue_id), cfg)
dbutils.jobs.taskValues.set(key="issue_texto", value=texto)
dbutils.notebook.exit(json.dumps({"gate": "entrada", "ok": True, "issue_id": issue_id, "fase": fase,
                                  "caracteres": len(texto)}))
