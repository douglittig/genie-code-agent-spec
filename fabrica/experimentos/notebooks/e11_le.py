# Databricks notebook source
# E11, parte 2 · Roda num job com Run as <sp_entrega>, compute clássico (como o Job B).
# Parâmetro run_id = o run do job de teste do E11 (o run do job, não o da tarefa).
# Lê pela Jobs API o run, o commit usado e a saída de cada tarefa. Parar se a saída do
# gate não vier: sem ela o Job B não decide (handoff, E11).

# COMMAND ----------

# MAGIC %run ./_caminho

# COMMAND ----------

import json

from databricks.sdk import WorkspaceClient

from fabrica_core import jobs
from fabrica_core.http import ErroHttp, HttpSdk

dbutils.widgets.text("run_id", "")
api = HttpSdk(WorkspaceClient())
run_ = jobs.run(api, int(dbutils.widgets.get("run_id")))
resultado = {"experimento": "E11", "job_id": run_.get("job_id"), "commit_usado": jobs.commit_usado(run_),
             "git_source": run_.get("git_source"),
             "run_as": api.get("/api/2.2/jobs/get", {"job_id": run_["job_id"]}).get("run_as_user_name"), "tarefas": []}
for t in run_.get("tasks", []):
    fonte = t.get("notebook_task") or {}
    item = {"task_key": t.get("task_key"), "estado": jobs.estado(t), "run_id": t.get("run_id"),
            "notebook_path": fonte.get("notebook_path"), "source": fonte.get("source")}
    try:
        out = jobs.saida(api, t["run_id"])
        nb = out.get("notebook_output") or {}
        item["notebook_output"] = (nb.get("result") or "")[:500]
        item["truncado"] = nb.get("truncated")
        item["error"] = (out.get("error") or "")[:300]
        item["outras_chaves"] = sorted(k for k in out if k not in ("metadata", "notebook_output"))
        gate, erro = jobs.saida_do_gate(out)
        item["gate_json_ok"] = gate is not None
        item["gate_erro"] = erro
    except ErroHttp as e:
        item["erro_api"] = str(e)
    resultado["tarefas"].append(item)
print(json.dumps(resultado, ensure_ascii=False, indent=2))

# COMMAND ----------

dbutils.notebook.exit(json.dumps(resultado, ensure_ascii=False)[:9000])
