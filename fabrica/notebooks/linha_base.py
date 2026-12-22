# Databricks notebook source
# Degrau 0 · job "fabrica-linha-base" · Run as <sp_entrega> · compute clássico · deploy pelo bundle.
# Lê as issues (view fabrica.issues ou API do Jira, conforme `jira.fonte`) e os PRs do Git dos
# últimos `janela_dias` do time-piloto e grava o tempo de cada etapa em <catalogo_dev>.fabrica.linha_base.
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

desde = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
if config.fonte(cfg) == "tabela":
    linhas_issues = issues_tabela.le(spark, config.tabela(cfg, "issues"),
                                     "startswith(issue_id, :prefixo) AND criada_em >= to_timestamp(:desde)",
                                     {"prefixo": jira.prefixo(cfg), "desde": desde})
    issues = [issues_tabela.issue(l) for l in linhas_issues]
else:
    http_jira = jira.cliente(cfg, "entrega", dbutils.secrets.get)
    issues = jira.busca(http_jira, f'project = "{j["projeto"]}" AND created >= -{dias}d ORDER BY created', changelog=True)
prs = repo.prs_fechados(desde)
aprov = {p["id"]: repo.aprovacoes(p["id"]) for p in prs if p["estado"] == "mesclado"}
linhas, resumo = linha_base.calcula(issues, prs, aprov, j["status_construcao"])
agora = datetime.now(timezone.utc)
for l in linhas:
    l["data_carga"] = agora

# COMMAND ----------

if not spark.catalog.tableExists(tabela):
    raise Exception(f"{tabela} não existe: o admin cria no degrau 0 (fabrica/degraus/sql/0_tabelas.sql)")
if linhas:
    spark.createDataFrame(linhas, schema=linha_base.SCHEMA_DDL).createOrReplaceTempView("novas_linhas")
    spark.sql(linha_base.merge(tabela, "novas_linhas"))
for etapa in ("plan", "build", "review", "ponta_a_ponta"):
    med, p85 = linha_base.mediana_p85([float(l["horas_espera"]) for l in linhas if l["etapa"] == etapa])
    resumo[f"{etapa}_mediana_dias"] = round(med / 24, 2) if med is not None else None
    resumo[f"{etapa}_p85_dias"] = round(p85 / 24, 2) if p85 is not None else None
print(json.dumps(resumo, ensure_ascii=False, indent=2))
dbutils.notebook.exit(json.dumps(resumo))
