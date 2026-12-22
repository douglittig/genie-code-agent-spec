# Databricks notebook source
# Job A · tarefa "entrada" · Run as <sp_agente> · Git remoto fixado num commit (D7).
# Parâmetros do job: issue_id, fase. Recusa = a tarefa falha e o agente não roda.
# A issue vem da view <catalogo_dev>.fabrica.issues_fabrica (padrão) ou da API do Jira, conforme
# `jira.fonte` em ambiente/variaveis.json. Com a view, este job não tem token do Jira.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from fabrica_core import config, entrada, issues_tabela, jira, prompts

dbutils.widgets.text("issue_id", "")
dbutils.widgets.text("fase", "triagem")
issue_id = dbutils.widgets.get("issue_id").strip()
fase = dbutils.widgets.get("fase").strip() or "triagem"
cfg = config.carrega(RAIZ)

# COMMAND ----------

issue, comentarios = {}, []
if jira.chave_valida(issue_id):
    if config.fonte(cfg) == "tabela":
        linha = issues_tabela.uma(spark, config.tabela(cfg, "issues_fabrica"), issue_id)
        if linha:
            issue, comentarios = issues_tabela.issue(linha), issues_tabela.comentarios(linha)
    else:
        http = jira.cliente(cfg, "leitura", dbutils.secrets.get)
        issue, comentarios = jira.issue(http, issue_id, changelog=True), jira.comentarios(http, issue_id)
erros = entrada.confere(issue_id, fase, issue, cfg)
if erros:
    raise Exception(f"{entrada.RECUSA}: " + "; ".join(erros))

texto = entrada.texto(issue, comentarios, cfg)
prompt, erros = entrada.prompt(issue_id, fase, texto)
if erros:
    raise Exception(f"{entrada.RECUSA}: " + "; ".join(erros))
# O agente recebe este: o campo Prompt da tarefa Genie Code tem só {{tasks.entrada.values.prompt}}.
dbutils.jobs.taskValues.set(key="prompt", value=prompt)
# Só para o plano B do E15, com o prompt colado na UI (fabrica/degraus/1-triagem.md, passo 1.4).
dbutils.jobs.taskValues.set(key="issue_texto", value=texto)
dbutils.notebook.exit(json.dumps({"gate": "entrada", "ok": True, "issue_id": issue_id, "fase": fase,
                                  "caracteres": len(texto), "versao_prompt": prompts.identidade(fase)}))
