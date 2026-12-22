"""jobs.py — leitura de runs pela Jobs API 2.2 e conferência de um run do Job A.

O Job B não confia em nada que o agente alcança (D7): nem em task values, nem no
Volume, nem na tabela de execuções. Ele lê o run pela API, confere o job, o commit, a
origem e o caminho de cada gate e o estado de cada tarefa, e lê a saída de cada gate por
get-output.
"""

import json

TERMINAIS = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}
NAO_PEDIDA = {"EXCLUDED", "DISABLED"}  # alguém rodou o job sem a tarefa: não é queda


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


def motivo(task):
    """O estado e, se a API disser, por quê: 'FAILED (CLUSTER_ERROR): …'."""
    det = (task.get("status") or {}).get("termination_details") or {}
    texto = det.get("message") or (task.get("state") or {}).get("state_message") or ""
    codigo = f" ({det['code']})" if det.get("code") and det["code"] != estado(task) else ""
    return estado(task) + codigo + (f": {texto[:300]}" if texto else "")


def tarefas(run_):
    """{task_key: tarefa}, com a tentativa mais nova. Com retry ou *Repair run*, a mesma tarefa
    pode vir mais de uma vez, cada uma com o seu run_id."""
    saida = {}
    for t in run_.get("tasks", []):
        atual = saida.get(t.get("task_key"))
        if atual is None or _ordem(t) >= _ordem(atual):
            saida[t.get("task_key")] = t
    return saida


def _ordem(task):
    return task.get("start_time") or 0, task.get("attempt_number") or 0


def confere_identidade(http, job_id, run_as):
    """Erro, ou None, se o job roda como `run_as`. É a definição atual do job: a API de runs não
    diz com que identidade cada um rodou."""
    quem = http.get("/api/2.2/jobs/get", {"job_id": job_id}).get("run_as_user_name")
    if str(quem or "").lower() == run_as.lower():
        return None
    return (f"o Job A ({job_id}) roda como {quem or 'identidade que a API não informou'}, esperado {run_as}: "
            "o agente alcança tudo o que o Run as alcança. Corrija o job antes de seguir")


def _commit(obj):
    g = obj.get("git_source") or {}
    return (g.get("git_snapshot") or {}).get("used_commit") or g.get("git_commit")


def commit_usado(run_):
    """O commit do run. A API pode devolver o `git_source` do run vazio e só preencher o de cada tarefa."""
    return _commit(run_) or next(filter(None, map(_commit, run_.get("tasks") or [])), None)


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


def confere(run_, job_id, commit, notebooks):
    """Confere o que decide antes de ler as saídas. `notebooks` é {task_key: caminho no Git} das
    tarefas de código fixado. Devolve (desvios, falhas, {task_key: tarefa}):

    - desvio: o run não é o que a fábrica montou (outro job, outro commit, gate de outro lugar ou
      que ninguém pediu). Para, e alguém olha;
    - falha: a tarefa caiu (cluster, tempo, erro). O run não diz nada sobre a issue."""
    desvios, falhas = [], []
    if str(run_.get("job_id")) != str(job_id):
        desvios.append(f"run {run_.get('run_id')} é do job {run_.get('job_id')}, esperado {job_id}")
    por_chave = tarefas(run_)
    # O do run e o de cada gate: basta um diferente para o run não ser o que a fábrica montou.
    usados = [_commit(run_)] + [_commit(por_chave[k]) for k in notebooks if k in por_chave]
    desvios += [f"gates do commit {u[:12]}, esperado {commit[:12]}" for u in dict.fromkeys(usados) if u and u != commit]
    # Run cancelado na fila pode terminar sem tarefa nenhuma: é queda, não job adulterado.
    caiu = estado(run_) not in ("SUCCESS", "SUCCESS_WITH_FAILURES", "DESCONHECIDO")
    for chave, caminho in notebooks.items():
        t = por_chave.get(chave)
        if t is None:
            if caiu:
                falhas.append(f"'{chave}' não rodou: o run terminou em {motivo(run_)}")
            else:
                desvios.append(f"gate esperado '{chave}' não existe no run")
            continue
        nb = t.get("notebook_task") or {}
        # Mesmo com o commit certo no run, cada tarefa pode ignorá-lo e ler um notebook do workspace.
        if nb.get("source") == "WORKSPACE":
            desvios.append(f"gate '{chave}' veio do workspace, não do commit fixado")
        elif (nb.get("notebook_path") or "").removesuffix(".py") != caminho:
            desvios.append(f"gate '{chave}' rodou {nb.get('notebook_path') or 'algo que não é notebook'}, esperado {caminho}")
        elif not (_commit(t) or _commit(run_)) and estado(t) == "SUCCESS":
            # Só de quem rodou: com o Git fora do ar a tarefa cai sem commit, e isso é queda.
            desvios.append(f"gate '{chave}' sem commit de Git: o Job A precisa lê-lo de Git remoto fixado num commit")
        if estado(t) in NAO_PEDIDA:
            desvios.append(f"gate '{chave}' terminou em {estado(t)}")
        elif estado(t) != "SUCCESS":
            falhas.append(f"'{chave}' terminou em {motivo(t)}")
    return desvios, falhas, por_chave
