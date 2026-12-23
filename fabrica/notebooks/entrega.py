# Databricks notebook source
# Job B · "entrega" · Run as <sp_entrega> · compute clássico, sem agente · deploy pelo bundle.
# 1. Lê pela Jobs API os runs terminados do Job A, confere cada um (D7) e grava a triagem em
#    <catalogo_dev>.fabrica.triagens e o run em <catalogo_dev>.fabrica.execucoes.
#    Com `jira.comenta`, também comenta na issue, como sugestão.
# 2. Com `disparo.ligado`, chama o Job A para cada issue nova com a label e, de novo, para a issue
#    cujo run caiu, até `disparo.max_tentativas`.
# 3. Termina em vermelho, com o motivo, quando alguém precisa olhar: é o que gera o aviso por e-mail.
# Parâmetro: janela_dias (padrão 7: até quantos dias para trás procurar runs não processados).
# O ID, o commit e o Run as do Job A vêm de ambiente/variaveis.json (bloco job_a), que só muda por PR.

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
# Antes de ler ou disparar qualquer run: com outra identidade, o agente alcança outra coisa.
erro = jobs.confere_identidade(api, job_a_id, config.job_a_run_as(cfg))
if erro:
    raise Exception(erro)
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
alertas = [r for r in resumo if r["alerta"]]

# COMMAND ----------

disparadas = {}
if config.disparo_ligado(cfg):
    onde, args = disparo.condicao(cfg)
    issues = [issues_tabela.issue(l) for l in issues_tabela.le(spark, config.tabela(cfg, "issues"), onde, args)]
    historico = spark.sql(f"SELECT issue_id, job_run_id, etapa, resultado FROM {t_execucoes}").collect()
    encerradas, quedas = disparo.situacao(historico)
    novas, disparadas, falhas_disparo = disparo.ronda(api, issues, encerradas, quedas, cfg, agora=datetime.now(timezone.utc))
    grava(execucoes, t_execucoes, novas)
    falhas += falhas_disparo
    # Só na ronda em que a última tentativa caiu: o aviso sai uma vez, e a lista fica no resumo.
    cairam = {r["issue_id"] for r in resumo if r["resultado"] == "falhou"}
    alertas += [{"issue_id": i, "erros": [f"caiu {quedas[i]} vezes e saiu da fila: resolva a causa e dispare à mão"]}
                for i in disparadas["esgotadas"] if i in cairam]
if config.fonte(cfg) == "tabela":
    velha = issues_tabela.envelhecida(issues_tabela.ultima_novidade(spark, config.tabela(cfg, "issues"), jira.prefixo(cfg)),
                                      int(time.time() * 1000), config.frescor_max_horas(cfg))
    if velha:
        alertas.append({"erros": [velha]})

# COMMAND ----------

print(json.dumps({"processados": resumo, "disparo": disparadas, "falhas": falhas, "alertas": alertas},
                 ensure_ascii=False, indent=2))
if falhas or alertas:
    # Depois do MERGE: o que deu certo já está gravado, e o run fica vermelho para alguém olhar.
    partes = []
    if alertas:
        partes.append("alguém precisa olhar: " + json.dumps(alertas, ensure_ascii=False))
    if falhas:
        partes.append("não deu para processar (a próxima ronda tenta de novo): " + json.dumps(falhas, ensure_ascii=False))
    raise Exception("; ".join(partes))

# COMMAND ----------

dbutils.notebook.exit(json.dumps({"processados": len(resumo), "parados": sum(r["resultado"] == "parado" for r in resumo),
                                  "cairam": sum(r["resultado"] == "falhou" for r in resumo),
                                  "disparadas": len(disparadas.get("disparadas", []))}))
