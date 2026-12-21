# Política de review

Escrita pelo tech lead: o juiz (degrau 3) e o revisor em sombra (degrau S) revisam só contra ela.
Muda só com ok do tech lead. Cada regra diz o que é sério, por quê e como reconhecer.

## Sério (bloqueia)

| # | Regra | Por quê | Como reconhecer |
|---|---|---|---|
| R1 | <ex.: escrita em tabela de produção sem MERGE ou sem chave> | <duplica linha> | <`mode("append")` em tabela com chave de negócio> |
| R2 | <ex.: coluna de PII sem máscara em tabela nova> | <exposição> | <coluna listada em classes.json sem `mask`> |

## Menor (aviso)

| # | Regra | Como reconhecer |
|---|---|---|
| M1 | <ex.: nome fora do padrão do time> | <…> |

## Fora do escopo do review

- Estilo que o linter já pega.
- Melhoria que a spec não pede (vai em follow_ups, D5).
