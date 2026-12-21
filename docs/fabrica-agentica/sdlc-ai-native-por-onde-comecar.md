---
name: "SDLC AI-native: por onde começar"
description: "Síntese do artigo da Anthropic de 17/12/2026 que completa o AI-native SDLC playbook: pré-requisitos, metas de velocidade e qualidade, classes de risco, achar o gargalo, piloto em modo sombra, métricas, e onde cada ponto encaixa na fábrica agêntica"
tipo: guia
updated_at: 2026-12-21
---

# SDLC AI-native: por onde começar

**↑ Índice:** [fabrica-agentica/](MAPA.md) <!-- auto-nav -->

**Fonte:** *The path to an AI-native SDLC: where and how to start*, de Louis Claxton, Reshmi Krishna e Bernard Park (Anthropic), publicado em 17/12/2026. Texto bruto em [kb/fontes-fabrica-agentica/anthropic-path-to-ai-native-sdlc.md](../../assets/documentation/fabrica-agentica/anthropic-path-to-ai-native-sdlc.md).

**Par:** é a continuação do [*AI-native SDLC playbook*](../../assets/documentation/fabrica-agentica/anthropic-ai-native-sdlc-playbook.md), já usado no [guia de convergências](guia-convergencias.md). O playbook descreve o estado final, com as 6 etapas e os artefatos `intent.md` → `spec.md` → `plan.md` → diff → PR → incidente. Este artigo responde à pergunta seguinte: por onde começar.

**Ver também:** o [relato do Kiro](kiro-fabrica-estavel-1000-prs.md), de um time que já chegou ao gargalo de review e qualidade.

## A tese

Acelerar uma etapa só não basta. Com o agente escrevendo código, o trabalho anda mais rápido no build e para no review e na evidência de release. O caminho é **achar a etapa onde o trabalho mais espera, resolver com um time só e seguir para a próxima**. São três passos depois de seis pré-requisitos.

## Pré-requisitos

Valem para pelo menos um time antes do passo 1.

| # | Pré-requisito do artigo | Na fábrica agêntica |
|---|---|---|
| 1 | O time usa o agente de código em trabalho real toda semana, com setup sem atrito (Stripe: 1.370 engenheiros, configuração zero) | O agente é o Genie Code (UI e CLI). O uso semanal do time ainda não foi medido |
| 2 | O agente lê e confere o código e o tracker; repo com mapa corrigido e um `CLAUDE.md` curto; sessões rastreadas para virar eval | `AGENTS.md` do repo da fábrica ([handoff, apêndice A](handoff-genie-code.md)); Jira como entrada. Conferir antes quais recursos existem no provedor e no plano |
| 3 | Telemetria das sessões (uso, custo, falha de ferramenta) num sistema que já é monitorado | `system.billing.usage` + tabela `fabrica.execucoes`; como a tarefa de job aparece no billing ainda é o experimento E4 |
| 4 | Limitar o alcance do agente antes de dar autonomia (sandbox, lista de destinos permitidos) | Dois jobs com service principals separados, catálogo de dev, saída de rede fechada salvo o Jira (E9) |
| 5 | Teste e build em um comando, para o agente conferir o próprio trabalho; check repetido vira skill de verificação; pelo menos um sistema interno por MCP | `sdd-gates` e as provas do SDD (contagem, chaves, idempotência no 2º run, backfill) |
| 6 | Um dono (DRI) ou time responsável e um líder sênior como patrocinador | Dono, prazo e orçamento do degrau 1 ainda sem definição; o patrocinador ainda não tem nome |

## Passo 1: metas em comum

Engenharia, segurança, produto e release precisam do mesmo alvo, senão cada um puxa para um lado.

**Uma métrica de velocidade e uma de qualidade.** A de qualidade garante que a velocidade não veio de baixar a régua. Nos diagramas do artigo, o exemplo é uma mudança de 20 dias que deve passar a sair em 15, sem subir a taxa de revert. O time do Claude Code mirou PR mesclado com no máximo uma pessoa envolvida, autor incluído; de junho a setembro, os PRs mesclados mais que dobraram e a parcela revertida caiu mais de 40% (número autodeclarado). A Intercom usou PRs mesclados por pessoa de R&D e downtime por mudança que quebrou.

- **Na fábrica:** a qualidade já tem métrica, a taxa de merge sem arrependimento em 30 dias ([visão executiva](visao-executiva.md)). A de velocidade é issue criada → PR mesclado, em dias (mediana e p85), lida do Jira e do histórico de PR; a regra completa está no [handoff, degrau 0](handoff-genie-code.md). Custo por mudança entregue fica como terceira linha, porque em dados ele pesa.

**Três classes de risco.** Um engenheiro sênior e o dono do controle classificam mudanças recentes, com justificativa:

| Classe | Exemplo | O que o humano revisa |
|---|---|---|
| Exploração | Protótipo, script descartável | A saída |
| Rotina | Mudança pequena e bem testada | Resultado dos testes e achados |
| Crítica | Pagamento, autenticação | Cada passo, da spec ao release |

O objetivo declarado é levar mais mudanças para menos aprovação humana, mas só depois de reforçar as salvaguardas, e usando IA para aliviar o revisor antes de cortar aprovação.

- **Na fábrica:** o [score de risco para dados](esboco-databricks.md) (alinhamento, impacto no lineage, verificação, custo de reverter, detecção) já dá baixo, médio e alto. As três classes do artigo são o critério de negócio por cima dele. Em dados, "crítica" inclui schema, PII, grant e escrita destrutiva sem histórico. Nos dois primeiros degraus todo PR continua passando por humano.

**Um eval set pequeno**, montado de incidentes, reverts e fix-forwards, de bugs que o review deixou passar e de comentários de review que acharam problema real. Engenheiros que conhecem o código confirmam cada caso. Correções nas transcrições de sessão viram bons casos.

- **Na fábrica:** os evals do SDD (20 a 50 pedidos reais com resultado aceito). Fonte de casos em dados: carga que falhou, schema que mudou na origem, duplicidade, backfill errado. Todo incidente vira eval novo.

**Donos:** patrocinador executivo (engenharia, segurança e assurance), product owner da intent, tech lead que escreve a política de review, líder de segurança desde o início, engenheiro de plataforma e gestor de release ou mudança, que montam e operam os gates.

## Passo 2: achar o gargalo

Saída do passo: um gargalo, com dono e linha de base. Levantar de 1 a 3 meses de dados por etapa:

| Etapa | Medir de… até… | Fonte no artigo | Fonte provável em dados |
|---|---|---|---|
| Plan | Pedido criado → requisito aprovado | Tracker | Jira |
| Design | Requisito aprovado → spec aprovada | Tracker ou docs | Jira, `spec.md` do SDD |
| Build e teste | Pronto para construir → PR pronto para review | Tracker e PRs | Jira e PRs |
| Deploy: CI | CI disparado → resultado final, com fila e reruns | Histórico do CI | Pipeline de CI do repo |
| Deploy: review | PR pronto → aprovações completas | Histórico de PR | Histórico de PR |
| Deploy: release | PR mesclado → em produção | PRs e logs de deploy | Deploy dos bundles, `system.lakeflow` |
| Maintain | Problema detectado → correção em produção | Incidentes e deploy | Incidentes, alertas de expectations |

No exemplo do artigo, de 20 dias de uma mudança, 15 foram de espera, e o maior trecho foi o review do deploy (7 dias).

**Maturidade:** *crawl*, as pessoas dão o prompt; *walk*, as pessoas aprovam; *run*, as pessoas definem limites e políticas. O artigo dá a progressão por etapa. Os pontos que mais tocam a fábrica:

- **Maintain, walk:** quando uma métrica sai da faixa, um script inicia o agente só com leitura; ele investiga e escreve um `intent.md`, e o dono decide corrigir, agendar ou descartar. É o **degrau 2** da fábrica (detecção que chama a triagem).
- **Deploy, walk:** o agente ajuda a diagnosticar falha de CI e revisa todo PR contra o `REVIEW.md`; code owner aprova; um hook bloqueia comando de deploy até o release manager aprovar. É o juiz separado e a regra de que o agente não tem credencial de entrega.
- **Design, walk:** a `intent.md` aceita dispara a `spec.md`, com as políticas de segurança e compliance aplicadas enquanto a spec é escrita. É o fluxo do SDD.

**Na fábrica:** os degraus 1 a 4 sobem de crawl para run, mas foram pensados de dentro para fora (triagem, detecção, implementação, entrega). O artigo pede outra ordem: medir primeiro e começar pela etapa que mais espera. No [handoff](handoff-genie-code.md), a linha de base entrou no degrau 0 e decide a ordem (D12): se o gargalo for review, um revisor em sombra (degrau S) entra logo depois da triagem; se for build e teste, a implementação vem antes da detecção; CI e release ficam com a plataforma.

## Passo 3: resolver o gargalo escolhido

Aplicar numa mudança real, com o código e os controles do time, até produção, para comparar com a linha de base.

**Preparação** (começar cedo; parte leva mais que o próprio workshop):
- uma funcionalidade central num repo existente, com o product owner presente. PRD de oito funcionalidades é grande demais; mudança de uma pessoa é pequena demais para um pod de 4 a 6;
- exemplos reais mascarados de entrada e pelo menos 10 casos de aceite com resultado esperado;
- políticas e padrões no repo, cada um com dono;
- acesso a repo e CI para todos, e um caminho até produção;
- aprovação de segurança, SSO e conectores;
- todos no mesmo lugar; remoto, uma pessoa compartilha a tela e o trabalho paralelo para.

Conferir a lista dois dias antes. Faltou documento ou caso de teste, troca o caso de uso.

**Rodar a mudança:** primeiro cada passo no prompt, à mão; automatizar só o que funciona de forma estável. Política vira skill antes de ser imposta; regra sem exceção vira hook.

**Três fases para testar um agente:**

| Fase | Como | Sai quando |
|---|---|---|
| À mão | Você dá o prompt de cada passo | Ele pega os bugs do passado |
| Sombra | O agente revisa sem agir | Não deixa passar nada sério que os revisores pegam |
| Automatizado | O agente revisa antes da aprovação humana | Pausa se os reverts subirem |

No modo sombra: avaliar no eval set, deixar o agente avaliar mudanças reais sem agir e comparar com a decisão do time. Na Anthropic, revisores de IA novos começam em sombra, e pessoas aprovam os comentários até confiar. Rodar o eval set de novo a cada mudança de regra, skill ou modelo.

- **Na fábrica:** a sombra é o próprio degrau. O revisor do degrau S lê os PRs do time e grava o veredito, sem comentar nem bloquear. A triagem do degrau 1 comenta só como sugestão, e o humano faz a triagem como antes. O juiz do degrau 3 não é sombra pura, porque reprovado para o run (D6): o humano confere os aprovados no PR e os reprovados no patch.

**Comparar e expandir**, depois de 30 dias em produção (no diagrama, a meta de velocidade é sair em 15 dias):

| | Revert não subiu | Revert subiu |
|---|---|---|
| **Bateu a meta de velocidade** | Levar a mais times | Criar testes para os bugs que passaram |
| **Ficou mais lento** | Rever o gargalo | Voltar para o modo sombra |

- **Na fábrica:** é o critério que faltava para "cada degrau só começa quando o anterior tem custo e retrabalho medidos". A janela de 30 dias é a mesma da taxa de merge sem arrependimento.

**Padrão compartilhado:** mesmo formato de intent, mesma política de review e mesmos gates para todos os times; dentro disso, cada time escolhe como trabalha e propõe mudanças. Setup pessoal de laptop vira skill, plugin e configuração gerenciada. Plugin compartilhado tem dono, de preferência 2 ou 3 engenheiros de times diferentes.

- **Na fábrica:** o framework SDD ([genie-code-agent-spec](https://github.com/douglittig/genie-code-agent-spec)) é esse padrão. Vale nomear os donos das skills antes de abrir para um segundo time.

## O próximo gargalo

Resolver um gargalo costuma revelar outro. O Deputy CISO da Anthropic diz que teste e CI costumam ser o mais doloroso nessa mudança. Em dados, isso deve aparecer cedo: a prova roda com dado real em sandbox, e teste com dado é lento. O artigo sugere um subconjunto mais rápido quando o comando de teste passa de uns 2 minutos; em dados, o candidato é shallow clone com amostra.

## Perguntas do adendo que importam para a fábrica

- **Tudo precisa virar markdown no git?** Não. Para cada artefato, uma fonte da verdade, e as cópias se ligam. Começar com o link de cada registro para o commit. Na fábrica: issue do Jira ↔ commit da `spec.md`.
- **Código legado:** não começar pelo sistema mais frágil. Começar por cobertura de teste, triagem de plantão ou uma migração.
- **Monorepo:** um pacote por vez, teste e lint por área, bloquear leitura de código gerado, uma pessoa dona do setup.
- **Muitos repos e ferramentas:** pegar uma mudança real, listar onde há informação sobre ela, deixar o agente consultar cada lugar com o acesso atual e testar com perguntas que um sênior sabe responder.
- **Mudança que cruza times:** uma spec com um dono; cada time escreve uma sub-spec ligada a ela; comparar lacunas e sobreposições antes do build.

## O que esta fonte acrescenta ao guia

1. **Ordem de adoção pelo gargalo medido**, não pela peça mais fácil de montar.
2. **Par de métricas velocidade × qualidade** declarado antes de começar.
3. **Modo sombra** como fase explícita entre o manual e o automatizado.
4. **Matriz de 30 dias** para decidir expandir, reforçar testes, rever o gargalo ou voltar para sombra.
5. **Checklist do workshop** de piloto, com 10 casos de aceite e o teste de dois dias antes.

## Viés e limites

É conteúdo de quem vende o produto. Os números (PRs dobrando, reverts caindo 40%, 84% menos pedidos de permissão) são autodeclarados. Claude Ship, Code Review, PR Steward e Claude Approvals estão em parte em beta e não existem no Databricks; na fábrica, o papel deles fica com o juiz, os gates do SDD e o humano. O método (meta dupla, gargalo, sombra, matriz) não depende dessas ferramentas.
