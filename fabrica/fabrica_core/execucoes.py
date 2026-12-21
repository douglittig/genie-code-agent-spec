"""execucoes.py — linhas de `<catalogo_dev>.fabrica.execucoes` (handoff, seção 9.3).

Escrita só pelo Job B, com MERGE por (job_run_id, etapa): cada run é processado uma
vez, e rodar o Job B de novo não duplica nada.
"""

COLUNAS = [
    ("job_run_id", "STRING"), ("job_id", "STRING"), ("etapa", "STRING"), ("issue_id", "STRING"),
    ("fase", "STRING"), ("pr_id", "STRING"), ("rodada", "INT"), ("tamanho", "STRING"),
    ("resultado", "STRING"), ("veredito", "STRING"), ("decisao_humana", "STRING"),
    ("aprovado_por", "STRING"), ("artefato_sha256", "STRING"), ("revertido_30d", "BOOLEAN"),
    ("contrato_valido", "BOOLEAN"), ("erro", "STRING"), ("versao_prompt", "STRING"),
    ("versao_gates", "STRING"), ("inicio", "TIMESTAMP"), ("fim", "TIMESTAMP"),
    ("dbus", "DECIMAL(18,6)"), ("custo_usd_lista", "DECIMAL(18,2)"), ("data_carga", "TIMESTAMP"),
]
NOMES = [c for c, _ in COLUNAS]
SCHEMA_DDL = ", ".join(f"{c} {t}" for c, t in COLUNAS)
ATUALIZAVEIS_DEPOIS = ("decisao_humana", "aprovado_por", "artefato_sha256", "revertido_30d")


def ddl(tabela):
    return f"CREATE TABLE IF NOT EXISTS {tabela} ({SCHEMA_DDL})"


def linha(**campos):
    desconhecidos = set(campos) - set(NOMES)
    if desconhecidos:
        raise ValueError(f"colunas que não existem em execucoes: {', '.join(sorted(desconhecidos))}")
    return {c: campos.get(c) for c in NOMES}


def merge(tabela, origem):
    """MERGE da view `origem` em `tabela`. Linha já gravada só muda nas colunas que o
    Job B atualiza depois (decisão humana, aprovação, revert); o resto fica como foi."""
    sets = ", ".join(f"t.{c} = coalesce(s.{c}, t.{c})" for c in ATUALIZAVEIS_DEPOIS)
    return (f"MERGE INTO {tabela} t USING {origem} s "
            f"ON t.job_run_id = s.job_run_id AND t.etapa = s.etapa "
            f"WHEN MATCHED THEN UPDATE SET {sets} "
            f"WHEN NOT MATCHED THEN INSERT *")
