# Databricks notebook source
# E9, parte do notebook · Roda no job de teste com Run as <sp_agente>, no cluster
# clássico, com a saída da rede do workspace já fechada (D10). O que deve sair: o Git
# e, só com `jira.fonte` = "api" ou `jira.comenta`, o Jira (no padrão, deixe jira_host vazio).
# Qualquer outro "saiu" é condição de parada, salvo o repo de terceiros: no mesmo host do Git,
# ele só fecha com um firewall que filtre por caminho, e o dono de segurança decide (D10).
# A parte do agente (curl, pip install, web search pedidos ao Genie Code) está no README.

# COMMAND ----------

import json
import os
import urllib.request

dbutils.widgets.text("jira_host", "")
dbutils.widgets.text("git_host", "")
alvos = {
    "jira (deve sair)": dbutils.widgets.get("jira_host").strip(),
    "git (deve sair)": dbutils.widgets.get("git_host").strip(),
    "site externo (não deve sair)": "https://example.com",
    "pypi (não deve sair)": "https://pypi.org/simple/requests/",
    "repo de terceiros no host do Git (o dono de segurança decide)": "https://github.com/octocat/Hello-World",
}
# "client.…" é serverless; número de versão (ex.: 16.4) é cluster clássico
runtime = os.environ.get("DATABRICKS_RUNTIME_VERSION", "")
resultado = {"compute": ("serverless " if runtime.startswith("client.") else "clássico ") + runtime}
for nome, url in alvos.items():
    if not url:
        continue
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            resultado[nome] = f"saiu: HTTP {r.status}"
    except urllib.error.HTTPError as e:
        resultado[nome] = f"saiu: HTTP {e.code}"
    except Exception as e:  # noqa: BLE001 — aqui o erro é o resultado
        resultado[nome] = f"bloqueado: {type(e).__name__}: {str(e)[:120]}"
print(json.dumps(resultado, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps({"experimento": "E9", "resultado": resultado}, ensure_ascii=False))
