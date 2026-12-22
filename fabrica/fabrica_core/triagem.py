"""triagem.py — gate do contrato da triagem (Job A, etapa 3; `fabrica/notebooks/gate_contrato`).

Além do schema, confere o que o schema não expressa:
  - `issue_id` igual ao do parâmetro do job (o agente não troca de issue);
  - `versao_prompt` igual à do commit do gate (o agente recebeu o prompt e o schema deste commit);
  - S com sinal precisa de 1 a 3 critérios, cada um com DEVE (formato EARS do SDD);
  - IDs de critério sem repetição;
  - nada na resposta com cara de token ou chave: ela vai para tabela e, se ligado, para o Jira;
  - ativo crítico (D13) não segue, seja qual for o tamanho.
`segue` é o que o If/else do Job A lê: verdadeiro só com contrato válido, sinal e nenhum ativo crítico.
"""

import json
import re

from . import contrato, prompts, risco, sanitiza

VERSAO = "0.3.0"
DEVE_RE = re.compile(r"\bDEVE\b|\bSHALL\b")
LIMITE_RESPOSTA = 4000


def confere(resposta, issue_id, classes, versao_prompt=None):
    """`versao_prompt` é a `prompts.identidade` esperada; None não confere (avaliação de rodada antiga)."""
    resultado = {"gate": "gate_contrato", "versao": VERSAO, "issue_id": issue_id, "ok": False, "segue": False,
                 "erros": [], "avisos": [], "triagem": None, "tamanho_resposta": len(resposta or ""),
                 "versao_prompt": versao_prompt}
    obj, erros = contrato.le_resposta(resposta)
    # O JSON lido também: um \\u0041 na resposta esconderia o token de quem só olha o texto cru.
    achados = sanitiza.segredos((resposta or "") + "\n" + json.dumps(obj, ensure_ascii=False))
    if achados:
        # Antes do resto, e sem a triagem no resultado: nenhum erro adiante pode repetir o valor.
        resultado["erros"] = [f"a resposta tem o que parece ser um segredo ({', '.join(achados)}); foi descartada. "
                              "Abra o run, confirme e troque a credencial"]
        return resultado
    if obj is None:
        resultado["erros"] = erros
        return resultado
    if len(resposta) > LIMITE_RESPOSTA:
        resultado["avisos"].append(f"resposta com {len(resposta)} caracteres; o prompt pede no máximo {LIMITE_RESPOSTA}")
    erros = contrato.valida(obj, contrato.carrega("triagem"))
    if erros:
        # O resto supõe os tipos do schema. Sem a triagem no resultado: um campo de outro tipo
        # derrubaria a gravação de todos os runs da ronda.
        resultado["erros"] = erros
        return resultado
    if obj.get("issue_id") != issue_id:
        erros.append(f"issue_id da resposta ({obj.get('issue_id')}) diferente do parâmetro do job ({issue_id})")
    resultado["versao_prompt"] = versao_prompt or obj["versao_prompt"]
    if obj["versao_prompt"] != resultado["versao_prompt"]:
        erros.append(f"a resposta é do prompt {obj['versao_prompt']}, e o deste commit é {versao_prompt}: o campo Prompt "
                     f"da tarefa precisa ter só {prompts.CAMPO_NA_UI}")
    crits = obj.get("criterios") or []
    ids = [c["id"] for c in crits]
    if len(ids) != len(set(ids)):
        erros.append("critérios com ID repetido")
    if obj.get("tamanho") == "S" and obj.get("sinal") == "sinal":
        if not crits:
            erros.append("tamanho S com sinal precisa de 1 a 3 critérios (a mini-spec do Pequeno)")
        for c in crits:
            if not DEVE_RE.search(c["texto"]):
                erros.append(f"critério {c['id']} sem DEVE: use 'QUANDO …, o sistema DEVE …'")
    criticos = risco.ativos_criticos(obj.get("ativos") or [], classes or {})
    if criticos:
        resultado["avisos"].append(f"ativo crítico (D13): {', '.join(criticos)}; a feature vai para o SDD interativo")
    resultado.update(erros=erros, ok=not erros, triagem=obj, ativos_criticos=criticos,
                     segue=not erros and obj.get("sinal") == "sinal" and not criticos,
                     tamanho=obj.get("tamanho"), sinal=obj.get("sinal"))
    return resultado


def comentario(resultado, run_url=None):
    """Texto do comentário de sugestão no Jira, se `jira.comenta` (degrau 1: a fábrica só sugere)."""
    t = resultado.get("triagem") or {}
    linhas = ["[fábrica · triagem · sugestão] Esta é uma sugestão automática; a decisão continua com o time."]
    if not resultado.get("ok"):
        linhas += ["A triagem não passou no contrato e foi descartada:"] + [f"- {e}" for e in resultado.get("erros", [])]
    else:
        linhas += [f"Classificação: {t.get('sinal')} · tamanho {t.get('tamanho')} · confiança {t.get('confianca')}",
                   f"Diagnóstico: {t.get('diagnostico')}"]
        if t.get("ativos"):
            linhas.append("Ativos prováveis: " + ", ".join(t["ativos"]))
        for c in t.get("criterios") or []:
            linhas.append(f"{c['id']}: {c['texto']}")
        for p in t.get("perguntas_abertas") or []:
            linhas.append(f"Pergunta: {p}")
        for a in resultado.get("avisos", []):
            linhas.append(f"Aviso: {a}")
    if run_url:
        linhas.append(f"Run: {run_url}")
    return "\n".join(linhas)
