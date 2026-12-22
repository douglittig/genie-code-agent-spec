"""linha_base.py — tempo de cada etapa do time-piloto, antes do primeiro agente (degrau 0).

Calcula o que dá para tirar do Jira e do Git. CI, release e manutenção dependem do
sistema de CI e de incidentes de cada ambiente e ficam para um módulo próprio.

| etapa         | de…                                           | até…                                   | item     |
|---------------|-----------------------------------------------|----------------------------------------|----------|
| ponta_a_ponta | issue criada                                  | último PR mesclado com a chave          | issue    |
| plan          | issue criada                                  | 1ª entrada num status de construção     | issue    |
| build         | 1ª entrada num status de construção           | 1º PR aberto com a chave, mesclado ou não | issue  |
| review        | PR aberto                                     | última aprovação antes do merge         | PR       |

A janela é a do merge: entram os PRs mesclados nela e as issues que eles citam, criadas quando for.

PR sem chave de issue do projeto no título ou na branch fica fora da ponta a ponta; a fração
fica no `resumo` (`fracao_pr_sem_chave`), para ir ao `ambiente/decisoes.md`. Os reverts da janela
também (`fracao_reverts`): são o ponto de partida da meta de qualidade.
"""

from . import git_api, jira, tempo

ETAPAS = ("plan", "build", "review", "ponta_a_ponta")


def _linha(item, etapa, inicio, fim, fonte):
    h = tempo.horas(inicio, fim)
    if h is None or h < 0:
        return None
    return {"item_id": item, "etapa": etapa, "inicio": inicio, "fim": fim, "horas_espera": h, "fonte": fonte}


def mesclados_desde(prs, desde):
    """Os PRs mesclados de `desde` (ISO 8601) em diante. É o merge que põe um PR na janela, e não a
    última atualização: um comentário num PR antigo não o traz de volta."""
    corte = tempo.data(desde)
    return [p for p in prs if p.get("estado") == "mesclado" and p.get("mesclado") and tempo.data(p["mesclado"]) >= corte]


def chaves(prs, projeto):
    """As issues do projeto que esses PRs citam."""
    return sorted({c for p in prs for c in git_api.chaves_de_issue(p, projeto)})


def calcula(issues, prs, mesclados, aprovacoes_por_pr, status_construcao, projeto):
    """(linhas, resumo). `mesclados` são os PRs da janela, e `issues`, as que eles citam, criadas
    quando for: partir das issues criadas na janela esconderia as que demoram mais do que ela.
    `prs` vai mais para trás e serve para achar o 1º PR de cada issue. `aprovacoes_por_pr`:
    {pr_id: [aprovação]}."""
    construcao = {s.lower() for s in status_construcao}
    abertos, entregues = {}, {}
    for destino, lista in ((abertos, prs), (entregues, mesclados)):
        for p in lista:
            for c in git_api.chaves_de_issue(p, projeto):
                destino.setdefault(c, []).append(p)

    linhas = []
    for i in issues:
        chave = i.get("key")
        criada = tempo.data(i.get("fields", {}).get("created"))
        entrada = next((tempo.data(q) for q, _, para in jira.transicoes_de_status(i)
                        if (para or "").lower() in construcao), None)
        ultimo_merge = max((tempo.data(p["mesclado"]) for p in entregues.get(chave, [])), default=None)
        primeiro_pr = min((tempo.data(p["criado"]) for p in abertos.get(chave, []) if p.get("criado")), default=None)
        linhas += [_linha(chave, "ponta_a_ponta", criada, ultimo_merge, "jira+git"),
                   _linha(chave, "plan", criada, entrada, "jira"),
                   _linha(chave, "build", entrada, primeiro_pr, "jira+git")]
    for p in mesclados:
        fim_merge = tempo.data(p["mesclado"])
        aprov = [tempo.data(a["quando"]) for a in aprovacoes_por_pr.get(p["id"], []) if a.get("quando")]
        aprov = [a for a in aprov if a <= fim_merge]
        linhas.append(_linha(p["id"], "review", tempo.data(p.get("criado")), max(aprov) if aprov else fim_merge, "git"))
    linhas = [l for l in linhas if l]

    def fracao(n):
        return round(n / len(mesclados), 3) if mesclados else None
    reverts = sum(git_api.eh_revert(p) for p in mesclados)
    achadas = {i.get("key") for i in issues}
    resumo = {"prs_mesclados": len(mesclados),
              "fracao_pr_sem_chave": fracao(sum(not git_api.chaves_de_issue(p, projeto) for p in mesclados)),
              "reverts": reverts, "fracao_reverts": fracao(reverts), "issues": len(issues),
              "issues_nao_achadas": len(set(entregues) - achadas),
              "issues_com_historico_cortado": sum(jira.historico_cortado(i) for i in issues)}
    return linhas, resumo


def por_etapa(linhas):
    """Quantos itens cada etapa mediu, a mediana e o p85, em dias. O número de itens vai junto: a
    etapa que terminou antes de começar (PR aberto antes de mudar o status) não entra na conta."""
    saida = {}
    for etapa in ETAPAS:
        horas = [float(l["horas_espera"]) for l in linhas if l["etapa"] == etapa]
        saida[f"{etapa}_itens"] = len(horas)
        for nome, v in zip(("mediana", "p85"), mediana_p85(horas), strict=True):
            saida[f"{etapa}_{nome}_dias"] = round(v / 24, 2) if v is not None else None
    return saida


def mediana_p85(valores):
    v = sorted(x for x in valores if x is not None)
    if not v:
        return None, None

    def q(p):
        k = (len(v) - 1) * p
        b = int(k)
        return round(v[b] + (v[min(b + 1, len(v) - 1)] - v[b]) * (k - b), 2)
    return q(0.5), q(0.85)


COLUNAS = [("item_id", "STRING"), ("etapa", "STRING"), ("inicio", "TIMESTAMP"), ("fim", "TIMESTAMP"),
           ("horas_espera", "DOUBLE"), ("fonte", "STRING"), ("data_carga", "TIMESTAMP")]
SCHEMA_DDL = ", ".join(f"{c} {t}" for c, t in COLUNAS)


def ddl(tabela):
    return f"CREATE TABLE IF NOT EXISTS {tabela} ({SCHEMA_DDL})"


def merge(tabela, origem):
    return (f"MERGE INTO {tabela} t USING {origem} s ON t.item_id = s.item_id AND t.etapa = s.etapa "
            f"WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
