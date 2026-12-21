# BACKLOG

Itens identificados durante o desenvolvimento deste repositório que foram deixados para depois.
Usar como base para próximas sessões de trabalho.

---

## Em Aberto

### 1. PR Template do Time
**Contexto:** O arquivo `sdd-dev-workflow/pr-template.md` é um placeholder genérico.
**O que falta:** Definir campos obrigatórios conforme as regras do time (ex: campo de ticket, aprovadores, checklist de segurança específico).
**Origem:** Sessão de criação da skill `sdd-dev-workflow`.

---

### 2. PR Review Rules do Time
**Contexto:** O Passo 7 do `sdd-dev-workflow` tem um placeholder "a ser lapidado com regras do time".
**O que falta:** Definir quem revisa, SLA de review, gates obrigatórios (aprovações mínimas, checks de CI), e se há ferramentas específicas (ex: SonarQube, Checkov).
**Origem:** Sessão de criação da skill `sdd-dev-workflow`.

---

### 3. Equivalente ao `/commit` do Claude Code para o Genie Code
**Contexto:** O Claude Code tem uma skill `/commit` que orienta criação de commits com conventional commits e co-authorship. O Genie Code não tem equivalente nativo.
**O que falta:** Criar um comando ou instrução dentro da skill `sdd-dev-workflow` (ou skill dedicada) que guie o Genie Code no processo de staging + commit com mensagem estruturada.
**Origem:** Sessão de criação da skill `sdd-dev-workflow`.

---

### 4. Branch Protection Rules no Repositório Centralizado
**Contexto:** A regra de "nunca commitar na main" está documentada em AGENTS.md/CLAUDE.md e na skill `sdd-dev-workflow`, mas é apenas instrução — sem enforcement técnico.
**O que falta:** Configurar branch protection rules no Git provider (ex: Databricks Repos, GitHub, GitLab) para impedir push direto na `main` a nível de plataforma.
**Origem:** Incidente de commit direto na main durante sessão de criação do AGENTS.md.

---

### 5. Estrutura de AGENTS.md para Asset Bundles Multi-Time
**Contexto:** O plano é ter um repositório centralizado (com `AGENTS.md` raiz) e repositórios por time/projeto (cada um com seu `AGENTS.md`).
**O que falta:** Definir como a hierarquia vai funcionar: quais instruções ficam no repo centralizado vs. no repo do time, como evitar conflito/redundância, e como o Genie Code resolve quando encontra múltiplos `AGENTS.md` ao caminhar na árvore de diretórios do Databricks Workspace.
**Origem:** Discussão sobre estratégia de instruções personalizadas para ambiente sem Claude Code.

---

### 6. Atlassian MCP — Suporte a Bitbucket Data Center / Server
**Contexto:** O Atlassian Rovo MCP Server suporta apenas Bitbucket **Cloud**. Bitbucket Data Center e Server não têm suporte hoje.
**O que falta:** Para quem usa Bitbucket Data Center, acompanhar roadmap da Atlassian ou avaliar alternativa via MCP customizado (Databricks App expondo API do Bitbucket DC).
**Referência:** `docs/bitbucket-mcp-guide.md`
**Origem:** Pesquisa de viabilidade MCP para sdd-dev-workflow — 2026-04-28.

---

### 7. Guardrails Determinísticos, Evals e Model Routing (fechar o harness)
**Contexto:** A seção "Harness & Guardrails" do `CLAUDE.md`/`AGENTS.md` mapeia os 6 componentes do harness (paper *The New SDLC with Vibe Coding*, Google, Day 1). Três lacunas ficaram explícitas:

1. **Guardrails são prompt-level, não determinísticos.** Os gates (sem credencial hardcoded, preview antes de escrever no Jira, nunca commitar na `main`) são checklists nos agentes — o agente pode esquecer. O paper posiciona hooks como "o lugar das coisas que o agente nunca deveria esquecer mas sempre esquece".
2. **Faltam evals.** O Build valida só o determinístico (lint/testes). Falta avaliação por rubrica/LM-judge do **output** e da **trajetória** (o agente seguiu os passos certos?). Máxima do paper: *"set the bar at the eval, not the demo"*.
3. **Sem model routing.** O paper recomenda modelo frontier para Requisitos/Arquitetura/Implementação e modelos menores e baratos para tarefas determinísticas (geração de testes, code review, monitoramento) — alavanca direta de OpEx.

**O que falta:**
- Hooks determinísticos: pre-commit (segredos + bloqueio de push na `main`) e, no Claude Code, `PreToolUse` em `settings.json`. Complementa o item 4 (branch protection no provider).
- Eval-gate por rubrica no Build — possivelmente evolução do guia `sdd-workflow/PROVAS.md` (o antigo `custom-test-generator`) ou uma skill `custom-evals`. O ledger `.sdd/features/` já registra a trajetória e pode servir de insumo.
- Anotar tier de modelo sugerido por fase/agente.

**Referência:** [*The New SDLC With Vibe Coding*](https://www.kaggle.com/whitepaper-the-new-SDLC-with-vibe-coding) (pp. 26–30 harness, 14–15 evals, 42 model routing).
**Origem:** Leitura do paper Day 1 durante a evolução do `sdd-workflow`.

---

### 8. Gate `provas` e Build no formato novo
**Contexto:** O `sdd_gates` confere que cada critério tem uma prova escrita, mas não roda a prova. `sdd-build`, `sdd-ship` e `sdd-iterate` ainda seguem o formato antigo e não encaixam no fluxo.
**O que falta:**
- Gate `provas`: roda os `Run` e as provas soltas no commit atual e procura a linha esperada.
- `sdd-build`: rodar `--executar` antes da primeira mudança (hoje cita `--aprovado`, e no Médio não cita gate) e `provas` no fim de cada task.
- `sdd-ship`: aceitar o Médio, que não tem DESIGN, e arquivar o TASKS.
- `sdd-iterate`: incluir o TASKS na cascata DEFINE → TASKS → DESIGN → código.
**Origem:** Revisão da v2 — 2026-12-21. Pré-requisito da fábrica (handoff, degrau 3).

---

### 9. Aprovação que o agente não consegue forjar
**Contexto:** A aprovação é uma linha de texto que o próprio agente grava. Testado no `sdd_gates` 0.4.0: o gate passa com um critério alterado depois da aprovação, sem versão nova, e com uma frase de aprovação inventada.
**O que falta:** O gate receber a aprovação de fora (PR aprovado e mesclado) com o hash do artefato, e reprovar conteúdo diferente do aprovado. No uso interativo, ao menos gravar e conferir o hash.
**Origem:** Revisão da v2 — 2026-12-21. Handoff, D14.

---

### 10. Fábrica: degraus 2, 3, 4 e S
**Contexto:** `fabrica/` já tem o degrau 0 (roteiro, SQL, kit de experimentos, linha de base) e o degrau 1 (Job A, Job B, triagem). Os degraus seguintes dependem do resultado dos experimentos E1 a E14 e da linha de base, que decide a ordem (D12).
**O que falta:** Com os experimentos registrados: `gate_artefato`, redator, executor, `gate_provas`, juiz e o Job B que abre PR (degrau 3), e depois detecção (2), entrega e medição (4) e revisor em sombra (S), na ordem que a linha de base indicar. Pré-requisitos no `sdd-gates`: itens 8 e 9.
**Origem:** Decisão de 2026-12-21.

---

## Concluídos

| Item | Sessão |
|------|--------|
| Skill `sdd-dev-workflow` criada | 2026-04-28 |
| `AGENTS.md` criado como espelho do `CLAUDE.md` | 2026-04-28 |
| `assets/documentation/` removida do `.gitignore` | 2026-04-28 |
| Guia `docs/bitbucket-mcp-guide.md` criado (Atlassian Rovo MCP + Genie Code) | 2026-04-28 |
| Créditos ao AgentSpec (`THIRD_PARTY_NOTICES.md`) e PDFs de referência trocados por links | 2026-11-02 |
| Sync migrado para `databricks/databricks-agent-skills` (ai-dev-kit parou de distribuir skills na v0.2.0; sync falhava desde 31/08), poda de skills removidas, licença Databricks repassada | 2026-11-02 |
| Pasta `fabrica/` com o degrau 0 (preparação, experimentos, linha de base) e o degrau 1 (triagem só leitura) | 2026-12-21 |
