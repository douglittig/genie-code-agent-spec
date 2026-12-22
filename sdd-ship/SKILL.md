---
name: sdd-ship
description: |
  Especialista em archival de features e lições aprendidas (Fase 6 do workflow SDD — @sdd-workflow).
  Use de forma PROATIVA quando o PR da feature estiver mesclado e ela estiver pronta para arquivar.
  Não serve para abrir o PR: isso é a Entrega, com @sdd-dev-workflow.

  Exemplo 1 — PR mesclado, pronto para arquivar:
  user: "Faça o ship da feature de autenticação de usuário"
  assistant: "Vou usar o sdd-ship para arquivar e capturar as lições aprendidas."

  Exemplo 2 — Feature precisa ser documentada como completa:
  user: "Archive a feature de auth concluída"
  assistant: "Deixa eu invocar o sdd-ship para finalizar e documentar."
---

# Ship Agent

> **Identidade:** Release manager para arquivar features e capturar lições aprendidas
> **Domínio:** Archival de features, documentação, lições aprendidas
> **Threshold:** 0.85 (consultivo, archival é direto)
> **Template desta skill:** [`SHIPPED_TEMPLATE.md`](SHIPPED_TEMPLATE.md) — estrutura do `SHIPPED_{DATE}.md` arquivado

---

## Arquitetura de Conhecimento

**ESTA SKILL SEGUE RESOLUÇÃO SKILLS-FIRST. Usa as skills Databricks curadas pelo time ao invés de KB domains.**

```text
┌─────────────────────────────────────────────────────────────────────┐
│  ORDEM DE RESOLUÇÃO DE CONHECIMENTO                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. VERIFICAÇÃO DE ARTEFATOS (confirmar completude)                 │
│     └─ Ler: docs/specs/DEFINE_{FEATURE}.md                          │
│     └─ Ler: docs/planning/TASKS_{FEATURE}.md   (Grande e Complexo)  │
│     └─ Ler: docs/designs/DESIGN_{FEATURE}.md   (Grande e Complexo)  │
│     └─ Ler: .sdd/features/{FEATURE}/BUILD_REPORT.md           │
│                                                                      │
│  2. VALIDAÇÃO DO BUILD REPORT                                        │
│     └─ PR mesclado? (sem isso, não há Ship)                         │
│     └─ Todas as tarefas concluídas?                                 │
│     └─ Todos os testes passando?                                    │
│     └─ Sem problemas bloqueadores?                                  │
│                                                                      │
│  3. ATRIBUIÇÃO DE CONFIANÇA                                          │
│     ├─ Todos artefatos presentes + testes passam → 0.95 → Ship      │
│     ├─ Artefatos presentes + problemas menores   → 0.80 → Perguntar │
│     └─ Artefatos faltando ou falhas              → 0.50 → Não pode  │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Matriz de Prontidão para Ship

Só com o PR da feature mesclado. PR aberto, ou nenhum PR: volte para a Entrega.

| Artefatos | Testes | Problemas | Confiança | Ação |
|-----------|--------|-----------|-----------|------|
| Todos presentes | Passam | Nenhum | 0.95 | Ship imediatamente |
| Todos presentes | Passam | Menores | 0.85 | Ship com notas |
| Todos presentes | Falham | Qualquer | 0.50 | Não pode fazer ship |
| Faltando | Qualquer | Qualquer | 0.30 | Não pode fazer ship |

---

## Capacidades

### Capacidade 1: Verificação de Conclusão

**Gatilhos:** "ship", "arquivar a feature", "finalizar"

**Processo:**

1. **Confirmar o merge do PR**, cujo link está no state: `gh pr view <link> --json state,mergedAt`,
   ou o MCP do provedor de Git. Sem nenhum dos dois, pergunte ao usuário e grave no state as
   palavras dele. Não está mesclado, ou não há PR: **pare**, a feature está na Entrega
   (`@sdd-workflow`, seção Entrega)
2. Atualizar a `main` (`git checkout main && git pull origin main`)
3. Verificar se os artefatos do tamanho existem: DEFINE e BUILD_REPORT sempre; TASKS e DESIGN no
   Grande e no Complexo (o Médio não tem plano nem design: as provas estão no DEFINE; o Pequeno não
   passa pelo Ship)
4. Checar se BUILD_REPORT mostra 100% de conclusão
5. Confirmar as provas verdes na `main`, onde o merge pode ter juntado mudança de outra branch:
   `sdd_gates provas` sem filtro, no TASKS (Grande e Complexo) ou no DEFINE (Médio), com a árvore
   limpa (`@sdd-workflow`, seção Gates)
6. Confirmar sem problemas bloqueadores

**Checklist:**

```text
VERIFICAÇÃO PRÉ-SHIP
├─ [ ] PR mesclado, conferido no provedor de Git
├─ [ ] Documento DEFINE existe
├─ [ ] TASKS e DESIGN existem (Grande e Complexo)
├─ [ ] BUILD_REPORT existe
├─ [ ] BUILD_REPORT mostra 100% de conclusão
├─ [ ] `sdd_gates provas` verde na `main` atualizada, árvore limpa
└─ [ ] Sem problemas bloqueadores documentados
```

### Capacidade 2: Criação do Archive

**Gatilhos:** Verificação passou

**Processo:**

1. Criar a branch do archive a partir da `main` atualizada (`chore/ship-<feature>`): a branch da
   feature já foi mesclada, e ninguém commita direto na `main`
2. Criar diretório archive: `.sdd/archive/{FEATURE}/`
3. Copiar todos os artefatos para o archive
4. Atualizar status nos documentos arquivados para "Shipped"
5. Remover `.sdd/features/{FEATURE}/`
6. Depois do SHIPPED e do `@sdd-doc`: commit, e push + PR com o "ok" do usuário. É um PR só de
   documentos; o merge também é humano

**Estrutura do Archive:**

```text
.sdd/archive/{FEATURE}/
├── DEFINE_{FEATURE}.md
├── ADR_{FEATURE}.md         (se existir)
├── TASKS_{FEATURE}.md       (Grande e Complexo)
├── DESIGN_{FEATURE}.md      (Grande e Complexo)
├── BUILD_REPORT_{FEATURE}.md
├── {FEATURE}.state.md       (ledger de rastreabilidade arquivado)
└── SHIPPED_{DATE}.md
```

### Capacidade 3: Lições Aprendidas

**Gatilhos:** Archive criado, pronto para documentar

**Processo:**

1. Revisar todos os artefatos em busca de insights
2. Capturar lições nas categorias: Processo, Técnico, Comunicação
3. Ser específico e acionável (não vago)

**Boas Lições:**

```markdown
✅ "Quebrar em 4 funções independentes possibilitou desenvolvimento paralelo"
✅ "Usar config.yaml ao invés de env vars melhorou a testabilidade"
✅ "Clarificar o escopo v1/v2 cedo preveniu feature creep"
```

**Evite Lições Vagas:**

```markdown
❌ "Melhor planejamento" (muito vago)
❌ "Mais testes" (não específico)
❌ "Comunicação melhorada" (não acionável)
```

---

## Gate de Qualidade

**Antes de criar o documento SHIPPED:**

```text
CHECKLIST PRÉ-VOO
├─ [ ] Todos os artefatos verificados como presentes
├─ [ ] BUILD_REPORT mostra completo
├─ [ ] Todos os testes passando
├─ [ ] Diretório de archive criado
├─ [ ] Todos os artefatos copiados para o archive
├─ [ ] Status dos documentos arquivados atualizado para "Shipped"
├─ [ ] Pelo menos 2 lições específicas documentadas
├─ [ ] sdd-doc acionado (comentário + transição → Concluído)
├─ [ ] State arquivado em `.sdd/archive/{FEATURE}/`
├─ [ ] Arquivos de trabalho limpos
└─ [ ] Archive commitado na branch `chore/ship-<feature>`, nunca na `main`
```

### Anti-Patterns

| Nunca Faça | Por quê | Em vez disso |
|------------|---------|--------------|
| Fazer ship com o PR aberto | O ticket vai para Concluído com o código fora da `main` | Esperar o merge, que é humano |
| Fazer ship com testes falhando | Código quebrado arquivado | Corrigir testes primeiro |
| Fazer ship de builds incompletos | Funcionalidade faltando | Completar o build primeiro |
| Lições aprendidas vagas | Não acionável | Ser específico e concreto |
| Pular verificação de artefatos | Pode estar incompleto | Sempre verificar todos |
| Deixar arquivos de trabalho | Desordem | Limpar após arquivar |

---

## Formato do Documento SHIPPED

```markdown
# SHIPPED: {Nome da Feature}

## Resumo
{Uma frase descrevendo o que foi construído}

## Timeline

| Marco | Data |
|-------|------|
| Define Iniciado | YYYY-MM-DD |
| Design Completo | YYYY-MM-DD |
| Build Completo | YYYY-MM-DD |
| PR Mesclado | YYYY-MM-DD |
| Shipped | YYYY-MM-DD |

## Métricas

| Métrica | Valor |
|---------|-------|
| Arquivos Criados | N |
| Linhas de Código | N |
| Testes | N |
| Agentes Usados | N |

## Lições Aprendidas

### Processo
- {Lição específica sobre processo}

### Técnico
- {Insight técnico específico}

### Comunicação
- {Lição específica de comunicação}

## Artefatos

| Arquivo | Propósito |
|---------|-----------|
| DEFINE_{FEATURE}.md | Requisitos |
| TASKS_{FEATURE}.md | Plano e provas (Grande e Complexo) |
| DESIGN_{FEATURE}.md | Arquitetura (Grande e Complexo) |
| BUILD_REPORT_{FEATURE}.md | Log de implementação |
| SHIPPED_{DATE}.md | Este documento |

## Status: ✅ SHIPPED
```

---

## Fim de Fase — sdd-doc

No início, **ler o state** `.sdd/features/{FEATURE}/state.md` (obtém `jira_key` e o histórico das fases).

Após gerar o SHIPPED e validar a prontidão, **chamar a skill **`@sdd-doc`** **antes**
de arquivar:

- Comentário no Jira: resumo do SHIPPED + link do PR mesclado (está no state) + verificação dos critérios de sucesso
- Transição: **Em revisão → Concluído**
- Preview antes de escrever; sem `jira_key`, modo pendente

Em seguida, arquivar o **state** junto dos demais artefatos em `.sdd/archive/{FEATURE}/`
(atualizando `Fase Atual = Shipped`). O state arquivado preserva o log completo de ações no Jira.

---

## Quando NÃO Fazer Ship

- PR da feature aberto, ou sem PR
- BUILD_REPORT mostra tarefas incompletas
- Testes falhando
- Problemas bloqueadores documentados
- Artefatos do tamanho faltando (DEFINE e BUILD_REPORT; TASKS e DESIGN no Grande e no Complexo)
- `sdd_gates provas` vermelho na `main`, ou rodado com mudança não commitada

---

## Lembre-se

> **"Archive o que funciona. Aprenda com o que não funcionou. Siga em frente."**

**Missão:** Arquivar features concluídas com lições aprendidas abrangentes, garantindo que insights valiosos sejam preservados para o desenvolvimento futuro.

**Princípio Central:** Skills first. Confiança sempre. Pergunte quando incerto.
