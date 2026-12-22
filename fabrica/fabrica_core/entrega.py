"""entrega.py — o que o Job B faz com cada run terminado do Job A (degrau 1).

Degrau 1 é só leitura: a fábrica comenta a triagem no Jira como sugestão. Esta função
é pura: recebe o run e a saída do gate e devolve as linhas de `execucoes` e o
comentário. Quem chama a API é o notebook `fabrica/notebooks/entrega`.
"""

import json

from . import config, execucoes, jobs, tempo, triagem

MARCA = "[fábrica · run {run_id}]"


def parametro(run_, nome):
    for p in run_.get("job_parameters") or []:
        if p.get("name") == nome:
            return p.get("value") if p.get("value") is not None else p.get("default")
    return None


def gates_esperados(fase):
    """Lista do D7 por saída do roteador. No degrau 1 só existe a triagem."""
    return {"triagem": ["gate_contrato"]}.get(fase, ["gate_contrato"])


def processa(run_, saida_gate, cfg, classes, run_url=None, agora=None):
    """{'linhas': [...], 'comentario': str | None, 'issue_id': str, 'resultado': str}."""
    issue_id = parametro(run_, "issue_id")
    fase = parametro(run_, "fase") or "triagem"
    job_id, commit = config.job_a(cfg)
    erros, tasks = jobs.confere(run_, job_id, commit, gates_esperados(fase))
    base = dict(job_run_id=str(run_.get("run_id")), job_id=str(run_.get("job_id")), issue_id=issue_id, fase=fase,
                rodada=int(parametro(run_, "rodada") or 1), versao_gates=jobs.commit_usado(run_), data_carga=agora)
    linhas = []
    for chave in ("entrada", "triagem", "gate_contrato"):
        t = tasks.get(chave)
        if t is not None:
            st = jobs.estado(t)
            linhas.append(execucoes.linha(**base, etapa=chave, resultado="ok" if st == "SUCCESS" else "falhou",
                                          erro=None if st == "SUCCESS" else st,
                                          inicio=tempo.de_ms(t.get("start_time")), fim=tempo.de_ms(t.get("end_time"))))
    entrada = tasks.get("entrada")
    if entrada is not None and jobs.estado(entrada) != "SUCCESS":
        linhas.append(execucoes.linha(**base, etapa="entrega", resultado="parado", erro="entrada recusou o run"))
        return {"linhas": linhas, "comentario": None, "issue_id": issue_id, "resultado": "parado"}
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
        linhas.append(execucoes.linha(**base, etapa="entrega", resultado="parado", contrato_valido=False,
                                      erro="; ".join(erros)[:2000]))
        return {"linhas": linhas, "comentario": None, "issue_id": issue_id, "resultado": "parado", "erros": erros}
    t = gate.get("triagem") or {}
    linhas.append(execucoes.linha(**base, etapa="entrega", resultado="ok", contrato_valido=gate["ok"],
                                  tamanho=t.get("tamanho"), versao_prompt=gate.get("versao_prompt"),
                                  erro=None if gate["ok"] else "; ".join(gate.get("erros", []))[:2000]))
    comentario = MARCA.format(run_id=run_.get("run_id")) + "\n" + triagem.comentario(gate, run_url)
    return {"linhas": linhas, "comentario": comentario, "issue_id": issue_id, "resultado": "ok"}


def ja_comentado(comentarios, run_id):
    marca = MARCA.format(run_id=run_id)
    return any(marca in c["texto"] for c in comentarios)
