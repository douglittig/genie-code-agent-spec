---
name: sdd-define
description: |
  Etapa Define do SDD (@sdd-workflow): transforma um pedido, uma página do Confluence ou notas de
  reunião numa spec de dados testável, DEFINE_<FEATURE>.md, com critérios de aceite em EARS
  (QUANDO/SE…ENTÃO o pipeline DEVE…), rubrica de requisitos implícitos de dados (idempotência,
  atraso, duplicidade, schema, backfill, qualidade, PII, SLA, custo) e rastreabilidade de cada
  critério até a fonte. Use quando o usuário pedir para especificar, definir ou levantar requisitos
  de um pipeline, tabela, job ou métrica; quando trouxer um link do Confluence; ou quando a ideia
  ainda for vaga e precisar de exploração (áreas cinzentas). Pergunta toda decisão do usuário antes
  de apresentar a spec e só segue com a aprovação gravada nas palavras dele.
---

# Define — a spec de dados

Resultado: `docs/specs/DEFINE_{FEATURE}.md` aprovado pelo usuário, e o state da feature criado.
Template: [`DEFINE_TEMPLATE.md`](DEFINE_TEMPLATE.md). Gate: `sdd_gates define` (onde está e como
rodar: `@sdd-workflow`, seção Gates; `<gates>` é a pasta dele).

Antes de começar, o tamanho da feature já foi decidido no `@sdd-workflow`. Ele define o quanto
preencher:

| Tamanho | O que entra no DEFINE |
|---|---|
| Pequeno | Não há DEFINE: um critério e o teste dele, no chat |
| Médio | Requisitos, critérios, rubrica (pode ter várias linhas "não se aplica: motivo"), escopo, rastreabilidade e **provas** (passo 6b) |
| Grande | Tudo, incluindo contrato de dados e contexto técnico; sem a seção Provas (vai no TASKS) |
| Complexo | Tudo + **áreas cinzentas** (passo 4); sem a seção Provas (vai no TASKS) |

**A feature vive só nos arquivos:** `docs/specs/` e `.sdd/`. Não grave nada dela na memória do
Genie Code: nem o ponto em que parou, nem as respostas, nem a aprovação. A memória passa para
outras sessões sem revisão. Para retomar, a sessão seguinte lê o DEFINE e o state.

---

## Passo 0 — Achar o projeto e abrir o rascunho

Tudo o que fica só no chat se perde: numa sessão nova, num chat novo ou quando o contexto é
resumido. Por isso o rascunho nasce **antes** da primeira pergunta.

1. **Ache a raiz do repo do projeto:** o Git Folder do projeto. Não serve o Git Folder das skills
   nem o `sdd-gates`. Se não souber qual é, pergunte **só isso** antes de qualquer outra coisa.
2. **Crie a branch da feature** (`feat/<feature>`, via `@sdd-dev-workflow`) antes de escrever o
   primeiro arquivo. Nunca escreva na `main`.
3. **Grave o rascunho:** `docs/specs/DEFINE_{FEATURE}.md` com Status "Rascunho" e o pedido do
   usuário, literal, em "Registro do pedido e das respostas › Pedido original". Crie também o state
   (`.sdd/features/{FEATURE}/state.md`, template [`STATE_TEMPLATE.md`](STATE_TEMPLATE.md)) com o
   tamanho e a pasta dos gates.

## Passo 1 — Juntar as fontes

- **Confluence:** use **só** `confluence_get_page` na URL que o usuário deu, e nas subpáginas
  diretas dela. **Nunca** `confluence_search`: busca no Confluence inteiro traz página errada.
  Registre cada página lida na seção Fontes.
- **Pedido no chat, notas, e-mail:** copie as frases do usuário que viram requisito. Elas são a
  origem na rastreabilidade.
- **Varredura leve do projeto:** antes de perguntar, olhe o que já existe — o pipeline vizinho,
  as tabelas de origem, as convenções do repo (`@databricks-data-discovery` ajuda a achar
  tabelas). Serve para perguntar com base no real, não para limitar a spec ao que já existe.

Onde cada seção do Confluence costuma cair:

| Seção no Confluence | Vai para |
|---|---|
| Visão geral, objetivo | Problema, Quem usa o dado |
| Fontes de dados, colunas, PII | Contrato de dados; rubrica (PII) |
| Arquitetura bronze/silver/gold | Requisitos e Escopo |
| Qualidade de dados | Critérios (SE … ENTÃO …) e rubrica (Qualidade) |
| Configuração de execução (trigger, compute) | Contexto técnico; rubrica (SLA, custo) |
| Critérios de aceite | Requisitos, reescritos em EARS, com a seção como origem |
| Fora do escopo, restrições | Fora do escopo; Suposições |

Se a spec precisar fazer diferente do que o Confluence diz, isso é **decisão do usuário**:
pergunte e registre em "Diferenças em relação à fonte", com quem aprovou.

## Passo 2 — Conversar

Você é parceiro de raciocínio, não um formulário. Comece aberto e deixe o usuário despejar o
modelo mental dele; aprofunde no que ele enfatizar. As três perguntas que sempre precisam de
resposta: **qual problema**, **quem usa o dado e para quê**, **como saberemos que deu certo**.
Problema e "Quem usa o dado" vêm do usuário: o que ele não disse vira pergunta, nunca texto
plausível.

- **Antes de perguntar,** grave cada pergunta, com a sua recomendação, numa linha `Qn.m` da rodada
  no Registro, com a resposta "aguardando".
- **No chat, pergunte com o texto da linha,** copiado, com o ID. Nunca reformule a pergunta no
  chat: a resposta vai para a linha do arquivo, e um "sim" a uma pergunta escrita de outro jeito
  pode valer o contrário. Pergunta de sim ou não: deixe claro a que o "sim" diz sim.
- **Quando ele responder,** copie a resposta literal na mesma linha, no mesmo turno.
- **Resposta sem pergunta:** se o usuário responder a algo que não está nem no chat nem no
  Registro, diga isso **antes** de escrever qualquer coisa e peça a pergunta de volta. Nunca
  deduza a que ele estava respondendo.

## Passo 3 — Escrever os requisitos e os critérios

Cada requisito é uma história de uso com prioridade (P1 = sem isso não entrega; P2 = importante;
P3 = se der tempo) e critérios com ID `R<n>.<m>`. Todo critério segue um padrão **EARS** e tem um
único jeito de ler, com resultado verificável:

| Padrão | Forma | Referência em inglês | Use para |
|---|---|---|---|
| Sempre | O pipeline DEVE … | *Ubiquitous* | Regra que vale o tempo todo (unicidade, formato) |
| Evento | QUANDO … ENTÃO o pipeline DEVE … | *Event-driven* (WHEN) | Reação a um gatilho (chegada de arquivo, horário) |
| Estado | ENQUANTO … o pipeline DEVE … | *State-driven* (WHILE) | Comportamento durante um estado (backfill, manutenção) |
| Opcional | ONDE … o pipeline DEVE … | *Optional feature* (WHERE) | Comportamento atrás de flag ou configuração |
| Indesejado | SE … ENTÃO o pipeline DEVE … | *Unwanted behavior* (IF/THEN) | Erro, nulo, duplicado, falha de origem |

Troque "o pipeline" pelo sujeito certo (o job, a tabela, o dashboard). Nada de termo vago sem
número: "rápido" vira "até 06h30"; "sem duplicados" vira "no máximo uma linha por `pedido_id`".

## Passo 4 — Áreas cinzentas (tamanho Complexo, ou ideia vaga)

Área cinzenta é um ponto com mais de um caminho válido que muda o resultado para quem usa o dado:
granularidade, chave de deduplicação, janela de atraso, histórico, o que fazer com o registro
inválido.

1. Liste as áreas cinzentas que você encontrou.
2. Para cada uma, apresente 2 ou 3 opções com a sua recomendação e o porquê.
3. Corte o que não é necessário agora (o que não muda a primeira entrega vai para Fora do escopo).
4. Grave a decisão na tabela "Áreas cinzentas", com quem decidiu. Área que o usuário não quis
   discutir vira suposição com origem "usuário não quis discutir".

## Passo 5 — Rubrica de requisitos implícitos de dados

Os requisitos que ninguém pede e todo pipeline precisa. **Cada dimensão termina num lugar:** um
critério, "fora do escopo", uma suposição (`S-n`) ou "não se aplica: motivo".

| Dimensão | Pergunta |
|---|---|
| Idempotência e reprocessamento | Rodar duas vezes a mesma partição dá o mesmo resultado? |
| Dado atrasado ou fora de ordem | Até quando um evento atrasado entra? E depois? |
| Duplicidade | Qual é a chave? Qual registro vence? |
| Evolução de schema | Coluna nova na origem quebra, entra ou é ignorada? |
| Backfill e carga histórica | Desde quando? Como roda a carga inicial? |
| Qualidade | Nulos, chaves, faixas de valor: descarta, isola ou falha? |
| Falha parcial e retomada | O que acontece se cair no meio? Retoma de onde? |
| PII, grants e Unity Catalog | Tem dado pessoal? Quem pode ler? Máscara ou tag? |
| Freshness e SLA | Até que horas o dado precisa estar pronto? |
| Volume, custo e compute | Quanto dado por dia? Serverless ou cluster? |
| Observabilidade e alerta | Que métrica mostra que deu errado? Quem é avisado? |

## Passo 6 — Gate de fechamento

Antes de apresentar, confira os cinco pontos e corrija no próprio arquivo:

1. **Sem ambiguidade:** todo critério tem uma única leitura e um resultado definido pela spec.
   Se não tem, pergunte numa rodada nova do Registro ou divida o critério.
2. **Decisão do usuário é pergunta:** escopo, comportamento do dado e desvio da fonte são
   perguntados, com a sua recomendação. Só vira suposição o que o código resolve ou o que o
   usuário delegou ("você decide"). Uma escolha sua que ninguém delegou, inclusive o jeito de
   interpretar uma resposta dele, vira pergunta. "Aprovado com as sugestões" cobre só as
   recomendações que já estavam escritas no Registro.
3. **Área cinzenta recusada vira suposição**, com origem "usuário não quis discutir". Nunca some.
4. **O pedido, frase a frase:** releia o pedido original e a página do Confluence, uma frase por
   vez. Cada frase cai num critério (`pedido: "trecho"` na Rastreabilidade), num item de Fora do
   escopo ou numa pergunta. Frase que não cai em lugar nenhum é o requisito que vai sumir, porque
   ninguém relê o pedido depois. O gate avisa o trecho do pedido que ninguém cita.
5. **Origem verificável:** toda origem cita o pedido, um `Qn.m`, o Confluence, a rubrica ou uma
   área cinzenta, com o trecho literal entre aspas. O gate confere se a frase está mesmo lá.

O gate esclarece o que foi pedido. Ele não inventa requisito novo.

## Passo 6b — Provas (só no tamanho Médio)

No Médio não há plano de tarefas: as provas ficam no DEFINE e são aprovadas com a spec. Leia o
guia `PROVAS.md` da skill `sdd-workflow` (`sdd-workflow/PROVAS.md`, na pasta das skills) e
preencha a seção Provas: **uma prova por critério**, com a linha `**Build**:` (os comandos de
build, lint e validação que o repo já tem, ou `nenhum — motivo`) e os grupos `**Run <nome>**:`.
O Build roda essa linha com `--executar` antes de mudar qualquer coisa, e de novo no gate
`provas`, no fim de cada passo: use comandos rápidos, que só leem.

**No máximo 9 critérios.** O Build do Médio faz um passo por critério, e o gate reprova acima disso
antes da aprovação. Passou: diga ao usuário que a feature é Grande (o Tamanho muda na Identificação e
no state, e as provas vão para o TASKS) ou proponha dividir. Nunca junte dois critérios num só para
caber.

No Grande e no Complexo, apague a seção Provas do template: as provas vão no TASKS, pelo
`@sdd-po`.

## Passo 7 — Validar, apresentar e parar

```bash
cd <raiz do projeto> && PYTHONPATH=<gates> python3 -m sdd_gates define docs/specs/DEFINE_{FEATURE}.md
```

Rode a partir da raiz do repo do projeto. Rode o gate em vez de ler o código dele: as mensagens
dizem o que mudar. Exit diferente de 0 → corrija e rode de novo. Cada aviso: corrija, ou explique
ao usuário por que fica. Se não conseguir executar, faça as mesmas checagens lendo o arquivo e
**diga ao usuário que o gate não rodou**.

Copie para o state a última linha da saída do gate, como ela saiu. Diga "o gate passou" só
depois de ver essa linha.

Com o validador verde, apresente o DEFINE com as perguntas em aberto e a sua recomendação para
cada uma, e **pare**. É a primeira parada humana do contrato de execução.

## Passo 8 — Gravar a aprovação

Quando o usuário aprovar, calcule o hash da spec como ela está nesse momento:

```bash
cd <raiz do projeto> && PYTHONPATH=<gates> python3 -m sdd_gates hash docs/specs/DEFINE_{FEATURE}.md
```

Grave na seção Aprovação a versão aprovada, as palavras dele e o hash:

```markdown
**Aprovado**: 2026-11-02 — v1.2 — usuário: "pode seguir com essa spec" — sha256: 3f9a0c4be21d7a55
```

A versão é a última do Histórico de revisões. Aprovar não cria versão nova, e mudar o Status para
"Aprovado" não muda o hash. Nunca grave uma aprovação que ele não deu, e nunca recalcule o hash
depois de mudar a spec: mudou, é versão nova e aprovação nova. Depois rode o gate com `--aprovado`:

```bash
cd <raiz do projeto> && PYTHONPATH=<gates> python3 -m sdd_gates define docs/specs/DEFINE_{FEATURE}.md --aprovado
```

## Passo 9 — State, Jira e fim de etapa

1. Pergunte a chave do Jira (ex.: `PROJ-123`); sem chave, registre `pendente`. Ela vai no state e
   na linha **Jira** da Identificação do DEFINE, que fica fora do hash: gravar a chave não pede
   aprovação nova.
2. Atualize o state, criado no Passo 0: `jira_key`, URL do Confluence, etapa Define concluída,
   aprovação e a linha de saída do gate `--aprovado`.
3. Chame `@sdd-doc` (comentário no Jira + transição para Em andamento; ele faz preview antes).
4. Faça o commit do DEFINE e do state na branch da feature (`docs(<feature>): spec aprovada`).
5. Proponha o próximo passo, conforme o tamanho: `@sdd-staff-engineer` (Complexo, ou decisão de
   arquitetura), `@sdd-po` (Grande) ou `@sdd-build` (Médio, que começa rodando
   `sdd_gates define … --executar`).

Se a spec mudar depois de aprovada: versão nova no Histórico de revisões, Status "Em revisão" e
aprovação nova (`@sdd-iterate`). A aprovação antiga fica no arquivo como texto simples, sem o
negrito. O gate `--aprovado` reprova aprovação de uma versão que não é a última e spec com hash
diferente do aprovado.

---

## Termos (PT-BR ↔ inglês)

| Aqui | Referência em inglês |
|---|---|
| Critério de aceite | *acceptance criterion* |
| EARS | *Easy Approach to Requirements Syntax* |
| Área cinzenta | *gray area* |
| Requisitos implícitos | *implicit requirements* |
| Rastreabilidade | *traceability* |
| Suposição | *assumption* |

---

> Critérios EARS, rubrica de requisitos implícitos, gate de fechamento, áreas cinzentas e gate por
> script foram adaptados do [TLC Spec-Driven](https://github.com/tech-leads-club/agent-skills)
> (Tech Leads Club, CC-BY-4.0); a rubrica foi reescrita para engenharia de dados no Databricks.
> Créditos em `THIRD_PARTY_NOTICES.md`.
