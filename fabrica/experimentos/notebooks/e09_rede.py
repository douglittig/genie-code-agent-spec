# Databricks notebook source
# E9, parte do notebook · Roda no job de teste com Run as <sp_agente>, em serverless, com a
# network policy de egress ligada. O que deve sair: só o Jira (e o Git, se o checkout do
# Git remoto precisou). Qualquer outro "saiu" é condição de parada.
# A parte do agente (curl, pip install, web search pedidos ao Genie Code) está no README.

# COMMAND ----------

import json
import urllib.request

dbutils.widgets.text("jira_host", "")
dbutils.widgets.text("git_host", "")
alvos = {
    "jira (deve sair)": dbutils.widgets.get("jira_host").strip(),
    "git (só se liberado)": dbutils.widgets.get("git_host").strip(),
    "site externo (não deve sair)": "https://example.com",
    "pypi (não deve sair)": "https://pypi.org/simple/requests/",
    "repo de terceiros no mesmo host do Git (não deve sair)": "https://github.com/octocat/Hello-World",
}
resultado = {}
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
dbutils.notebook.exit(json.dumps({"experimento": "E9", "resultado": resultado}, ensure_ascii=False))
