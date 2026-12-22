"""evals.py — a triagem do agente contra a decisão das pessoas (degrau 1; `fabrica/avalia.py`).

Serve às duas medições: à mão, antes de montar o Job A, e em sombra, no aceite. Acerto sozinho não
diz nada: se 80% das issues são "sinal", quem responde sempre "sinal" acerta 80%. Por isso cada
medida sai ao lado do que faria quem chuta a classe mais comum, e a régua (`regua.json`) é fechada
com o dono da decisão antes de o resultado aparecer.

Uma resposta é um par (sinal, tamanho); None é resposta que não passou no contrato, e conta como erro.
"""

from collections import Counter
from itertools import combinations

SINAIS = ("sinal", "ruido", "pergunta")
TAMANHOS = "SMLC"
GABARITO = "gabarito"
REGUA = {"acordo_sinal_min": float, "sinal_como_ruido_max": int, "acordo_tamanho_min": float, "casos_min": int,
         "casos_min_sombra": int, "repeticao_casos_min": int, "repeticao_vezes": int}


def par(linha, sinal, tamanho, onde):
    """(sinal, tamanho) das duas colunas da linha, ou erro que diz onde."""
    s = (linha.get(sinal) or "").strip().lower().replace("í", "i")
    t = (linha.get(tamanho) or "").strip().upper()
    if s not in SINAIS or len(t) != 1 or t not in TAMANHOS:
        raise ValueError(f"{onde}: sinal {s!r} e tamanho {t!r}; use {', '.join(SINAIS)} e {', '.join(TAMANHOS)}")
    return s, t


def decisoes(linhas):
    """{issue_id: {quem: (sinal, tamanho)}} de `decisoes.csv`."""
    saida = {}
    for n, l in enumerate(linhas, start=2):
        issue, quem = (l.get("issue_id") or "").strip(), (l.get("quem") or "").strip().lower()
        if not issue or not quem:
            raise ValueError(f"decisoes.csv, linha {n}: faltam issue_id ou quem")
        if quem in saida.setdefault(issue, {}):
            raise ValueError(f"decisoes.csv, linha {n}: '{quem}' já decidiu {issue}")
        saida[issue][quem] = par(l, "sinal", "tamanho", f"decisoes.csv, linha {n}")
    return saida


def gabarito(decisoes_):
    """({issue: (sinal, tamanho)}, [issues sem gabarito]). Vale a linha `gabarito`; sem ela, a resposta
    em que duas pessoas ou mais concordaram. Discordância sem `gabarito` fica de fora."""
    certo, sem = {}, []
    for issue, por in decisoes_.items():
        pessoas = [v for q, v in por.items() if q != GABARITO]
        if GABARITO in por:
            certo[issue] = por[GABARITO]
        elif len(pessoas) > 1 and len(set(pessoas)) == 1:
            certo[issue] = pessoas[0]
        else:
            sem.append(issue)
    return certo, sorted(sem)


def intervalo(k, n, z=1.96):
    """Intervalo de 95% (Wilson) da taxa real, dado k acertos em n."""
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    meio, raio = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return round(max(0.0, meio - raio), 3), round(min(1.0, meio + raio), 3)


def mede(pares):
    """Medidas de [(issue, referência, resposta)]. O tamanho só conta quando os dois dizem "sinal":
    ruído não tem tamanho que importe."""
    n = len(pares)
    bateu = sum(r is not None and r[0] == g[0] for _, g, r in pares)
    tam = [abs(TAMANHOS.index(g[1]) - TAMANHOS.index(r[1])) for _, g, r in pares if r and g[0] == r[0] == "sinal"]
    comum = max(Counter(g[0] for _, g, _ in pares).values(), default=0)
    return {"casos": n, "sem_resposta": [i for i, _, r in pares if r is None],
            "sinal": bateu / n if n else None, "sinal_ic95": intervalo(bateu, n), "sinal_acertos": bateu,
            "sinal_de_quem_chuta": comum / n if n else None,
            "sinal_como_ruido": [i for i, g, r in pares if r and g[0] == "sinal" and r[0] == "ruido"],
            "tamanho_casos": len(tam), "tamanho_exato": tam.count(0) / len(tam) if tam else None,
            "tamanho_folga_1": sum(d <= 1 for d in tam) / len(tam) if tam else None}


def entre_pessoas(decisoes_):
    """As mesmas medidas, de uma pessoa contra a outra: o teto do que dá para pedir ao agente."""
    return mede([(issue, a, b) for issue, por in decisoes_.items()
                 for a, b in combinations([v for q, v in sorted(por.items()) if q != GABARITO], 2)])


def repeticao(respostas, vezes):
    """(casos com `vezes` respostas ou mais, os que mudaram de `sinal` entre elas)."""
    repetidos = {i: rs for i, rs in respostas.items() if len(rs) >= vezes}
    return sorted(repetidos), sorted(i for i, rs in repetidos.items() if len({r and r[0] for r in rs}) > 1)


def confere_regua(regua):
    """Lista de erros da régua. Placeholder esquecido quem recusa é `config.carrega`."""
    erros = [f"falta {k}" for k in REGUA if k not in regua]
    for k, tipo in REGUA.items():
        v = regua.get(k, 0)
        if isinstance(v, bool) or not isinstance(v, (int, float) if tipo is float else int) or v < 0 or (tipo is float and v > 1):
            erros.append(f"{k} = {v!r}: esperado " + ("fração de 0 a 1" if tipo is float else "inteiro a partir de 0"))
    return erros + [f"{k} vazio: a régua é fechada com o dono antes do primeiro resultado"
                    for k in ("fechada_por", "fechada_em") if not str(regua.get(k) or "").strip()]


def julga(m, regua, casos_min, repetidos=None, mudaram=None):
    """[(regra, passou, medido)]. Medida que não deu para tirar não passa."""
    def fr(v):
        return "não medido" if v is None else f"{v:.0%}"
    chute = m["sinal_de_quem_chuta"]
    regras = [
        (f"pelo menos {casos_min} casos", m["casos"] >= casos_min, str(m["casos"])),
        (f"acordo em sinal de {fr(regua['acordo_sinal_min'])} ou mais",
         m["sinal"] is not None and m["sinal"] >= regua["acordo_sinal_min"], fr(m["sinal"])),
        ("acordo em sinal maior que o de quem chuta a classe mais comum",
         m["sinal"] is not None and m["sinal"] > chute, f"{fr(m['sinal'])} contra {fr(chute)}"),
        (f"no máximo {regua['sinal_como_ruido_max']} sinal chamado de ruído",
         len(m["sinal_como_ruido"]) <= regua["sinal_como_ruido_max"], ", ".join(m["sinal_como_ruido"]) or "0"),
        (f"acordo em tamanho, com folga de 1 nível, de {fr(regua['acordo_tamanho_min'])} ou mais",
         m["tamanho_folga_1"] is not None and m["tamanho_folga_1"] >= regua["acordo_tamanho_min"],
         f"{fr(m['tamanho_folga_1'])} em {m['tamanho_casos']} casos"),
    ]
    if repetidos is not None:
        minimo, vezes = regua["repeticao_casos_min"], regua["repeticao_vezes"]
        regras.append((f"{minimo} casos ou mais repetidos {vezes} vezes, sem mudar de sinal",
                       len(repetidos) >= minimo and not mudaram,
                       f"{len(repetidos)} repetidos" + (f"; mudaram: {', '.join(mudaram)}" if mudaram else "")))
    return regras
