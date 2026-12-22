"""disparo.py — o Job B chama o Job A para cada issue nova com a label (desligado por padrão).

Substitui a automação do Jira quando a issue vem de tabela. A issue passa pela mesma checagem da
tarefa de entrada, aqui fora do alcance do agente, e só depois gasta um run. Cada issue é
disparada uma vez: a linha `disparo` em `execucoes` marca a que já foi e, se a gravação falhar,
o `idempotency_token` faz a Jobs API devolver o mesmo run. Triar de novo é `run-now` à mão.

A exceção é o run que caiu (`resultado = 'falhou'`): ele não disse nada sobre a issue, que é
disparada de novo até `disparo.max_tentativas`. Daí em diante, só à mão.
"""

from collections import Counter

from . import config, entrada, execucoes, jira, jobs

FASE = "triagem"


def situacao(linhas):
    """(encerradas, quedas) a partir das linhas de `execucoes` (issue_id, job_run_id, etapa,
    resultado). Encerrada é a issue com um run em andamento ou com um que chegou ao fim; `quedas`
    conta os runs que caíram, por issue."""
    runs = {}
    for l in linhas:
        chave = (l["issue_id"], l["job_run_id"])
        runs.setdefault(chave, None)
        if l["etapa"] == "entrega":
            runs[chave] = l["resultado"]
    encerradas = {issue for (issue, _), r in runs.items() if r != "falhou"}
    return encerradas, Counter(issue for (issue, _), r in runs.items() if r == "falhou")


def candidatas(issues, encerradas, quedas, cfg):
    """(ids a disparar, da issue mais antiga para a mais nova; recusadas com os motivos; esgotadas)."""
    ids, recusadas, esgotadas = [], [], []
    for i in sorted(issues, key=lambda i: i["fields"].get("created") or ""):
        chave = i.get("key")
        if chave in encerradas or chave in ids:
            continue
        if quedas.get(chave, 0) >= config.disparo_tentativas(cfg):
            esgotadas.append(chave)
            continue
        motivos = entrada.confere(chave, FASE, i, cfg)
        if motivos:
            recusadas.append({"issue_id": chave, "motivos": motivos})
        else:
            ids.append(chave)
    return ids, recusadas, esgotadas


def ronda(api, issues, encerradas, quedas, cfg, agora=None):
    """(linhas de `execucoes`, resumo, falhas). Erro numa issue não segura as outras."""
    job_id, _ = config.job_a(cfg)
    maximo = config.disparo_max(cfg)
    ids, recusadas, esgotadas = candidatas(issues, encerradas, quedas, cfg)
    linhas, falhas = [], []
    for chave in ids[:maximo]:
        # O número da tentativa entra no token: com o mesmo, a API devolveria o run que caiu.
        n = quedas.get(chave, 0)
        try:
            run_id = jobs.dispara(api, job_id, {"issue_id": chave, "fase": FASE}, f"{FASE}-{chave}" + (f"-{n + 1}" if n else ""))
        except Exception as e:  # noqa: BLE001 — o notebook falha no fim, com a lista
            falhas.append({"issue_id": chave, "erro": f"{type(e).__name__}: {e}"[:500]})
            continue
        linhas.append(execucoes.linha(job_run_id=str(run_id), job_id=job_id, etapa="disparo", issue_id=chave,
                                      fase=FASE, rodada=1, resultado="ok", inicio=agora, data_carga=agora))
    resumo = {"disparadas": [l["issue_id"] for l in linhas], "na_fila": len(ids[maximo:]), "recusadas": recusadas,
              "esgotadas": esgotadas}
    return linhas, resumo, falhas


def condicao(cfg):
    """(WHERE, args) das issues com a label, do projeto da fábrica, para `issues_tabela.le`."""
    return ("startswith(issue_id, :prefixo) AND array_contains(labels, :label)",
            {"prefixo": jira.prefixo(cfg), "label": cfg["jira"]["label_fabrica"]})
