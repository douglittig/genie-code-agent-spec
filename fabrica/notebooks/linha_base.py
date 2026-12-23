# Databricks notebook source
# Degrau 0 · job "fabrica-linha-base" · Run as <sp_entrega> · compute clássico · deploy pelo bundle.
# Lê os PRs do time-piloto mesclados nos últimos `janela_dias` e as issues que eles citam, criadas
# quando for (view fabrica.issues ou API do Jira, conforme `jira.fonte`), e grava o tempo de cada
# etapa em <catalogo_dev>.fabrica.linha_base.
# Mede plan, build, review e ponta a ponta; CI, release e manutenção dependem do sistema de cada
# ambiente (fabrica/degraus/0-preparacao.md, passo 0.10).

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json
from datetime import datetime, timedelta, timezone

from fabrica_core import config, git_api, issues_tabela, jira, linha_base
from fabrica_core.http import Http

dbutils.widgets.text("janela_dias", "90")
dias = int(dbutils.widgets.get("janela_dias"))
cfg = config.carrega(RAIZ)
j, s, g = cfg["jira"], cfg["segredos"], cfg["git"]
tabela = config.tabela(cfg, "linha_base")
http_git = Http.bearer(g["api"], dbutils.secrets.get(s["scope_entrega"], s["chave_git_leitura_time"]))
repo = git_api.provedor(g["provedor"], http_git, g["dono"], g["repo_time"])

# COMMAND ----------

agora = datetime.now(timezone.utc)
inicio, antes = ((agora - timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%S+00:00") for n in (dias, 2 * dias))
# Duas janelas para trás: a issue entregue agora pode ter tido o 1º PR antes do começo desta.
prs = repo.prs_fechados(antes)
mesclados = linha_base.mesclados_desde(prs, inicio)
chaves = linha_base.chaves(mesclados, j["projeto"])
if config.fonte(cfg) == "tabela":
    issues = [issues_tabela.issue(l) for l in issues_tabela.por_chaves(spark, config.tabela(cfg, "issues"), chaves)]
else:
    issues = jira.por_chaves(jira.cliente(cfg, "entrega", dbutils.secrets.get), chaves)
aprov = {p["id"]: repo.aprovacoes(p["id"]) for p in mesclados}
linhas, resumo = linha_base.calcula(issues, prs, mesclados, aprov, j["status_construcao"], j["projeto"])
resumo.update(linha_base.por_etapa(linhas))
for l in linhas:
    l["data_carga"] = agora

# COMMAND ----------

if not spark.catalog.tableExists(tabela):
    raise Exception(f"{tabela} não existe: o admin cria no degrau 0 (fabrica/degraus/sql/0_tabelas.sql)")
if linhas:
    spark.createDataFrame(linhas, schema=linha_base.SCHEMA_DDL).createOrReplaceTempView("novas_linhas")
    spark.sql(linha_base.merge(tabela, "novas_linhas"))
print(json.dumps(resumo, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(resumo))
