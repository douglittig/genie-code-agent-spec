---
name: "Fábrica agêntica de dados no Databricks — esboço v2"
description: "Esboço da fábrica agêntica de dados no Databricks (Lakeflow Jobs + tarefa Genie Code + sdd-gates), revisado com as 13 convergências do guia; peças, fluxo, PoC em degraus e riscos a testar"
tipo: esboco
updated_at: 2026-12-21
---

# Fábrica agêntica de dados no Databricks: esboço v2

**↑** [fabrica-agentica/](MAPA.md) · régua: [guia de convergências](guia-convergencias.md) · fontes: [kb/fontes-fabrica-agentica/](../../assets/documentation/fabrica-agentica/)

**Nome:** as fontes chamam de fábrica de software. Aqui o que passa pela linha é mudança em dado (pipeline, tabela, contrato), por isso fábrica agêntica de dados.

**De onde vem:** a v1 saiu da [live da TLC](../../assets/documentation/fabrica-agentica/tlc-live-02-fabrica-agentica-resumo.md). Esta v2 passa a v1 pelas 13 convergências do guia.

**O que muda da v1 para a v2:**
- identidades separadas para o agente e para a entrega, em dois jobs (o *Run as* vale para o job inteiro);
- juiz que não sabe quem escreveu;
- evals do próprio SDD;
- detecção determinística que dispara a fábrica;
- score de risco adaptado para dados;
- medição de retrabalho.

**Do [Kiro](kiro-fabrica-estavel-1000-prs.md) (21/12):** achado do juiz só bloqueia com local, evidência, gatilho e consequência; a entrega confere que todo gate esperado rodou, não só que nenhum reprovou; o executor faz só a mudança que os critérios pedem, e o resto vira follow-up. Detalhe no [handoff](handoff-genie-code.md) (D5, D6 e D7).

## 1. O que muda numa fábrica de dados

Fonte: post do [Genie ZeroOps](../../assets/documentation/fabrica-agentica/databricks-genie-zeroops-blog.md).
- **A falha também vem do dado**: schema que mudou na origem, carga atrasada.
- **A falha pode ser silenciosa** e contaminar tabelas por semanas.
- **Verificar pede dado real sem tocar produção**: shallow clone em sandbox. Ressalva da doc: em tabela gerenciada, `VACUUM` no clone pode apagar arquivos da origem, então o sandbox proíbe `VACUUM`.
- **Lineage é obrigatório** para medir impacto e achar a causa.

O "validar o comportamento, não o patch" do guia (convergência 4) vira, em dados: **provar no resultado da tabela, não só no código.** Isso inclui contagem, chaves, nulos, duplicidade, idempotência num segundo run e backfill.

## 2. Peças × convergências

| # | Convergência | Peça no Databricks | No SDD v2 | Falta / ressalva |
|---|---|---|---|---|
| 1 | Loop | Entrada: automação do Jira → `run-now` do Lakeflow Jobs; ou job agendado lendo `system.*` | — | Montar o job de medição que fecha o loop |
| 2 | Triagem e spec por risco | Tarefa Genie Code de triagem devolve `{sinal\|ruído, tamanho S/M/L/C, diagnóstico}` | L/C volta para o Define interativo | Montar |
| 3 | Contrato | `{{tasks.x.output.response}}` → tarefa Python com `sdd-gates` validando o JSON | `sdd-gates` | ✅ existe |
| 4 | Prova no comportamento | DABs em `dev` + expectations/pytest + shallow clone da tabela de produção, criado por um job de preparo (o SP-agente não ganha `USE CATALOG` na produção) | Provas do SDD | DABs e expectations GA; shallow clone em UC é Public Preview |
| 5 | Juiz separado | 2ª tarefa Genie Code com a skill de review, **sessão limpa e sem a autoria no prompt**; devolve `{veredito, hash}`, no máximo 3 rodadas. Achado só bloqueia com local, evidência, gatilho e consequência; o resto é aviso. Roda sempre, porque é barato (uma chamada de review) | Verifier | Montar |
| 6 | Regra determinística | Checks fixos no `sdd-gates` e expectations; erro que aparece 2× vira regra da skill ou do gate | Skills em `.assistant/skills` | Parcial |
| 7 | Fonte única | Repo (spec, plano, decisões) + Confluence upstream/downstream + Unity Catalog (lineage) | Fontes do SDD | Parcial |
| 8 | Fábrica como código | DABs definem o Job B (entrega), os jobs de medição e de faixas de controle, o pacote `sdd-gates` e as permissões. O Job A, que tem as tarefas Genie Code, fica na UI | — | ⚠️ A tarefa Genie Code não entra em DABs, Jobs API nem SDK. Testar: `bundle deploy` sobre esse job apaga a tarefa? export/import da definição funciona? |
| 9 | Identidade separada | **Dois jobs.** Job A roda como SP-agente (grant só no catálogo dev, sem credencial Git de escrita): triagem, execução, juiz; grava o patch num volume. Job B roda como SP-entrega, disparado pelo fim do A: lê o patch e abre o PR. O SP-agente não lê a credencial do SP-entrega | — | Montar. Ver risco 1 |
| 10 | Autonomia medida | Score de risco por mudança (seção 4); automerge nunca no início | — | Montar |
| 11 | Medição | `system.billing.usage` + traces do Genie Code + tabela `fabrica.execucoes` | — | `system.billing.usage` GA; traces do Genie Code em Beta e não confirmados no workspace. Conferir que valor de `usage_metadata.genie.surface` a tarefa de job grava (só o do CLI está documentado). Montar a tabela |
| 12 | Multimodelo | Unity Gateway (`ug claude`, `ug codex`) para agentes de fora, com MCPs gerenciados | — | Unity Gateway GA (ago/2026); `ug` documentado no Azure, sem selo de preview em 14/12 |
| 13 | Humano dono | Humano aprova o PR e o deploy em produção | Gates humanos do SDD | — |

**Operação e incidentes:** o Genie ZeroOps (detecta e avalia pelo lineage) é a "pressão para frente" pronta. ⚠️ Está em **Beta** desde nov/2026: o admin liga na página *Previews* do workspace. A validação em sandbox com clone foi prometida no blog de jun/2026 e não aparece na doc atual. A configuração é por usuário e não pode ser compartilhada com service principal.

## 3. Fluxo

```
Jira (label)  ·  job de faixas de controle (system.*)  ·  ZeroOps (Beta)
        │  run-now com parâmetros (issue_id)
        ▼
── Job A · Run as SP-agente (só dev, sem credencial Git de escrita) ──
[1 Entrada]   Python: tipo certo? fábrica ligada? duplicada? limite/hora?
[2 Triagem]   Genie Code (SP-agente, só leitura) → JSON contrato
[3 Gate]      sdd-gates valida o contrato ── falhou → comenta no Jira, para
[4 Roteador]  If/else: S/M segue | L/C → humano (Define interativo)
[5 Executor]  Genie Code + skills SDD → só o que os critérios pedem + provas em dev → patch num volume
[6 Gate]      sdd-gates: provas presentes? raio de ação? score de risco
[7 Juiz]      Genie Code em sessão limpa, sem autoria → {veredito, hash} (≤3 rodadas)
── Job B · Run as SP-entrega, disparado pelo fim do Job A ──
[8 Entrega]   todo gate esperado rodou? → lê o patch → abre PR → humano aprova → CI/DABs → mede em 30 min → ok ou rollback
        └── cada etapa grava em fabrica.execucoes (custo, veredito, retrabalho) → painel
```

O que mudou em relação à v1:
- **Etapa 5:** o agente não abre PR com a própria identidade. Ele deixa o patch num volume, e quem abre o PR é o Job B, com outra identidade, no padrão do autofix do Codex. Tem de ser outro job porque, no Lakeflow Jobs, o *Run as* vale para todas as tarefas do job, e o agente teria acesso a qualquer segredo que essa identidade lê.
- **Etapa 7:** o juiz não recebe quem fez.
- **Entrada:** ganha as faixas de controle, a detecção determinística vinda do playbook da Anthropic.

## 4. Score de risco de merge para dados

Adaptação das 5 categorias da Warp:

| Categoria | Pergunta em dados | Sinal que o gate lê |
|---|---|---|
| Alinhamento | A mudança bate com a spec e o plano, sem mudanças "de carona"? | Arquivos tocados × plano |
| Impacto | Quantas tabelas e consumidores ficam abaixo no lineage? Toca schema, PII ou grant? | Lineage do UC + diff de DDL e tags |
| Verificação | Rodou com clone real? Idempotência no 2º run? Backfill testado? | Provas do SDD |
| Custo de reverter | Dá para voltar com `RESTORE`/time travel e redeploy, ou a mudança é destrutiva (drop, overwrite sem histórico, retenção vencida)? | DDL e modo de escrita |
| Detecção | Se quebrar em produção, aparece? (expectations, alerta, faixa de controle) | Checks ativos na tabela |

Baixo, médio ou alto. Nos dois primeiros degraus todo PR passa por humano; o score só ordena a fila de revisão.

Por cima do score fica a classe de risco do time ([artigo da Anthropic de 17/12](sdlc-ai-native-por-onde-comecar.md)): exploração, rotina e crítica, separadas por um engenheiro sênior e pelo dono do controle a partir de mudanças recentes. O artigo também mostra um classificador achando mudança arriscada; na fábrica, a lista é escrita por humanos e o agente não classifica. Em dados, crítica inclui schema, PII, grant e escrita destrutiva sem histórico, e nunca segue automático. O score diz a ordem; a classe diz quanto o humano revisa.

## 5. Medir a própria fábrica

- **Custo por mudança**, a partir de `system.billing.usage` e dos traces.
- **Retrabalho**: rodadas do juiz e correções depois do PR (Factory: medir correção, não sessões).
- **Taxa de merge sem arrependimento**: PR aprovado que não gerou incidente nem rollback em 30 dias. O conceito é do Eno; a janela de 30 dias é nossa.
- **Evals do SDD**: 20–50 pedidos reais com resultado aceito. Rodam no CI quando muda uma skill ou um gate (Anthropic). Todo incidente vira um eval novo.
- **Velocidade contra a linha de base**: dias de issue criada a PR mesclado (mediana e p85), medidos de 1 a 3 meses antes do degrau 1. O tempo da etapa que mais espera fica como meta de etapa, para saber onde agir. Uma meta de velocidade e uma de qualidade (a taxa de merge sem arrependimento) são escritas antes de começar, para a velocidade não vir de baixar a régua.

## 6. PoC em degraus, do menos ao mais autônomo

0. **Linha de base.**
   - Tempo de cada etapa (plan, design, build, CI, review, release, maintain) de um time-piloto, de 1 a 3 meses, do Jira, do histórico de PR e do deploy.
   - A etapa que mais espera ganha dono e decide a ordem: se for review, um revisor em sombra (lê os PRs do time e grava o veredito, sem comentar nem bloquear) entra antes das faixas de controle; se for build e teste, a implementação vem antes das faixas; se for CI ou release, a etapa vai para a plataforma, porque nenhum degrau a encurta.
   - Classes de risco escritas e um eval set inicial de incidentes, reverts e bugs que o review deixou passar.
1. **Triagem só leitura.**
   - Job → Genie Code devolve o diagnóstico em JSON → `sdd-gates` valida → tabela `triagens` (comentário no Jira, opcional).
   - Prova o contrato e mede o custo desde o dia 1.
   - Primeiro experimento: confirmar o que a tarefa Genie Code consegue fazer no repositório (push, PR) e com quais grants.
2. **Faixas de controle + diagnóstico.**
   - Job determinístico sobre `system.*` (falha de job, duração, custo).
   - A 2σ chama a triagem só leitura; o diagnóstico vira issue.
   - Ninguém escreve nada.
3. **Implementação S com duas identidades e juiz.**
   - Job A (agente em dev → juiz em sessão limpa → patch no volume) → Job B (SP-entrega abre o PR) → humano aprova.
   - O veredito do juiz é comparado com o do humano: o aprovado não tira nenhuma revisão, e cada reprovado é conferido pelo humano no patch.
   - Os evals do SDD entram no CI.
4. **Entrega e medição.**
   - Deploy por CI e DABs, medição pós-deploy e rollback ensaiado.
   - Score de risco ordenando a fila.
   - Testar o ZeroOps em Beta, sabendo que ele roda com a config de um usuário, não de SP.

Todo agente que decide ou julga passa por três fases: à mão, sombra e automatizado; na PoC nenhum sai da sombra. Depois de 30 dias em produção, cada degrau é julgado contra a linha de base, em quatro casos:
- bateu a velocidade e o revert não subiu: levar a mais um time;
- bateu a velocidade e o revert subiu: escrever testes para os bugs que passaram;
- não bateu e o revert não subiu: rever o gargalo;
- não bateu e o revert subiu: voltar para a sombra.

## 7. Riscos a testar antes de prometer

1. **O auto-approve fica sempre ligado** e "não é fronteira de segurança".
   - O limite tem de vir do grant do SP (só dev, sem produção) e da separação em dois jobs.
   - `CAN MANAGE RUN` só para quem poderia editar o prompt.
2. **A tarefa Genie Code só existe pela UI.** A fábrica não fica 100% como código (convergência 8). Testar se um `bundle deploy` apaga a tarefa e se o export/import da definição do job funciona.
3. **Push e PR pela tarefa:** não testado. O agente interativo bloqueou `bundle deploy`/`destroy` sem autorização na sondagem F. Na tarefa de job o auto-approve fica sempre ligado, então esse bloqueio pode não se repetir.
4. **Genie Code CLI** autentica só como usuário (U2M), então não serve para CI.
5. **Custo:** Genie é pay-as-you-go. Medir desde a 1ª execução. O harness completo da Anthropic (avaliador que roda o app, várias rodadas) custou mais de 20× o solo. Decisão: o juiz simples da etapa 7 roda sempre; um avaliador pesado só entra a partir do tamanho M, se a medição mostrar que vale.
6. **ZeroOps** está em Beta. A config é por usuário e não aceita SP, o que conflita com uma fábrica operada por SP.
7. **Clone e sandbox:** quem cria o shallow clone precisa de `USE CATALOG`/`USE SCHEMA` na origem. Por isso o clone é feito por um job de preparo, e o sandbox proíbe `VACUUM`.
8. **Prompt injection pela issue:** sanitizar o texto do Jira antes de virar prompt, e só labels de quem tem permissão disparam a fábrica.
