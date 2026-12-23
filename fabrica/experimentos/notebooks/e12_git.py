# Databricks notebook source
# E12 · Roda num job com Run as <sp_entrega>, compute clássico (como o Job B e a linha de base).
# Lê pela API do provedor de Git, com o token só leitura do <repo_time>, um mês de PRs:
# abertura, merge, aprovações e arquivos mudados. Lê ambiente/variaveis.json.
# E13 · Com pr_teste preenchido: quem aprovou, quem mesclou e o commit aprovado desse PR.

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json
from datetime import datetime, timedelta, timezone

from fabrica_core import config, git_api, linha_base
from fabrica_core.http import ErroHttp, Http

dbutils.widgets.text("dias", "30")
dbutils.widgets.text("pr_teste", "")
cfg = config.carrega(RAIZ)
g, s = cfg["git"], cfg["segredos"]
http = Http.bearer(g["api"], dbutils.secrets.get(s["scope_entrega"], s["chave_git_leitura_time"]))
repo = git_api.provedor(g["provedor"], http, g["dono"], g["repo_time"])

desde = (datetime.now(timezone.utc) - timedelta(days=int(dbutils.widgets.get("dias")))).strftime("%Y-%m-%dT%H:%M:%SZ")
prs = repo.prs_fechados(desde)
mesclados = linha_base.mesclados_desde(prs, desde)
amostra = mesclados[:5]
res = {"experimento": "E12", "prs_fechados": len(prs), "mesclados": len(mesclados),
       "com_chave_de_issue": sum(1 for p in mesclados if git_api.chaves_de_issue(p, cfg["jira"]["projeto"])),
       "amostra": []}
for p in amostra:
    item = {"id": p["id"], "criado": p["criado"], "mesclado": p["mesclado"]}
    try:
        item["aprovacoes"] = repo.aprovacoes(p["id"])
    except ErroHttp as e:
        item["erro_aprovacoes"] = str(e)
    try:
        caminho = (f"/repos/{g['dono']}/{g['repo_time']}/pulls/{p['id']}/files" if g["provedor"] == "github"
                   else f"/2.0/repositories/{g['dono']}/{g['repo_time']}/pullrequests/{p['id']}/diffstat")
        arquivos = http.get(caminho)
        item["arquivos_lidos"] = len(arquivos if isinstance(arquivos, list) else arquivos.get("values", []))
    except ErroHttp as e:
        item["erro_diff"] = str(e)
    res["amostra"].append(item)

pr_teste = dbutils.widgets.get("pr_teste").strip()
if pr_teste:
    res["experimento"] = "E12+E13"
    res["e13"] = {"pr": repo.pr(pr_teste), "aprovacoes": repo.aprovacoes(pr_teste)}
print(json.dumps(res, ensure_ascii=False, indent=2, default=str))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(res, ensure_ascii=False, default=str)[:9000])
