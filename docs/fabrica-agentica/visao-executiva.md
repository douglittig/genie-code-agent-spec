---
name: "Fábrica agêntica de dados — visão executiva"
description: "Uma página para liderança técnica: o que é a fábrica agêntica, onde as fontes concordam, como fica no Databricks, linha de base e PoC em degraus, riscos e métricas"
tipo: resumo-executivo
updated_at: 2026-12-22
---

# Fábrica agêntica de dados: visão executiva

**↑** [fabrica-agentica/](MAPA.md) · detalhe: [handoff](handoff-genie-code.md), que vale em caso de dúvida, [guia de convergências](guia-convergencias.md) e [esboço Databricks](esboco-databricks.md)

## A tese

**Fábrica agêntica é um processo padronizado por onde toda mudança passa.** Agentes executam as etapas; o time define as regras, os checks e quanta autonomia cada fluxo tem. O ganho vem do processo e da medição, não do agente sozinho. Sem processo, o resultado é volume de PR que ninguém revisa.

## O que o mercado já concorda

Factory, Warp, GitHub, OpenAI e Anthropic publicaram desenhos que convergem em 13 pontos. Todas vendem produto, então convergência aqui não é evidência independente. Os 5 pontos que mais pesam numa decisão:

| Princípio | Na prática |
|---|---|
| Contrato entre etapas | Cada etapa devolve uma saída com formato definido, validada antes da próxima |
| Prova e juiz separados | O agente prova no comportamento; quem aprova é outro agente, sem saber o autor, e depois o humano |
| Regra vira código | Erro recorrente vira lint, hook ou gate; a própria fábrica é versionada e testada |
| Identidade separada | Quem gera o patch não entrega: o agente não tem credencial de escrita nem de produção |
| Autonomia medida | Automerge só onde a medição mostra que a IA quebra menos que o humano; até lá, humano aprova |

**Onde divergem:** a OpenAI deixa o agente fazer merge do próprio PR, com poucos gates; Anthropic e Factory mantêm aprovação humana. E o avaliador pesado (que roda o app, várias rodadas) só compensa em tarefa difícil: no harness longo da Anthropic, custou mais de 20× o agente sozinho.

Números de caso, todos autodeclarados: na Warp, 20–30% das issues já rodam de ponta a ponta; a Provation cortou 90% do custo do pipeline de IA instrumentando e otimizando cada workflow.

## O que muda em dados

A falha também vem do dado (schema que mudou na origem, carga atrasada) e pode ficar silenciosa por semanas. Por isso a prova é **no resultado da tabela**, com dado real em sandbox: contagem, chaves, duplicidade, idempotência na 2ª execução, backfill. O lineage mede o impacto de cada mudança.

## Como fica no Databricks

- **Orquestração:** Lakeflow Jobs, disparado por issue do Jira, lida de tabela, ou por um job que lê as tabelas `system.*`.
- **Execução:** tarefa Genie Code no job para triagem, implementação e juiz, guiada pelas skills do framework SDD (spec-driven development, [genie-code-agent-spec](https://github.com/douglittig/genie-code-agent-spec)). Dois tipos de gate: os notebooks `fabrica/notebooks/gate_*.py`, de Git fixado num commit, validam o JSON de cada tarefa, refazem as provas e conferem caminhos e hash; o `sdd-gates`, pacote do framework, valida os artefatos do SDD (spec e tasks).
- **Segurança:** jobs separados, com um service principal por papel, porque no Lakeflow Jobs a identidade (*Run as*) vale para o job inteiro. O do agente só enxerga o catálogo de dev e grava um patch. O de entrega só lê o patch e abre o PR. Humano aprova PR e deploy.
- **Medição:** `system.billing.usage` dá o custo, desde que a tarefa de job apareça com uma origem identificável (só a do CLI está documentada; o experimento E4 confirma). Uma tabela própria registra veredito e retrabalho.

| Peça | Estado em 14/12/2026 |
|---|---|
| Lakeflow Jobs, DABs, expectations, `system.billing.usage`, Unity Gateway | GA |
| Shallow clone em Unity Catalog | Public Preview |
| Genie ZeroOps (detecção de incidente; config por usuário, não aceita service principal), traces do Genie Code | Beta |
| Tarefa Genie Code em job | Doc sem selo de status em 14/12 |
| Tarefa Genie Code em DABs ou API | Não existe: só pela UI |
| Push e PR pela tarefa Genie Code | Fora do desenho: quem abre o PR é o job de entrega |

## PoC em degraus

Antes do primeiro agente, medir. De 1 a 3 meses de um time-piloto, por etapa (plano, spec, build, CI, review, release, manutenção). Acelerar uma etapa só leva a fila para a seguinte: com o agente escrevendo código, o trabalho costuma parar no review. A etapa que mais espera decide a ordem dos degraus.

| Degrau | O que faz | O que prova | Escreve? |
|---|---|---|---|
| 0. Preparação | Identidades, rede e experimentos que confirmam o que a tarefa Genie Code faz em job. Linha de base: tempo por etapa, dono da etapa que mais espera, meta de velocidade e de qualidade, classes de risco (exploração, rotina, crítica) | Se o desenho fica de pé no workspace, onde o trabalho espera e o ponto de comparação | Não altera código nem dado |
| 1. Triagem | Agente lê a issue e devolve diagnóstico em JSON validado, gravado em tabela; o time compara com a decisão dele | Contrato e custo por execução | Não altera código nem dado |
| S. Revisor em sombra (se o gargalo for review) | Agente revisa os PRs do time e grava o veredito, sem comentar nem bloquear | Se ele pega o que o time pega | Não |
| 2. Detecção | Job determinístico vigia falha, duração e custo; fora da faixa, chama a triagem e abre issue | Loop de entrada sem humano | Não altera código nem dado |
| 3. Spec e implementação | Um tamanho por vez: Médio, Pequeno, Grande, Complexo. Do Médio para cima, o agente escreve a spec; no Grande, também o plano e o design, com ADR (registro da decisão de arquitetura) se houver; no Complexo, sempre com ADR. Humano aprova cada um num PR. Depois, agente em dev → juiz → patch → outro job abre o PR → humano aprova | Aprovação que o agente não forja, separação de identidades e qualidade do juiz | Só em dev |
| 4. Entrega | Deploy por CI, medição pós-deploy, rollback ensaiado, score de risco ordenando a fila | Fábrica fim a fim, medida | Produção, com humano |

Cada degrau só começa quando o anterior tem custo e retrabalho medidos. Todo agente que decide ou julga passa por três fases: à mão, sombra (roda sem agir e é comparado com o time) e automatizado; na PoC nenhum sai da sombra. Depois de 30 dias em produção, a decisão sai de duas métricas:

| | Revert não subiu | Revert subiu |
|---|---|---|
| **Bateu a meta de velocidade** | Levar a mais um time | Escrever testes para os bugs que passaram |
| **Não bateu** | Rever o gargalo | Voltar para a sombra |

## Riscos principais

| Risco | Mitigação |
|---|---|
| A tarefa Genie Code aprova as próprias ações sempre (auto-approve não desliga) | O limite vem do grant do service principal e dos dois jobs, não do agente |
| A fábrica não fica 100% como código (tarefa Genie Code só pela UI) | Jobs de apoio em DABs; testar export e deploy antes de escalar |
| Custo pay-as-you-go cresce com rodadas de juiz | Medir desde a 1ª execução; avaliador pesado só em mudança média ou maior, e só se a medição mostrar que vale |
| Prompt injection pelo texto da issue | Só labels de quem tem permissão disparam; texto sanitizado antes do prompt |

## Como medir o sucesso

- **Velocidade:** dias de issue criada a PR mesclado (mediana e p85), contra a linha de base. É de ponta a ponta porque acelerar uma etapa só leva a fila para a seguinte; o tempo da etapa que mais espera fica como meta de etapa, para saber onde agir.
- **Custo por mudança entregue**, não por sessão.
- **Retrabalho:** rodadas do juiz e correções depois do PR.
- **Taxa de merge sem arrependimento:** PR aprovado sem incidente nem rollback em 30 dias (o conceito é do Eno Reyes, da Factory; a janela de 30 dias é nossa). É ela que libera, ou não, mais autonomia.

## Construir ou comprar

O desenho usa a tarefa Genie Code nativa porque dado, lineage e permissões já estão no Unity Catalog. Se os experimentos ou o degrau 1 mostrarem que a tarefa não serve (identidade, resposta que não chega ao gate, custo), a alternativa no mesmo workspace é Claude Code ou Codex pelo Unity Gateway (GA). Plataformas prontas (Warp, Factory) entram na comparação se o custo de montar passar do de comprar.

## Próximo passo

Degrau 0, preparação, e depois o degrau 1, triagem só leitura. A ordem em etapas, com o que faz seguir ou parar, está no [roteiro](roteiro.md).
- **Precisa de:** um time-piloto com 1 a 3 meses de histórico no Jira e nos PRs, um patrocinador e um dono para a etapa que mais espera; workspace com catálogo de dev, um service principal por papel, um projeto Jira com label de disparo, as issues dele em tabela e um lote de issues reais pequenas.
- **Primeiro experimento (E1):** confirmar com que identidade e em que compute a tarefa Genie Code roda no job, e que skills e MCPs ela vê. MCP com credencial pessoal ou com ferramenta de escrita para tudo até ser removido.
- **Em seguida:** se a resposta chega inteira ao gate (E2), se o job de entrega lê a saída do gate (E11) e como o custo aparece em `system.billing.usage` (E4).
- **Sai do degrau 0 quando:** os experimentos do degrau estão registrados, sem condição de parada aberta, a etapa que mais espera tem dono, as metas de velocidade e de qualidade estão escritas e a ordem dos degraus está decidida.
- **Sai do degrau 1 quando:** o JSON passa no gate de contrato (`fabrica/notebooks/gate_contrato.py`) em pelo menos 19 de 20 issues, o custo por triagem é conhecido e a triagem do agente, comparada com a humana, ficou dentro da régua que o dono fechou antes do primeiro run.
