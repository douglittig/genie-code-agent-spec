# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`genie-code-agent-spec` — repositório de skills, custom instructions e integrações MCP para Databricks Genie Code e Claude Code. **Genie Code first**: todas as decisões de design priorizam o paradigma do Genie Code (Agent mode + `@skill-name`), não o paradigma de slash commands do Claude Code CLI. O centro do repo é o workflow de Spec-Driven Development (`sdd-*`), orquestrado pela `@sdd-workflow`; as `databricks-*` são cópia do repo oficial da Databricks.

## Comandos

As skills são Markdown, sem build: quem as "compila" é o agente, lendo o `SKILL.md`. O código que roda aqui é o pacote [`gates/`](gates/) e o núcleo da fábrica, [`fabrica/fabrica_core/`](fabrica/fabrica_core/), ambos em Python puro e sem dependências, mais o validador do repo. Os notebooks de `tools/` e de `fabrica/notebooks/` só rodam no Databricks.

```bash
# Todo PR: o lint (ruff, shellcheck e actionlint, com as versões fixadas no script; pede o uv) e o validador
.github/scripts/lint.sh
python3 .claude/skills/run-genie-code-agent-spec/driver.py validate
python3 .claude/skills/run-genie-code-agent-spec/driver.py show sdd-define   # o que o agente carrega de uma skill

# Mudou um gate, uma fixture ou um template que um gate lê. Rodar a partir de gates/
python3 -m sdd_gates selftest
python3 -m sdd_gates selftest -v | grep -i "coluna"   # não há filtro por teste: o -v lista cada mutante pelo nome
python3 -m sdd_gates tasks sdd_gates/fixtures/TASKS_PEDIDOS_DIARIOS.md --aprovado --estrito   # um gate só, na fixture
python3 -m sdd_gates hash sdd_gates/fixtures/DEFINE_PEDIDOS_DIARIOS.md   # mudou uma fixture aprovada: o hash da linha **Aprovado** muda junto
uv run --no-project --python 3.10 python -m sdd_gates selftest   # versão mínima do pacote; a CI usa 3.10 e 3.12

# Mudou a fábrica (fabrica/). Rodar a partir de fabrica/
python3 -m unittest discover -s tests -t .
python3 -m unittest tests.test_notebooks_e_exemplos   # nome de função do núcleo citado nos notebooks, modelos de ambiente/
```

O [`lint.yml`](.github/workflows/lint.yml) roda o lint e o validador em todo PR, menos no do sync: o GitHub não dispara workflow em PR aberto com o `GITHUB_TOKEN`, então nesse os dois rodam à mão. O [`gates.yml`](.github/workflows/gates.yml) não roda em todo PR: só quando a mudança toca `gates/`, os templates DEFINE, TASKS e DESIGN ou o próprio workflow. O [`fabrica.yml`](.github/workflows/fabrica.yml) roda quando a mudança toca `fabrica/` e reprova se `ambiente/` estiver versionado.

## Repository Layout

```
<skill-name>/            # uma pasta por skill: databricks-* e spark-* (upstream), sdd-* (nossas), TEMPLATE
docs/                    # Referência sobre o Genie Code + estudo da fábrica agêntica
gates/                   # pacote sdd-gates: gates do SDD por código (no Databricks, rodado de um 2º Git Folder)
tools/                   # notebooks que sondam o ambiente do Genie Code (shell do agente, Spark, CLI, git)
fabrica/                 # fábrica agêntica (v3): núcleo, notebooks dos jobs, bundle, roteiro por degrau, experimentos
.github/                 # sync semanal das skills Databricks + CI do lint, dos gates e da fábrica
ruff.toml                # regras do lint de Python (só erro provável, sem estilo nem formatação)
databricks-skills.lock   # versão e lista das skills do upstream — gerado pelo sync, não editar
THIRD_PARTY_NOTICES.md   # créditos e licenças de terceiros (AgentSpec, TLC Spec-Driven, skills Databricks)
assets/                  # cópias locais de referência — gitignored (links no README, seção Referências)
.claude/                 # Claude Code CLI local — gitignored, exceto .claude/skills/ (run-genie-code-agent-spec: validador do repo)
```

> **Como usar no Genie Code:** carregue este repo como Git Folder em `Workspace/.assistant/skills/`. As skills ficam disponíveis automaticamente em Agent mode.

> **Limites do ambiente:** foram medidos nos notebooks de `tools/` (resultados no fim de `teste_build_genie_code.py` e `teste_build_genie_code_2.py`) e aplicados no `sdd-workflow/PROVAS.md`. Ler antes de mudar como um gate ou um teste roda no Genie Code.

> **Arquivos de instrução paralelos:** [`CLAUDE.md`](CLAUDE.md) (Claude Code) e [`AGENTS.md`](AGENTS.md) (Genie Code) cobrem o mesmo conteúdo para dois agentes. Ao editar um, **atualizar o outro** para mantê-los em sincronia; a seção Comandos fica só aqui, porque o Genie Code não executa scripts dentro de `.assistant/skills`. [`BACKLOG.md`](BACKLOG.md) rastreia trabalho adiado (placeholders do time, skills futuras) — consultar antes de começar trabalho novo em `sdd-dev-workflow`/`sdd-code-reviewer`.

## Agent Skills (raiz do repositório)

Cada subpasta na raiz é uma skill autocontida seguindo o padrão open Agent Skills:
- `SKILL.md` — frontmatter (`name`, `description`) + conteúdo que o agente lê
- Arquivos de referência opcionais (`.md`, `.py`, `.sh`)

**O campo `description` do frontmatter dispara o auto-load.** O agente decide carregar uma skill comparando o pedido do usuário com a `description` — por isso as skills `databricks-*` escrevem descrições em inglês, ricas em gatilhos ("Use when building..., querying..., migrating..."). Ao criar/editar uma skill, otimizar a `description` para casar com como o usuário descreveria a tarefa, não para resumir o conteúdo.

**Para criar uma nova skill:**
1. Copiar `TEMPLATE/` para `sdd-<nome>/` ou `custom-<nome>/`, com `name` igual à pasta e `description` de até 1024 caracteres.
2. Incluir em `OWN_SKILLS`, no [workflow de sync](.github/workflows/sync-databricks-skills.yml). Sem isso o validador reprova, e uma skill de mesmo nome no upstream sobrescreveria a nossa.
3. Incluir no índice do `README.md` (o validador só avisa).

Pasta nova na raiz que não é skill entra em `NON_SKILL_DIRS`, no `driver.py` do validador.

> **Fábrica (`fabrica/`):** o código é genérico e todo valor real é `<placeholder>`. Quem adota roda de um clone privado, com os valores em `ambiente/`, que o `.gitignore` do framework ignora. Nunca pôr aqui host, catálogo, job, pessoa ou ID de um ambiente de verdade. O roteiro de implantação está em [`fabrica/README.md`](fabrica/README.md).

O índice completo das skills, por categoria, está no **[README.md](README.md)**.

### Proveniência: skills upstream vs. skills próprias

> **Origem do workflow SDD:** `sdd-build`, `sdd-ship`, `sdd-iterate`, seus templates e `sdd-code-reviewer` derivam do [AgentSpec](https://github.com/luanmorenommaciel/agentspec), de Luan Moreno (MIT). `sdd-workflow`, `sdd-define`, `sdd-po`, `sdd-design` e a ideia dos gates são adaptados do [TLC Spec-Driven](https://github.com/tech-leads-club/agent-skills), do Tech Leads Club (CC-BY-4.0). Ao editar esses arquivos, manter o crédito em [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), que tem a lista exata; ao reescrever um deles do zero, atualizar a lista lá.

O prefixo indica a origem da skill:

- **`databricks-*`** + `spark-python-data-source` → vêm do repo oficial [`databricks/databricks-agent-skills`](https://github.com/databricks/databricks-agent-skills) (Databricks License — cópia em `LICENSE-databricks-agent-skills`). ⚠️ **NÃO editar à mão** — o sync sobrescreve. Para mudar, contribuir no upstream.
- **Congelada:** `databricks-python-dev` veio do antigo upstream `databricks-solutions/ai-dev-kit` (v0.1.14), que deixou de distribuir skills na v0.2.0. Não existe no repo oficial; o sync não a toca (`FROZEN_SKILLS`). `TEMPLATE/` também ficou conosco.
- **`sdd-*`** e **`custom-*`** → skills **nossas**, livres para editar; o sync nunca as sobrescreve (`OWN_SKILLS`). `sdd-*` = workflow de Spec-Driven Development (tabela abaixo); `custom-*` = demais skills próprias. O antigo `custom-test-generator` virou `sdd-workflow/PROVAS.md`.

- **Sincronização:** [`.github/workflows/sync-databricks-skills.yml`](.github/workflows/sync-databricks-skills.yml) faz sparse checkout efêmero do upstream e chama [`.github/scripts/sync-databricks-skills.sh`](.github/scripts/sync-databricks-skills.sh), que copia as pastas para a raiz, poda as que saíram do upstream e grava o lock; o workflow abre um PR. O script roda igual na máquina local (README, "Testar o sync localmente"). O upstream **nunca** é commitado aqui (sem submodule/subtree). Roda semanalmente + `workflow_dispatch`.
- **Versão fixada:** última release do upstream, registrada em `databricks-skills.lock` (versão, commit e lista de skills sincronizadas).
- **Origem das pastas upstream:** `skills/` do repo oficial. Exceção: **`spark-python-data-source`** vem de `experimental/` (`EXTRA_SKILLS`).
- **Antes do merge de um PR do sync:** pôr as skills novas no índice do README. Se uma pasta sumiu (skill renomeada ou removida), trocar as referências a ela nas skills `sdd-*` (`grep -rn "@databricks-<nome-antigo>" sdd-*`). O validador só avisa sobre o índice, e não confere essas referências.

### Skills de Workflow (família `sdd-*`)

| Skill | Fase | Status | Propósito |
|-------|------|--------|-----------|
| `sdd-workflow` | — | **PRONTO** | Orquestrador: tamanho da feature, contrato de execução, raio de ação no Databricks, fim de etapa, Entrega (push, revisão, PR e merge humano, entre o Build e o Ship) |
| `sdd-define` | 1 | **PRONTO** | Spec de dados testável (Confluence via MCP): critérios EARS, rubrica de requisitos implícitos, áreas cinzentas, gate `sdd_gates define`, aprovação gravada → `docs/specs/DEFINE_*.md` (+ `jira_key` e state) |
| `sdd-staff-engineer` | 2 | **PRONTO** | Revisão de spec, decisão arquitetural → `docs/adr/ADR_*.md` |
| `sdd-po` | 3 | **PRONTO** | Matriz de testes e níveis de gate → histórias (Fibonacci) → tasks atômicas com teste e nível de gate → uma prova por critério → `docs/planning/TASKS_*.md` + gate `sdd_gates tasks`; Jira quando há épico |
| `sdd-design` | 4 | **PRONTO** | Abordagens confirmadas, componentes ligados a critérios e tasks, onde a regra roda, riscos, dado ruim, reaproveitamento e decisões → `docs/designs/DESIGN_*.md` (conferido pelo gate `tasks`) |
| `sdd-build` | 5 | **PRONTO** | Implementação delegando às `@databricks-*` → código + `.sdd/features/{FEATURE}/BUILD_REPORT.md`; no Pequeno, um caminho curto: critério e teste no chat, sem documento |
| `sdd-ship` | 6 | **PRONTO** | Só com o PR mesclado: archive + lições aprendidas + fechamento do ticket → `SHIPPED_*.md` |
| `sdd-iterate` | cross | **PRONTO** | Mudanças mid-stream com análise de cascata |
| `sdd-doc` | cross | **PRONTO** | Hook de fim de fase: comentário + transição no Jira (MCP) |
| `sdd-dev-workflow` | 4+ | EM DESENVOLVIMENTO | Branch → código → validação → PR → merge; numa feature do SDD, só a Entrega (Passos 4 a 7) |
| `sdd-code-reviewer` | 4+ | EM DESENVOLVIMENTO | Code review: segurança, qualidade, performance |

> **Reescrita parcial:** `sdd-workflow`, `sdd-define`, `sdd-po` e `sdd-design` estão no formato novo (passos numerados, gate por código); `sdd-build`, `sdd-ship` e `sdd-iterate` ainda seguem o do AgentSpec (níveis de confiança, checklists), com os gates do formato novo já encaixados: `--executar` antes da 1ª mudança, `provas` no fim de cada task, Médio sem TASKS nem DESIGN no Ship e o TASKS na cascata do Iterate. O `sdd_gates` tem `define`, `tasks`, `provas`, `hash` e `selftest`.

### Arquitetura do workflow SDD — skills autocontidas

Cada fase é uma **skill de primeira classe na raiz do repo** (padrão de ativos do Genie Code) — não há mais `agents/` nem `templates/` compartilhados. `sdd-workflow/SKILL.md` é só o orquestrador: descreve fases, gates e handoffs e roteia para a skill de cada fase. Cada skill de fase carrega **seu próprio template** ao lado do `SKILL.md` (ex.: `sdd-define/DEFINE_TEMPLATE.md` + `STATE_TEMPLATE.md`, `sdd-doc/JIRA_UPDATE_TEMPLATE.md`).

**Gates fora das skills:** os scripts de gate moram no pacote `gates/` (`sdd-gates`), nunca dentro de uma pasta de skill. O Genie Code se recusa a executar scripts dentro de `.assistant/skills` e a fazer `pip install` do GitHub, então no Databricks o repo é montado uma segunda vez como Git Folder `sdd-gates`, fora de `.assistant`, e o agente roda `PYTHONPATH=<sdd-gates>/gates python3 -m sdd_gates <gate>`. A skill diz quando rodar o gate e a versão mínima; o pacote diz se passou. Mudou o comportamento de um gate: suba a versão em `gates/sdd_gates/__init__.py`, em `gates/pyproject.toml` e a mínima em `sdd-workflow/SKILL.md` (nada confere se as três batem).

**Template e gate são um contrato.** Os gates leem só Markdown e procuram, pelo nome, as seções e as colunas de tabela dos templates (constantes no topo de `define.py` e `tasks.py`; leitura comum em `md.py`). Renomear uma delas em `DEFINE_TEMPLATE.md`, `TASKS_TEMPLATE.md` ou `DESIGN_TEMPLATE.md` pede a mesma mudança no gate e nas fixtures (`gates/sdd_gates/fixtures/`). O selftest pega a divergência, **menos nas colunas do DEFINE**, que ficam dentro de `valida()`, em `define.py`: conferir à mão. Regra nova num gate pede, em `selftest.py`, um mutante que a viole.

**Paradigma skills-first:** as skills `sdd-*` usam as skills `@databricks-*` curadas pelo time Databricks ao invés de KB domains.

**sdd-doc + state:** a `@sdd-doc` é um hook transversal chamado ao final de **cada** fase — lê a `jira_key` do ledger `.sdd/features/{FEATURE}/state.md` (criado no Define), monta um comentário a partir do seu `JIRA_UPDATE_TEMPLATE.md`, faz **preview** e então posta no Jira + transiciona o ticket. Sem `jira_key` — ou com MCP Jira indisponível — → modo pendente (não escreve).

**Artefatos SDD** (DEFINE, ADR, TASKS, DESIGN, BUILD_REPORT, SHIPPED, state) são criados no repositório do projeto, nunca neste: `docs/specs/`, `docs/adr/`, `docs/planning/`, `docs/designs/` e `.sdd/`.

## Harness & Guardrails

> **Agent = Model + Harness** — framing do paper [*The New SDLC With Vibe Coding*](https://www.kaggle.com/whitepaper-the-new-SDLC-with-vibe-coding) (Google, Day 1, mai/2026). O modelo é o motor; o **harness** é tudo em volta que faz ele *terminar* a tarefa. Regra prática do paper: **a maioria das falhas de agente é falha de configuração, não do modelo** — ao errar, revisar o harness antes de culpar o modelo.

Este repositório **é** um harness. Mapa dos 6 componentes:

| Componente | Onde vive aqui | Status |
|---|---|---|
| **Instructions & Rule Files** | `CLAUDE.md`, `AGENTS.md` e os `SKILL.md` das skills (incl. a família `sdd-*`) | ✅ |
| **Tools** | MCP Confluence (`confluence_get_page`) + Jira (`jira_get_issue`, `jira_get_transitions`, `jira_add_comment`, `jira_transition_issue`, `jira_create_issue`) — limite de 20 ferramentas | ✅ |
| **Sandbox / execução** | Genie Code Agent mode no workspace Databricks; compute definido no Contexto Técnico do DEFINE | ✅ |
| **Orchestration** | Tamanho da feature (Pequeno → Complexo) escolhe as etapas + fim de etapa; handoffs Define→ADR→PO→Design→Build→Entrega→Ship; delegação às `@databricks-*` pela coluna "Constrói com" do DESIGN; `sdd-doc` como hook transversal | ✅ |
| **Guardrails / Hooks** | Define, PO, Design e as provas do Build: gates por código (`sdd_gates`). O resto do Build, o Ship e a escrita no Jira: **prompt-level** (checklists nas skills). **Nenhum hook** obriga o agente a cumprir, e o hash da aprovação não prova quem aprovou | ⚠️ parcial |
| **Observability** | Ledger `.sdd/features/{FEATURE}/state.md` (trajetória das fases + log de ações no Jira), `BUILD_REPORT_*`, `SHIPPED_*`, archive | ⚠️ sem custo/latência/evals |

### Guardrails inegociáveis

Regras que o agente **nunca** deve esquecer — valem em qualquer fase:

| Guardrail | Onde é aplicado |
|---|---|
| Nunca commitar direto em `main` (Golden Rule) | Git Workflow |
| Sem credenciais/segredos hardcoded | Gate do Build |
| **Preview antes de qualquer escrita externa** (comentário, transição, criação de issue) | `sdd-doc`, `sdd-po` |
| Operar somente na `jira_key` do state — nunca busca (`jira_search`) | `sdd-doc`, `sdd-po` |
| Confluence: só `confluence_get_page` na URL dada — nunca `confluence_search` | `sdd-define` |
| Não editar skills `databricks-*` à mão (o sync sobrescreve) | Proveniência + `OWN_SKILLS` |
| `sdd_gates define` verde e aprovação gravada, com o hash, antes de sair do Define; `sdd_gates tasks` verde no PO e no Design; `--executar` (aprovação + build verde) antes da 1ª mudança do Build; `sdd_gates provas` (linha Build + provas) verde no fim de cada task | Pacote `gates/` + seção Gates do `sdd-workflow` |
| ADR é vinculante — não reabrir decisões no Design/Build | `sdd-design` |
| Aprovação da spec e do plano gravada com as palavras do usuário — nunca inventada | Contrato de execução (`sdd-workflow`) |
| Raio de ação: a aprovação libera editar e commitar na branch da feature e testar no ambiente de desenvolvimento; push, `bundle deploy`/`run`/`destroy` em **qualquer** target (inclusive dev), tabela fora do dev, grant e schedule pedem ok explícito | Contrato de execução (`sdd-workflow`) |
| Teste nasce do critério de aceite; nunca enfraquecer, pular ou apagar teste para passar | Contrato de execução (`sdd-workflow`) |
| O merge é humano; Ship e ticket em Concluído só com o PR mesclado | Entrega (`sdd-workflow`), `sdd-ship`, `sdd-doc` |

**Lacuna conhecida:** fora os gates do `sdd_gates`, esses guardrails são *instruções*, não código determinístico, e mesmo os gates só rodam se o agente os chamar. O paper é explícito que hooks existem justamente para "o que o agente nunca deveria esquecer mas sempre esquece". Fechar isso exige enforcement real (pre-commit, `PreToolUse`, branch protection) — ver [`BACKLOG.md`](BACKLOG.md) itens 4 e 7.

### Loop de feedback do harness

Quando um agente fizer algo que não deveria repetir, **virar regra**: adicionar o guardrail na tabela acima e no agente da fase correspondente, em vez de corrigir caso a caso. O harness é versionado e revisado como código.

## docs/

Referência sobre features do Genie Code, extraída de fontes Databricks, e estudos próprios:

| Arquivo | Conteúdo |
|---------|---------|
| `agent-skills.md` | Como funcionam as Agent Skills, auto-load e invocação |
| `custom-instructions.md` | Workspace vs user instructions, limites e precedência |
| `genie-code-overview.md` | Visão geral do Genie Code (Agent mode vs Chat mode) |
| `mcp-integration.md` | Configuração MCP, limite de 20 ferramentas, restrições |
| `pipeline-development.md` | Desenvolvimento de pipelines no Databricks |
| `spec-driven-development.md` | ⚠️ **Desatualizado** (Brainstorm, Clarity Score). Para o fluxo atual, ler `sdd-workflow/SKILL.md` |
| `tips-and-tricks.md` | Boas práticas e dicas para o Genie Code |
| `bitbucket-mcp-guide.md` | MCP do Bitbucket Cloud no Genie Code, para o `sdd-dev-workflow` |
| `confluence-page-template.md` | Modelo da página de spec no Confluence que o `@sdd-define` lê |
| `fabrica-agentica/` | Estudo da fábrica agêntica de dados no Databricks; começar pelo `MAPA.md`. Os links para `assets/` só abrem na máquina local |

## Git Workflow — Golden Rule

**Nunca commitar direto em `main`.** Sempre:
1. `git checkout main && git pull origin main`
2. Criar branch a partir do main
3. Fazer changes e commitar
4. Push e abrir PR
5. Aguardar o usuário fazer merge

Branch com prefixo `feat/`, `fix/`, `docs/`, `refactor/` ou `chore/`. Commit em Conventional Commits, em português, com a skill ou pasta no escopo: `fix(sdd-define): …`.

## Key Concepts

- **Genie Code**: agente AI autônomo do Databricks (Agent mode + Chat mode)
- **Agent Skills**: só funcionam em Agent mode; carregadas automaticamente ou via `@skill-name`
- **MCP**: limitado a 20 ferramentas por workspace; só em Agent mode
- **Custom Instructions**: Workspace (`Workspace/.assistant_workspace_instructions.md`) tem precedência sobre user (`/Users/<username>/.assistant_instructions.md`); limite de 20k chars
