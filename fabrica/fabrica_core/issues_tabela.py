"""issues_tabela.py — a issue lida de uma tabela do Unity Catalog, no lugar da API do Jira.

Uma extração do Jira mantém as tabelas, e `degraus/sql/0_issues.sql` põe por cima delas a view
`issues`, com as colunas de `COLUNAS`, e a `issues_fabrica`, só com as issues da label (a única
que o agente lê). Este módulo converte cada linha para o formato da API do Jira, e o resto do
núcleo (`entrada`, `linha_base`, `jira`) não sabe de onde a issue veio.

A linha é lida como JSON (`to_json`), e não como Row: o carimbo de hora vem com o fuso escrito,
sem depender do fuso do cluster.
"""

import json

from . import sanitiza

COLUNAS = [
    ("issue_id", "STRING"), ("titulo", "STRING"), ("descricao", "STRING"), ("labels", "ARRAY<STRING>"),
    ("status", "STRING"), ("criada_em", "TIMESTAMP"), ("criador_id", "STRING"),
    ("historico", "ARRAY<STRUCT<quando: TIMESTAMP, autor_id: STRING, campo: STRING, de: STRING, para: STRING>>"),
    ("historico_completo", "BOOLEAN"),
    ("comentarios", "ARRAY<STRUCT<id: STRING, autor_id: STRING, autor_nome: STRING, texto: STRING, criado_em: TIMESTAMP>>"),
]
NOMES = [c for c, _ in COLUNAS]


def _documento(texto):
    """Descrição ou comentário: texto simples, ou o ADF do Jira guardado como JSON."""
    t = (texto or "").strip()
    if t.startswith("{"):
        try:
            obj = json.loads(t)
        except json.JSONDecodeError:
            return texto
        if isinstance(obj, dict) and obj.get("type") == "doc":
            return obj
    return texto


def _lista(linha, coluna):
    v = linha.get(coluna)
    if v is None:
        return []
    if not isinstance(v, list):  # texto passaria no `in` por pedaço: 'fabrica' em 'nao-fabrica'
        raise ValueError(f"{linha.get('issue_id')}: a coluna '{coluna}' precisa ser ARRAY, veio {type(v).__name__}")
    return v


def issue(linha):
    """Linha da tabela no formato de `jira.issue(..., changelog=True)`.

    Sem `historico_completo`, o autor de cada mudança sai vazio: o histórico ainda serve para
    medir tempo de status, mas não prova quem pôs a label, e a entrada recusa."""
    completo = linha.get("historico_completo") is True
    historias = [{"created": h.get("quando"), "author": {"accountId": h.get("autor_id") if completo else None},
                  "items": [{"field": h.get("campo"), "fromString": h.get("de"), "toString": h.get("para")}]}
                 for h in _lista(linha, "historico")]
    return {"key": linha.get("issue_id"),
            "fields": {"summary": linha.get("titulo") or "", "description": _documento(linha.get("descricao")),
                       "labels": _lista(linha, "labels"), "status": {"name": linha.get("status")},
                       "created": linha.get("criada_em"), "creator": {"accountId": linha.get("criador_id")}},
            "changelog": {"histories": historias, "total": len(historias) + (0 if completo else 1)}}


def comentarios(linha):
    """Comentários no formato de `jira.comentarios`, do mais antigo para o mais novo."""
    saida = [{"id": c.get("id"), "autor": c.get("autor_nome") or "", "conta": c.get("autor_id") or "",
              "texto": sanitiza.adf_para_texto(_documento(c.get("texto"))).strip(), "criado": c.get("criado_em")}
             for c in _lista(linha, "comentarios")]
    return sorted(saida, key=lambda c: c["criado"] or "")


def le(spark, tabela, onde, args):
    """Linhas (dict) de `tabela` que atendem à condição `onde`, com os valores em `args`."""
    faltam = [c for c in NOMES if c not in spark.table(tabela).columns]
    if faltam:
        raise ValueError(f"{tabela}: faltam as colunas {', '.join(faltam)} (fabrica/degraus/sql/0_issues.sql)")
    return [json.loads(r.linha) for r in spark.sql(f"SELECT to_json(struct(*)) AS linha FROM {tabela} WHERE {onde}", args=args).collect()]


def uma(spark, tabela, issue_id):
    """A linha da issue, ou None. Duas linhas é erro da view, não escolha da fábrica."""
    linhas = le(spark, tabela, "issue_id = :issue_id", {"issue_id": issue_id})
    if len(linhas) > 1:
        raise ValueError(f"{tabela}: {len(linhas)} linhas para {issue_id}; a view precisa de uma por issue")
    return linhas[0] if linhas else None


def por_chaves(spark, tabela, chaves):
    """As linhas dessas issues, sem olhar a data de criação. A lista vai num texto só, separado por
    vírgula, que a chave não tem: parâmetro de tipo ARRAY depende da versão do Spark."""
    if not chaves:
        return []
    return le(spark, tabela, "array_contains(split(:chaves, ','), issue_id)", {"chaves": ",".join(chaves)})


def ultima_novidade(spark, tabela, prefixo):
    """Epoch (ms) da criação, mudança ou comentário mais recente no projeto, ou None sem issue."""
    r = spark.sql("SELECT unix_millis(max(greatest(criada_em, array_max(historico.quando), array_max(comentarios.criado_em)))) "
                  f"AS ms FROM {tabela} WHERE startswith(issue_id, :prefixo)", args={"prefixo": prefixo}).collect()
    return r[0].ms if r else None


def envelhecida(ultima_ms, agora_ms, max_horas):
    """Motivo para desconfiar da extração, ou None. Sem isto, extração parada é uma fábrica verde
    que não faz nada."""
    if ultima_ms is None:
        return "nenhuma issue do projeto na view `issues`: confira a extração do Jira e jira.projeto"
    horas = (agora_ms - ultima_ms) / 3_600_000
    if horas <= max_horas:
        return None
    return (f"a última novidade nas issues tem {horas:.0f} h (limite: {max_horas} h, em jira.frescor_max_horas). "
            "A extração do Jira parou, ou o projeto está parado")
