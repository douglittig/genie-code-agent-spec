# Databricks notebook source
# Job B · "entrega" · Run as <sp_entrega> · compute clássico, sem agente · deploy pelo bundle.
# 1. Lê pela Jobs API os runs terminados do Job A, confere cada um (D7) e grava a triagem em
#    <catalogo_dev>.fabrica.triagens e o run em <catalogo_dev>.fabrica.execucoes.
#    Com `jira.comenta`, também comenta na issue, como sugestão.
# 2. Com `disparo.ligado`, chama o Job A para cada issue nova com a label.
# Parâmetro: janela_dias (padrão 7: até quantos dias para trás procurar runs não processados).
# O ID e o commit do Job A vêm de ambiente/variaveis.json (bloco job_a), que só muda por PR.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json
import time
from datetime import datetime, timezone

from databricks.sdk import WorkspaceClient

from fabrica_core import config, disparo, entrega, execucoes, issues_tabela, jira, jobs, triagens
from fabrica_core.http import HttpSdk

dbutils.widgets.text("janela_dias", "7")
janela = int(dbutils.widgets.get("janela_dias"))
cfg = config.carrega(RAIZ)
job_a_id, _ = config.job_a(cfg)  # falha cedo, com a mensagem do que preencher
classes = config.carrega(RAIZ, "classes.json")
t_execucoes, t_triagens = config.tabela(cfg, "execucoes"), config.tabela(cfg, "triagens")
api = HttpSdk(WorkspaceClient())
http_jira = jira.cliente(cfg, "entrega", dbutils.secrets.get) if config.comenta_no_jira(cfg) else None
for t in (t_execucoes, t_triagens):
    if not spark.catalog.tableExists(t):
        raise Exception(f"{t} não existe: o admin cria no degrau 0 (fabrica/degraus/sql/0_tabelas.sql)")


def grava(modulo, tabela, linhas):
    if linhas:
        spark.createDataFrame(linhas, schema=modulo.SCHEMA_DDL).createOrReplaceTempView("novas_linhas")
        spark.sql(modulo.merge(tabela, "novas_linhas"))

# COMMAND ----------

ja = {r.job_run_id for r in spark.sql(f"SELECT DISTINCT job_run_id FROM {t_execucoes} WHERE etapa = 'entrega'").collect()}
desde_ms = int((time.time() - janela * 86400) * 1000)
runs = jobs.runs_terminados(api, job_a_id, desde_ms)
linhas, sugestoes, resumo, falhas = entrega.ronda(api, http_jira, runs, ja, cfg, classes, agora=datetime.now(timezone.utc))
# `triagens` antes: é a linha em `execucoes` que marca o run como processado.
grava(triagens, t_triagens, sugestoes)
grava(execucoes, t_execucoes, linhas)

# COMMAND ----------

disparadas = {}
if config.disparo_ligado(cfg):
    onde, args = disparo.condicao(cfg)
    issues = [issues_tabela.issue(l) for l in issues_tabela.le(spark, config.tabela(cfg, "issues"), onde, args)]
    vistas = {r.issue_id for r in spark.sql(f"SELECT DISTINCT issue_id FROM {t_execucoes}").collect()}
    novas, disparadas, falhas_disparo = disparo.ronda(api, issues, vistas, cfg, agora=datetime.now(timezone.utc))
    grava(execucoes, t_execucoes, novas)
    falhas += falhas_disparo

# COMMAND ----------

print(json.dumps({"processados": resumo, "disparo": disparadas, "falhas": falhas}, ensure_ascii=False, indent=2))
if falhas:
    # Depois do MERGE: o que deu certo já está gravado, e o run fica vermelho para alguém olhar.
    raise Exception("o que não deu para processar (a próxima ronda tenta de novo): "
                    + json.dumps(falhas, ensure_ascii=False))
dbutils.notebook.exit(json.dumps({"processados": len(resumo), "parados": sum(r["resultado"] == "parado" for r in resumo),
                                  "disparadas": len(disparadas.get("disparadas", []))}))
