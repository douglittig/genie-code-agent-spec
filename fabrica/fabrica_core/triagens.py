"""triagens.py — linhas de `<catalogo_dev>.fabrica.triagens`: o que a triagem disse, por run.

Escrita só pelo Job B, e só com triagem que passou no contrato. O time não lê esta tabela antes
de decidir: grava a decisão em `decisoes_triagem` e compara pela view `triagem_comparada`
(`degraus/sql/0_tabelas.sql`). Quem vê a sugestão antes tende a concordar com ela.
"""

COLUNAS = [
    ("job_run_id", "STRING"), ("issue_id", "STRING"), ("sinal", "STRING"), ("tamanho", "STRING"),
    ("confianca", "STRING"), ("diagnostico", "STRING"), ("ativos", "ARRAY<STRING>"),
    ("criterios", "ARRAY<STRUCT<id: STRING, texto: STRING>>"), ("perguntas_abertas", "ARRAY<STRING>"),
    ("avisos", "ARRAY<STRING>"), ("versao_prompt", "STRING"), ("run_url", "STRING"), ("data_carga", "TIMESTAMP"),
]
SCHEMA_DDL = ", ".join(f"{c} {t}" for c, t in COLUNAS)


def ddl(tabela):
    return f"CREATE TABLE IF NOT EXISTS {tabela} ({SCHEMA_DDL})"


def linha(resultado, run_id, run_url=None, agora=None):
    """Linha a partir do resultado de `triagem.confere` (só com `ok`)."""
    t = resultado["triagem"]
    return {"job_run_id": str(run_id), "issue_id": t["issue_id"], "sinal": t["sinal"], "tamanho": t["tamanho"],
            "confianca": t["confianca"], "diagnostico": t["diagnostico"], "ativos": t.get("ativos") or [],
            "criterios": t.get("criterios") or [], "perguntas_abertas": t.get("perguntas_abertas") or [],
            "avisos": resultado.get("avisos") or [], "versao_prompt": resultado.get("versao_prompt"),
            "run_url": run_url, "data_carga": agora}


def merge(tabela, origem):
    """Um run, uma linha: rodar o Job B de novo não muda o que já foi gravado."""
    return f"MERGE INTO {tabela} t USING {origem} s ON t.job_run_id = s.job_run_id WHEN NOT MATCHED THEN INSERT *"
