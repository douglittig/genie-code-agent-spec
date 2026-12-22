"""entrega.py — o que o Job B faz com cada run terminado do Job A (degrau 1).

Degrau 1 é só leitura: a triagem vira uma linha em `triagens` e, só com `jira.comenta`, um
comentário no Jira. `processa` é pura: recebe o run e a saída do gate e devolve as linhas de
`execucoes`, a de `triagens` e o comentário. Quem chama as APIs é `ronda`, com os clientes que o
notebook `fabrica/notebooks/entrega` monta.

Cada run termina de um de três jeitos, na coluna `resultado` da etapa `entrega`:

- ok: a triagem foi lida, passando ou não no contrato;
- parado: a entrada recusou a issue, ou o run não é o que a fábrica montou. Encerra a issue;
- falhou: uma tarefa caiu (cluster, tempo, erro). Não diz nada sobre a issue, que volta para a
  fila do disparo até `disparo.max_tentativas`.
"""

import json

from . import config, entrada, execucoes, jira, jobs, tempo, triagem, triagens
from .http import ErroHttp

MARCA = "[fábrica · run {run_id}]"


def parametro(run_, nome):
    for p in run_.get("job_parameters") or []:
        if p.get("name") == nome:
            return p.get("value") if p.get("value") is not None else p.get("default")
    return None


def gates_esperados(fase):
    """{tarefa: notebook no Git} do D7, por fase. No degrau 1 só existe a triagem. A `entrada`
    está aqui porque também decide: é ela que confere quem pôs a label."""
    triagem_ = {"entrada": "fabrica/notebooks/entrada", "gate_contrato": "fabrica/notebooks/gate_contrato"}
    return {"triagem": triagem_}.get(fase, triagem_)


def processa(run_, saida_gate, cfg, classes, run_url=None, agora=None, erro_entrada=None):
    """{'linhas': [...], 'triagem': dict | None, 'comentario': str | None, 'issue_id': str,
    'resultado': str, 'erros': [...], 'alerta': bool}. `erro_entrada` é o erro com que a tarefa
    `entrada` terminou, quando ela não deu certo; `alerta` diz que alguém precisa olhar."""
    issue_id = parametro(run_, "issue_id")
    fase = parametro(run_, "fase") or "triagem"
    job_id, commit = config.job_a(cfg)
    erros, falhas, tasks = jobs.confere(run_, job_id, commit, gates_esperados(fase))
    base = dict(job_run_id=str(run_.get("run_id")), job_id=str(run_.get("job_id")), issue_id=issue_id, fase=fase,
                rodada=int(parametro(run_, "rodada") or 1), versao_gates=jobs.commit_usado(run_), data_carga=agora)
    linhas = []
    for chave in ("entrada", "triagem", "gate_contrato"):
        t = tasks.get(chave)
        if t is not None:
            st = jobs.estado(t)
            linhas.append(execucoes.linha(**base, etapa=chave, resultado="ok" if st == "SUCCESS" else "falhou",
                                          erro=None if st == "SUCCESS" else jobs.motivo(t),
                                          inicio=tempo.de_ms(t.get("start_time")), fim=tempo.de_ms(t.get("end_time"))))

    def sem_triagem(resultado, motivos, alerta, **campos):
        linhas.append(execucoes.linha(**base, etapa="entrega", resultado=resultado, erro="; ".join(motivos)[:2000], **campos))
        return {"linhas": linhas, "triagem": None, "comentario": None, "issue_id": issue_id,
                "resultado": resultado, "erros": motivos, "alerta": alerta}

    if not erros and falhas:
        if entrada.RECUSA in (erro_entrada or ""):
            return sem_triagem("parado", [erro_entrada[erro_entrada.index(entrada.RECUSA):]], False)
        # A tarefa que caiu, não as que só não rodaram por causa dela. O agente não é código
        # fixado e não está em `falhas`, mas costuma ser a causa.
        causas = [f"'{k}' terminou em {jobs.motivo(t)}" for k, t in tasks.items()
                  if jobs.estado(t) != "SUCCESS" and not jobs.estado(t).startswith("UPSTREAM_")]
        return sem_triagem("falhou", causas or falhas, False)
    gate = None
    if not erros:
        gate, erro_saida = jobs.saida_do_gate(saida_gate or {})
        if erro_saida:
            erros.append(erro_saida)
    if not erros:
        # Refaz a checagem que decide, com o código e o schema do mesmo commit (D7).
        refeito = triagem.confere(json.dumps(gate.get("triagem"), ensure_ascii=False) if gate.get("triagem") else "",
                                  issue_id, classes)
        if gate.get("ok") and (refeito["ok"] != gate.get("ok") or refeito["segue"] != gate.get("segue")):
            erros.append("a saída do gate não bate com a checagem refeita pelo Job B")
        if gate.get("ok"):
            refeito["versao_prompt"] = gate.get("versao_prompt")
            gate = refeito
    if erros:
        return sem_triagem("parado", erros, True, contrato_valido=False)
    t = gate.get("triagem") or {}
    linhas.append(execucoes.linha(**base, etapa="entrega", resultado="ok", contrato_valido=gate["ok"],
                                  tamanho=t.get("tamanho"), versao_prompt=gate.get("versao_prompt"),
                                  erro=None if gate["ok"] else "; ".join(gate.get("erros", []))[:2000]))
    comentario = MARCA.format(run_id=run_.get("run_id")) + "\n" + triagem.comentario(gate, run_url)
    sugestao = triagens.linha(gate, run_.get("run_id"), run_url, agora) if gate["ok"] else None
    return {"linhas": linhas, "triagem": sugestao, "comentario": comentario, "issue_id": issue_id, "resultado": "ok",
            "erros": [], "alerta": False}


def ronda(api, http_jira, runs, processados, cfg, classes, agora=None):
    """Uma passada do Job B: (linhas de `execucoes`, linhas de `triagens`, resumo, falhas).
    `http_jira` é None quando `jira.comenta` está desligado: aí nada vai para o Jira.

    Um run com erro (issue apagada, Jira fora do ar) não segura os outros: ele fica em
    `falhas`, sem linha em `execucoes`, e a próxima ronda tenta de novo."""
    linhas, sugestoes, resumo, falhas = [], [], [], []
    for r in runs:
        run_id = r["run_id"]
        if str(run_id) in processados:
            continue
        try:
            run_ = jobs.run(api, run_id)
            tasks = jobs.tarefas(run_)
            gate = tasks.get("gate_contrato")
            saida = jobs.saida(api, gate["run_id"]) if gate and jobs.estado(gate) == "SUCCESS" else {}
            url = f"{cfg['workspace_url'].rstrip('/')}/jobs/{run_['job_id']}/runs/{run_['run_id']}"
            res = processa(run_, saida, cfg, classes, run_url=url, agora=agora,
                           erro_entrada=_erro(api, tasks.get("entrada")))
            if http_jira and res["comentario"] and not ja_comentado(jira.comentarios(http_jira, res["issue_id"]), run_id):
                jira.comenta(http_jira, res["issue_id"], res["comentario"])
        except Exception as e:  # noqa: BLE001 — o notebook falha no fim, com a lista
            falhas.append({"run_id": run_id, "erro": f"{type(e).__name__}: {e}"[:500]})
            continue
        linhas += res["linhas"]
        if res["triagem"]:
            sugestoes.append(res["triagem"])
        resumo.append({"run_id": run_id, "issue_id": res["issue_id"], "resultado": res["resultado"],
                       "erros": res["erros"], "alerta": res["alerta"]})
    return linhas, sugestoes, resumo, falhas


def _erro(api, task):
    """O erro com que a tarefa terminou, ou None. A que nem chegou a rodar pode não ter saída, e
    aí a API recusa a leitura: sem a mensagem, o run conta como queda, nunca como recusa."""
    if task is None or jobs.estado(task) == "SUCCESS":
        return None
    try:
        return jobs.saida(api, task["run_id"]).get("error")
    except ErroHttp:
        return None


def ja_comentado(comentarios, run_id):
    marca = MARCA.format(run_id=run_id)
    return any(marca in c["texto"] for c in comentarios)
