# Decisões do ambiente

O que é deste ambiente e não do framework: linha de base, metas, ordem dos degraus, donos, riscos
aceitos. Uma linha por decisão, com data, quem decidiu e a evidência.

## Donos

| Papel | Pessoa |
|---|---|
| Patrocinador | |
| Product owner das intents | |
| Tech lead (`REVIEW.md`) | |
| Dono do controle (`classes.json`, `aprovadores.json`) | |
| Segurança | |
| Plataforma | |
| Release manager | |

## Linha de base (degrau 0)

| Etapa | Mediana (dias) | p85 (dias) | Janela | Fonte |
|---|---|---|---|---|
| Plan | | | | `fabrica.linha_base` |
| Build e teste | | | | |
| Review | | | | |
| Ponta a ponta (issue criada → PR mesclado) | | | | |

- Fração de PR sem chave de issue (fica fora da conta):
- Fração de PR que é revert (`fracao_reverts`; só conta o feito pelo botão do provedor de Git):
- Etapa que mais espera e dono dela:
- Meta de velocidade (alvo da mediana, escrito depois da linha de base):
- Meta de qualidade (merge sem arrependimento em 30 dias):
- Ordem dos degraus (D12):

## Decisões

| Data | Decisão | Quem | Evidência |
|---|---|---|---|
| | | | |

## Credenciais e rotação

| Credencial | Dono | Vence em | Onde fica |
|---|---|---|---|
| Segredo OAuth do `fabrica-ci` | | | Segredos do CI do clone |
| Token Git só leitura do `<repo_fabrica>` | | | Credencial de Git do `<sp_agente>` |
| Token Git só leitura do `<repo_time>` | | | `<scope_entrega>` |

## Riscos aceitos

| Data | Risco | Quem aceitou | Mitigação |
|---|---|---|---|
| | Agente lê todas as issues com a label da fábrica, na view `issues_fabrica` | | Só as que alguém marcou; issue com dado sensível não recebe a label |
| | Só com `jira.fonte` = "api": agente alcança o token Jira só leitura do `<scope_leitura>` | | Token de um projeto só, com rotação |
