"""jobs.py — leitura de runs pela Jobs API 2.2 e conferência de um run do Job A.

O Job B não confia em nada que o agente alcança (D7): nem em task values, nem no
Volume, nem na tabela de execuções. Ele lê o run pela API, confere o job, o commit
dos gates e o estado de cada tarefa, e lê a saída de cada gate por get-output.
"""

import json

TERMINAIS = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}


def runs_terminados(http, job_id, desde_ms, limite=200):
    """Runs do job terminados desde `desde_ms` (epoch em ms), do mais antigo ao mais novo."""
    saida, token = [], None
    while len(saida) < limite:
        r = http.get("/api/2.2/jobs/runs/list", {"job_id": job_id, "completed_only": "true",
                                                 "start_time_from": desde_ms, "limit": 25, "page_token": token})
        saida += r.get("runs", [])
        token = r.get("next_page_token")
        if not token or not r.get("has_more", True):
            break
    return sorted(saida, key=lambda x: x.get("start_time", 0))[:limite]


def run(http, run_id):
    """Run completo, juntando as páginas de `tasks`."""
    r = http.get("/api/2.2/jobs/runs/get", {"run_id": run_id})
    tasks, token = list(r.get("tasks", [])), r.get("next_page_token")
    while token:
        p = http.get("/api/2.2/jobs/runs/get", {"run_id": run_id, "page_token": token})
        tasks += p.get("tasks", [])
        token = p.get("next_page_token")
    r["tasks"] = tasks
    return r


def dispara(http, job_id, parametros, token):
    """run_id do run criado. Com o mesmo `token`, a API devolve o run que já existe, sem criar outro."""
    r = http.post("/api/2.2/jobs/run-now", {"job_id": int(job_id), "job_parameters": parametros,
                                             "idempotency_token": token})
    return r["run_id"]


def saida(http, task_run_id):
    return http.get("/api/2.2/jobs/runs/get-output", {"run_id": task_run_id})


def estado(task):
    """'SUCCESS', 'FAILED', 'EXCLUDED', 'SKIPPED'… (formato antigo `state` ou novo `status`)."""
    s = task.get("state") or {}
    if s.get("result_state"):
        return s["result_state"]
    st = task.get("status") or {}
    det = st.get("termination_details") or {}
    return det.get("code") or st.get("state") or s.get("life_cycle_state") or "DESCONHECIDO"


def commit_usado(run_):
    g = run_.get("git_source") or {}
    return (g.get("git_snapshot") or {}).get("used_commit") or g.get("git_commit")


def saida_do_gate(out):
    """(objeto JSON do dbutils.notebook.exit, erro ou None)."""
    nb = out.get("notebook_output") or {}
    if nb.get("truncated"):
        return None, "saída do gate cortada pela API"
    bruto = nb.get("result")
    if not bruto:
        return None, "gate sem saída (dbutils.notebook.exit não rodou)"
    try:
        obj = json.loads(bruto)
    except json.JSONDecodeError:
        return None, "saída do gate não é JSON"
    return (obj, None) if isinstance(obj, dict) else (None, "saída do gate não é objeto JSON")


def confere(run_, job_id, commit, gates_esperados):
    """Confere o que decide antes de ler as saídas. Devolve (erros, {task_key: task})."""
    erros = []
    if str(run_.get("job_id")) != str(job_id):
        erros.append(f"run {run_.get('run_id')} é do job {run_.get('job_id')}, esperado {job_id}")
    usado = commit_usado(run_)
    if not usado:
        erros.append("run sem commit de Git: o Job A precisa ler os gates de Git remoto fixado num commit")
    elif usado != commit:
        erros.append(f"gates do commit {usado[:12]}, esperado {commit[:12]}")
    por_chave = {t.get("task_key"): t for t in run_.get("tasks", [])}
    for g in gates_esperados:
        t = por_chave.get(g)
        if t is None:
            erros.append(f"gate esperado '{g}' não existe no run")
        elif estado(t) != "SUCCESS":
            erros.append(f"gate '{g}' terminou em {estado(t)}")
    return erros, por_chave
