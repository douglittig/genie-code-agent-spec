# Template — Comentário de Fim de Fase no Jira

> Usado pelo `sdd-doc` para montar o comentário postado no ticket Jira ao final de cada fase.
> Mantém o ticket contando a história do desenvolvimento em tempo real.
> O comentário é mostrado ao usuário (**preview**) antes de ser escrito via `jira_add_comment`.

---

## Estrutura do comentário

```
🟦 SDD · Fase {NOME_DA_FASE} concluída

{Resumo de 1–2 frases do que foi feito nesta fase.}

📄 Artefato: {caminho/no/repo/ARTEFATO_{FEATURE}.md}
📐 Origem: {URL da página Confluence | n/a}
✅ Gate: {última linha do gate, como saiu — ex: "sdd_gates define DEFINE_X.md: OK — 0 aviso(s)", "lint + 8/8 testes ✅"}

🔜 Próxima fase: {nome da próxima fase + agente responsável}

— sdd-doc · {YYYY-MM-DD HH:MM UTC}
```

---

## Variações por fase

| Fase | Resumo (exemplo) | Gate (exemplo) | Próxima fase |
|------|------------------|----------------|--------------|
| **Define** | Spec de dados aprovada: {N} critérios EARS, rubrica fechada. | gate define ✅ + aprovação | ADR — `@sdd-staff-engineer` |
| **ADR** | Decisões arquiteturais registradas e aprovadas. | {N} decisões / {M} domínios cobertos | Planejamento — `@sdd-po` |
| **Planejamento (PO)** | Épico quebrado em {N} histórias ({P} pontos) e {M} tasks; plano aprovado. | `sdd_gates tasks TASKS_X.md: OK — 0 aviso(s)` | Design — `@sdd-design` |
| **Design** | {N} componentes ligados às tasks do plano; decisões registradas. | `sdd_gates tasks TASKS_X.md: OK — 0 aviso(s)` (com o DESIGN) | Build — `@sdd-build` |
| **Build** | Código implementado e verificado. | `sdd_gates provas TASKS_X.md: OK — 0 aviso(s)` | Entrega — `@sdd-dev-workflow` |
| **Entrega** | PR aberto para revisão: {link}. | revisão automática sem CRÍTICO nem ERRO | Ship — `@sdd-ship`, depois do merge |
| **Ship** | PR mesclado ({link}), feature arquivada, lições capturadas. | Critérios de sucesso atendidos | — (Concluído) |
| **Iterate** | Mudança de escopo registrada na fase {fase}. | impacto cascata avaliado | (retoma a fase impactada) |

---

## Transição associada (por intenção, não por ID)

> O `sdd-doc` chama `jira_get_transitions` e escolhe a transição cujo destino casa com a **intenção** abaixo.
> Nunca hardcodar IDs de transição — os nomes variam por projeto Jira.

| Fase concluída | Intenção da transição |
|----------------|------------------------|
| Define | To Do → **Em andamento** (In Progress) |
| ADR | mantém Em andamento |
| Planejamento (PO) | mantém Em andamento |
| Design | mantém Em andamento |
| Build | Em andamento → **Em revisão** (In Review) |
| Entrega (PR aberto) | mantém Em revisão |
| Ship | Em revisão → **Concluído** (Done), só com o PR mesclado |
| Iterate | nenhuma transição |

---

## Regras

- **Preview obrigatório:** mostrar o comentário renderizado ao usuário antes de escrever.
- **Sem `jira_key` (ou MCP Jira indisponível/falhando):** não escrever no Jira — registrar como `pendente` no state e avisar.
- **Idempotência:** se o log do state já marca a fase como `postado`, não repetir o comentário.
- **Rastreabilidade:** sempre incluir o caminho do artefato e, quando houver, a URL do Confluence.
