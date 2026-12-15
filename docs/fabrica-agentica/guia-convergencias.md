---
name: "Fábrica de software agêntica — onde as fontes convergem"
description: "Guia consolidado de 13 convergências entre Factory (com Dex Horthy), Warp, GitHub, OpenAI e Anthropic sobre fábrica de software agêntica, com divergências, viés e o mapa para Databricks"
tipo: guia
updated_at: 2026-12-14
---

# Fábrica de software agêntica: onde as fontes convergem

**↑** [fabrica-agentica/](MAPA.md) · fontes em [kb/fontes-fabrica-agentica/](../../assets/documentation/fabrica-agentica/) · ideia #29

**Fontes, lidas por inteiro em 14/12/2026:**
- **Factory:** *Factory 2.0*, post do Eno Reyes no X, *Inside the software factory*, *Software factory architecture*.
- **Warp:** fábrica como código, lançamento do Warp Factories, guia para líderes, adoção.
- **GitHub:** Agentic Workflows e a palestra *The factory mindset* (Universe 2026).
- **OpenAI:** *Harness engineering* e as docs do Codex em CI.
- **Anthropic:** *AI-native SDLC playbook*, *Harness design for long-running apps* e as docs do Claude Code GitHub Actions.
- **Dex Horthy (Factory, ex-HumanLayer):** palestra na AI Engineer (12/11). A Factory comprou a HumanLayer em 04/11, e ele fala de dentro da Factory.
- **De apoio:** resumo da [live da TLC](../../assets/documentation/fabrica-agentica/tlc-live-02-fabrica-agentica-resumo.md) e três fontes Databricks (blog do Genie ZeroOps, doc da tarefa Genie Code em jobs, doc do Genie Code CLI).

O white paper da Factory pede cadastro e não foi lido. As citações vão no original e foram conferidas com grep no arquivo da fonte.

## 0. A definição em comum

**Uma fábrica é um processo padronizado, não uma saída padronizada.** Nesse modelo, o engenheiro deixa a linha de produção e passa a projetar a fábrica.

| Quem | O que diz |
|---|---|
| Eno Reyes (Factory) | "a system where every piece of work goes through the same stages to standardize the process not the work output". Os humanos "remove themselves from the actual process line and begin to define the rules… They're the regulators." |
| GitHub (Peli de Halleux) | "Our role was to create to engineer the processes that would give us safety and trust". "if every pull request… requires a forensic human intervention… it really means you don't trust your process." |
| Warp (Zach Lloyd) | "the job of an engineer going forward is not working on the line – it’s designing the factory" |
| OpenAI (Lopopolo) | "**Humans steer. Agents execute.**" O trabalho passa a ser "design environments, specify intent, and build feedback loops" |
| Dex Horthy (Factory) | Fábrica de software "is just good engineering". A fábrica já existia antes do agente; só o estágio de construir foi trocado |

## As 13 convergências

### 1. O loop fecha em si mesmo

O ciclo é: sinal → triagem → spec → implementação → review → verificação → ship → monitoramento → novo sinal.

- **Factory 2.0:** "Monitoring that deployed software generates more signals. The entire system is a continuous feedback loop."
- **Warp:** o guia para líderes descreve triage → spec → implement → review → verify → ship → monitor, e o agente de monitoramento abre issues.
- **Anthropic:** cada etapa commita um artefato que dispara a seguinte (`intent.md` → `spec.md` → `plan.md` → PR → incidente → novo `intent.md`).
- **Dex:** chama de *forward pressure* (pedidos e incidentes entram sozinhos) e *backpressure* (checks que melhoram a saída antes do humano).

### 2. Triagem e spec antes de codar, na medida do risco

- **Warp:** a triagem escolhe entre 3 caminhos: implementar direto, abrir uma sessão de spec com o humano, ou só responder.
  - Sem isso, "This is how you end up with a slop cannon".
- **Dex:** o esforço de planejamento segue a "dor esperada" (chance de retrabalho × custo de mudar). Schema de banco pede plano; cor de botão, não.
- **Factory:** o primeiro resultado útil de um bug é um teste que falha. Se o comportamento esperado não está claro, "the maintainer must settle the contract before the agent expands the change".
- **Anthropic:** o plan mode é o ponto de partida padrão. No harness longo, um *planner* expande o pedido em spec, mas fica no nível do produto para que um erro técnico não vaze para a implementação.
- **Provation (GitHub Universe):** o ticket passa por triagem, requisitos, design, plano e testes "before we developed a single line of code".

### 3. Contrato entre etapas: entrada e saída com forma definida

- **Warp:** o blueprint em YAML dá a cada estágio `inputs` e `outputs` nomeados, "so each run is asked to return the same shape of result".
- **Anthropic:** o gerador e o avaliador negociam um *sprint contract* (o que é "pronto" e como se testa) antes de escrever código.
- **OpenAI:** o `codex exec --output-schema` força a resposta final num JSON Schema.
- **GitHub:** os `safe-outputs` limitam o que o agente pode devolver ("at most one new pull request can be created").

Isso confirma o **"prosa pede, contrato garante"** da [live da TLC](../../assets/documentation/fabrica-agentica/tlc-live-02-fabrica-agentica-resumo.md).

### 4. O agente prova o próprio trabalho, no comportamento e não no patch

- **Warp:** o agente usa *computer use* e grava a prova no PR: "would you want to pull down a PR that the author hadn’t tested on their own machine?"
- **OpenAI:** app sobe por worktree, com DevTools Protocol, logs (LogQL) e métricas (PromQL) visíveis para o agente.
- **Factory:** "Treat an unexercised path as unverified". Exige prova do caminho de sucesso e do caminho de falha.
- **Anthropic:** feedback loop na sessão. Em bug fix, primeiro um teste que falha, commitado antes do fix.
- **Dex (resumo da palestra no site da AI Engineer, não fala dele):** "Verification must match the artifact". Teste unitário passando não prova que a migration é segura.

### 5. Quem julga não é quem fez

- **Anthropic:** "agents reliably skew positive when grading their own work". Separar gerador e avaliador funciona melhor, e é mais fácil calibrar um avaliador cético.
- **Eno:** "a risk judge that can't see who wrote it".
- **GitHub e Marks & Spencer:** revisores com lentes diferentes e um "sous chef" que aplica os comentários, em loop até os revisores concordarem. O humano decide no fim.
- **Proteger o próprio check:** "an agent fixing code must not be able to weaken the check on that code" (Anthropic). Um hook bloqueia edição de teste durante o fix.

### 6. Regra determinística vence instrução

- **OpenAI:** linters customizados com "error messages to inject remediation instructions into agent context". Quando a documentação não basta, "we promote the rule into code".
- **Dex:** regras anti-slop (o plugin ESLint da Factory e o Anti Slop). Erro recorrente vira lint ou eval.
- **Anthropic:** hooks como gates. "When Claude makes a mistake twice, the correction goes into `CLAUDE.md`."
- **Coleta de lixo contínua:**
  - golden principles + tarefas de fundo, "This functions like garbage collection" (OpenAI);
  - *daily improvers* (GitHub);
  - agente de remoção de código morto (Warp);
  - *doc-gardening* (OpenAI).

### 7. O repositório é a fonte única

- **OpenAI:**
  - "anything it can’t access in-context while running effectively doesn’t exist".
  - O `AGENTS.md` tem ~100 linhas e serve de sumário ("give Codex a map, not a 1,000-page instruction manual"); `docs/` é o sistema de registro.
  - Planos versionados.
- **Dex:** *unify your forge*. Decisões e designs ficam junto do código, não no Slack ou no Notion.
- **Anthropic:** a cadeia de artefatos commitados é a trilha de auditoria (quem pediu, o que o agente fez, quem aprovou).
- **Factory:** guardar o pedido, a revisão (commit) de partida, a definição do ambiente, a configuração, os comandos, os resultados de teste, o patch e a decisão de review, o suficiente para reconstruir a mudança.

### 8. A fábrica é código: versionada, testada e mudável pelo agente

- **Warp:** a fábrica é definida em arquivos, com rollback, canário e teste "like Terraform". Os agentes observadores abrem PR na própria fábrica.
- **GitHub:** o workflow é markdown compilado para YAML do Actions, com logs e permissões visíveis.
- **Anthropic:** evals no CI "on any change to `CLAUDE.md`, skills or hooks". Uma skill que derruba a taxa de acerto é revisada antes do merge.

### 9. Permissão mínima e identidade separada

- **Factory:** "the release identity should remain separate from the identity preparing the patch". O agente não recebe credencial de produção.
- **OpenAI (autofix de CI):**
  - o job do Codex só lê e gera um patch como artefato;
  - "The `open_pr` job receives repository write permissions, but it does not receive `OPENAI_API_KEY`".
- **GitHub:** o agente roda só leitura, atrás de firewall, com *threat detection* antes de aplicar e sempre deixando artefato visível, nunca "silent mutation".
- **Anthropic:** "the agent has no route to push to main". O gate de produção é um hook com o nome de quem autoriza.
- **Docs de CI (OpenAI, Anthropic, GitHub):** limitar quem dispara o agente (`allow-users`, "Who can trigger runs"). OpenAI e GitHub também tratam o texto de issue ou PR como entrada hostil (sanitizar, *integrity filtering*). Factory, Warp e Dex não tocam no assunto.

### 10. Autonomia se conquista medindo

- **Eno:** subir a *regret-free merge rate* até o automerge. É a analogia do carro autônomo: libera quando quebra menos que o humano, "and you can actually measure that". "Most of our changes still get a human stamp."
- **Warp:**
  - hoje, 20–30% das issues rodam de ponta a ponta sozinhas;
  - *merge risk* em 5 categorias: alinhamento, impacto, verificação, custo de rollback, detecção de erro.
- **Anthropic:** "Tier the autonomy by environment". Em dev, livre; em produção, o agente prepara e o humano libera.
- **Factory:** espectro de autonomia. "Autonomy is a maturation process".

### 11. Medir a fábrica para melhorá-la

- **Warp:** "factory efficiency = (shipped product) / (token cost)". Usa scorers, benchmarks e observers.
- **Provation:** OpenTelemetry por workflow e por agente. Corte de "AI pipeline cost by 90%" e a lição "instrument before you scale".
- **Marks & Spencer:** ROI fácil de calcular porque o resultado é uma ação. Na prova de conceito, num repositório, em um dia: 123 issues achadas, 77 resolvidas no mesmo dia, cobertura de teste acima de 90%.
- **Anthropic:** cada incidente vira eval. As faixas de controle de produção usam detecção "entirely deterministic, with no model involved".
- **Factory:** "Choose measures that expose correction work", não a contagem de sessões. Incidente é rastreado até o PR.

### 12. Multimodelo, multi-harness e dados seus

- **Factory:** independência de modelo e "sovereign intelligence".
- **Warp:** qualquer harness (Claude Code, Codex, Warp) e roteamento por tarefa. Alerta contra lock-in e revenda de tokens.
- **GitHub:** "engine-neutral": troca Copilot por Claude Code ou Codex sem reescrever o workflow.

### 13. O humano continua dono

- **Dex (anti-slop manifesto):**
  - "Slop is when we put less effort into producing something" do que o leitor gasta para entender;
  - o humano é dono da intenção, do gosto e das consequências.
- **Warp:** a adoção é do time, não do indivíduo. O agente sai do laptop e vai para infraestrutura compartilhada.
- **Factory:** "no stage moves to an agent by default".

## Onde divergem

| Tema | Um lado | Outro lado |
|---|---|---|
| Gate de merge | OpenAI: "minimal blocking merge gates"; o agente faz squash e merge do próprio PR. Eles mesmos dizem que isso seria irresponsável com pouco throughput | Anthropic e Factory: branch protection e aprovação de code owner; os findings da IA não aprovam sozinhos |
| Verificar dentro do workflow | Warp (computer use) e OpenAI (CDP + logs e métricas) sobem o app | Marks & Spencer: "not to build code and not to run tests in my workflows". Confia no CI existente e usa um *CI doctor* quando falha |
| Avaliador separado | Review separado sempre: Eno, GitHub e o próprio playbook da Anthropic ("the agent that wrote the code has no way to approve it") | Artigo de harness longo da Anthropic: "the evaluator is not a fixed yes-or-no decision". O avaliador *pesado* (que roda o app, várias rodadas) só compensa quando a tarefa passa do que o modelo faz sozinho; o harness completo custou mais de 20× |
| Construir ou comprar | Warp: comprar a infraestrutura, salvo empresas do porte de Stripe e Uber | Dex: "You can't buy everything"; a verificação é sua. Provation: "lift your harness" com o que já existe |

**Viés:**
- Todas as fontes vendem algo. Factory e Warp vendem a plataforma; GitHub, OpenAI e Anthropic vendem o agente.
- O Dex fala de dentro da Factory. Onde ele e a Factory aparecem juntos (convergências 0, 1, 2, 4, 6, 7 e 13), conte uma voz, não duas. O "You can't buy everything" também vem de quem agora está num fornecedor.
- Os números de caso (Marks & Spencer, Provation −90%, Warp 20–30%) são autodeclarados.

## Para dados e Databricks

| Convergência | Equivalente no esboço | Status |
|---|---|---|
| 1. Loop | Jira/alerta → Lakeflow Jobs → … → job de medição pós-deploy | Montar |
| 2. Triagem e spec | Tarefa Genie Code de triagem (S/M/L/C); L/C volta ao Define do SDD | Montar |
| 3. Contrato | JSON da tarefa Genie Code + `sdd-gates` | `sdd-gates` existe |
| 4. Prova no comportamento | DABs em `dev` + expectations + shallow clone com dado real | DABs e expectations GA; shallow clone em UC é Public Preview |
| 5. Juiz separado | Verifier em sessão limpa, sem saber quem fez | Montar |
| 6. Regra determinística | Linters, expectations e checks em `sdd-gates`; erro 2× vira skill | Parcial |
| 7. Fonte única | Repo + Confluence upstream/downstream + Unity Catalog (lineage) | Parcial |
| 8. Fábrica como código | DABs para os jobs Python; o job com tarefas Genie Code fica na UI (a tarefa não entra em DABs, API nem SDK) | ⚠️ |
| 9. Identidade separada | Dois jobs: o do agente roda como SP-agente (só dev); o de entrega roda como SP-entrega e abre o PR | Montar |
| 10. Autonomia medida | Score de risco de merge adaptado a dados | Montar |
| 11. Medição | `system.billing.usage` + traces do Genie Code | `system.billing.usage` GA; traces do Genie Code em Beta e não confirmados no workspace |
| 12. Multimodelo | Unity Gateway (`ug claude`, `ug codex`) | Unity Gateway GA (ago/2026); `ug` documentado no Azure, sem selo de preview em 14/12 |
| 13. Humano dono | Aprovação de PR e de deploy por humano | — |

O detalhe está no [esboço Databricks](esboco-databricks.md).
