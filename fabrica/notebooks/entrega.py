# Databricks notebook source
# Job B · "entrega" · Run as <sp_entrega> · compute clássico, sem agente · deploy pelo bundle.
# Lê pela Jobs API os runs terminados do Job A, confere cada um (D7), comenta a triagem no
# Jira como sugestão (degrau 1) e grava em <catalogo_dev>.fabrica.execucoes.
# Parâmetro: janela_dias (padrão 7: até quantos dias para trás procurar runs não processados).
# O ID e o commit do Job A vêm de ambiente/variaveis.json (bloco job_a), que só muda por PR.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json
import time
from datetime import datetime, timezone

from databricks.sdk import WorkspaceClient

from fabrica_core import config, entrega, execucoes, jira, jobs
from fabrica_core.http import Http, HttpSdk

dbutils.widgets.text("janela_dias", "7")
janela = int(dbutils.widgets.get("janela_dias"))
cfg = config.carrega(RAIZ)
job_a_id, _ = config.job_a(cfg)  # falha cedo, com a mensagem do que preencher
classes = config.carrega(RAIZ, "classes.json")
tabela = config.tabela(cfg, "execucoes")
api = HttpSdk(WorkspaceClient())
j, s = cfg["jira"], cfg["segredos"]
token_jira = dbutils.secrets.get(s["scope_entrega"], s["chave_jira_entrega"])
http_jira = (Http.basico(j["host"], j["usuario_entrega"], token_jira) if j.get("auth", "basic") == "basic"
             else Http.bearer(j["host"], token_jira))
if not spark.catalog.tableExists(tabela):
    raise Exception(f"{tabela} não existe: o admin cria no degrau 0 (fabrica/degraus/sql/0_tabelas.sql)")

# COMMAND ----------

ja = {r.job_run_id for r in spark.sql(f"SELECT DISTINCT job_run_id FROM {tabela} WHERE etapa = 'entrega'").collect()}
desde_ms = int((time.time() - janela * 86400) * 1000)
agora = datetime.now(timezone.utc)
linhas, resumo = [], []
for r in jobs.runs_terminados(api, job_a_id, desde_ms):
    if str(r["run_id"]) in ja:
        continue
    run_ = jobs.run(api, r["run_id"])
    gate = next((t for t in run_.get("tasks", []) if t.get("task_key") == "gate_contrato"), None)
    saida = jobs.saida(api, gate["run_id"]) if gate and jobs.estado(gate) == "SUCCESS" else {}
    url = f"{cfg['workspace_url'].rstrip('/')}/jobs/{run_['job_id']}/runs/{run_['run_id']}"
    res = entrega.processa(run_, saida, cfg, classes, run_url=url, agora=agora)
    if res["comentario"] and not entrega.ja_comentado(jira.comentarios(http_jira, res["issue_id"]), run_["run_id"]):
        jira.comenta(http_jira, res["issue_id"], res["comentario"])
    linhas += res["linhas"]
    resumo.append({"run_id": run_["run_id"], "issue_id": res["issue_id"], "resultado": res["resultado"],
                   "erros": res.get("erros", [])})

# COMMAND ----------

if linhas:
    spark.createDataFrame(linhas, schema=execucoes.SCHEMA_DDL).createOrReplaceTempView("novas_execucoes")
    spark.sql(execucoes.merge(tabela, "novas_execucoes"))
print(json.dumps(resumo, ensure_ascii=False, indent=2))
dbutils.notebook.exit(json.dumps({"processados": len(resumo), "parados": sum(r["resultado"] == "parado" for r in resumo)}))
