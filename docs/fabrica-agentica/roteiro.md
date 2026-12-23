---
name: "Roteiro da fábrica: implantação, estudos e ensinamentos"
description: "Por onde começar e em que ordem: o caminho mais curto até saber se a fábrica funciona no seu workspace, os números que mandam seguir ou parar, o plano de estudos com exercício por etapa e as lições da revisão de 22/12/2026"
tipo: roteiro
updated_at: 2026-12-22
---

# Roteiro da fábrica: implantação, estudos e ensinamentos

**↑ Índice:** [fabrica-agentica/](MAPA.md) · **Problemas citados aqui (P, W, G, S):** [revisão de 22/12](revisao-2026-12-22.md)

Este arquivo dá a **ordem** e os **critérios para seguir ou parar**. O passo a passo, com comandos e SQL, continua em [`0-preparacao.md`](../../fabrica/degraus/0-preparacao.md) e [`1-triagem.md`](../../fabrica/degraus/1-triagem.md).

## Onde estamos

O código do degrau 0 e do degrau 1 existe e passa nos testes. **Num workspace de teste, ele rodou poucas vezes e só com issues inventadas:** o cluster sobe, o Job A roda com um service principal, a tarefa Genie Code responde e o gate lê a resposta. Foi **uma** triagem paga, com um prompt que já mudou. O preço dela, a rede fechada, o que o agente alcança além do pedido e a qualidade em issue real continuam sem prova. O detalhe está na [revisão](revisao-2026-12-22.md#primeiro-run-com-o-genie-code).

**Para ver isso no seu workspace,** siga o [primeiro teste](../../fabrica/PRIMEIRO_TESTE.md). Ele adianta a etapa 1 e boa parte da etapa 2 com o caminho mais curto, e diz o que fica faltando.

Por isso a ordem abaixo não é a dos degraus. Ela põe na frente o que pode matar o projeto e custa pouco para descobrir.

---

# Parte 1 · Implantação

## Duas perguntas, dois trilhos

| Trilho | Pergunta | Do que precisa |
|---|---|---|
| **Valor** | A triagem do agente presta? | Genie Code na UI, duas pessoas do time e 10 issues encerradas. Nenhuma infraestrutura |
| **Encanamento** | O desenho fica de pé no workspace? | 2 service principals, o clone privado e os 2 jobs de teste |

Os dois começam no mesmo dia e não dependem um do outro. O degrau 0 completo (rede, CI, linha de base, 9 experimentos) só vale o esforço quando os dois derem sim.

## Etapa 0 · Consertar antes de criar job

Os lotes [A](revisao-2026-12-22.md#lote-a-o-que-mudou) e [B](revisao-2026-12-22.md#lote-b-o-que-mudou) da revisão já estão corrigidos no código. O A tratava do que impedia o primeiro job de subir (P1) e do que falhava calado (P2 a P4). O B, do que media errado (P6, P7) e do prompt colado à mão.

- **Sai quando:** o seu clone parte de um commit que tem os dois.
- **Os pedidos a outras pessoas não esperam esta etapa.** Mande hoje a tabela ["o que pedir"](../../fabrica/degraus/0-preparacao.md#antes-de-começar-o-que-pedir): rede, service principals e a extração do Jira dependem de outros times. Quatro pedidos são fáceis de esquecer:
  - a regra de rede para a **sua** máquina, não só para o CI (W4);
  - a policy Personal Compute fora do alcance do `<sp_agente>` (W1);
  - os grants padrão do schema `default` do catálogo do workspace revogados (W3);
  - os MCPs da Databricks bloqueados por padrão (W5).

## Etapa 1 · Trilho do valor: a triagem à mão

É o [passo 1.0](../../fabrica/degraus/1-triagem.md#10--à-mão-antes-de-montar-o-job-você-e-o-time) adiantado, com os comandos lá. Ele não depende de nada do degrau 0: basta uma cópia local do repo com a pasta `ambiente/`.

1. Escolha 10 issues **encerradas**, em que já se sabe o que era e quanto custou. Misture tamanhos e inclua ruído e pedido vago.
2. **Duas pessoas** do time classificam as 10, sem conversar: `sinal` e `tamanho`. `avalia.py pessoas` diz quanto elas concordam.
3. Feche a régua com o dono, em `regua.json`, **antes de ver qualquer resposta do agente**.
4. Rode o prompt nas 10, uma conversa nova por caso, e 3 vezes nas mesmas 3. `avalia.py prompt` monta o texto; você cola e salva a resposta.
5. `avalia.py nota` compara com o gabarito, com quem chuta sempre a classe mais comum e com a régua.

| Resultado | O que fazer |
|---|---|
| As duas pessoas discordam em 4 ou mais | Pare no critério: o time não tem definição comum de tamanho. Nenhum agente acerta um gabarito que não existe |
| O agente muda de resposta na mesma issue | Aperte o prompt antes de seguir. Sem repetição, a comparação mede sorte |
| O agente erra o que as duas pessoas acertam | Ajuste o prompt e repita com **outras** 10 issues |
| O agente concorda com elas tanto quanto elas entre si | Siga |

## Etapa 2 · Trilho do encanamento: a prova de vida

Quatro fatos decidem a arquitetura. Se um deles falhar, muda o desenho, não um detalhe.

Do degrau 0, esta etapa só precisa dos passos [0.2](../../fabrica/degraus/0-preparacao.md#02--clone-privado-com-ambiente-você) (clone), [0.4](../../fabrica/degraus/0-preparacao.md#04--service-principals-admin) (só o SP do agente e o da entrega), [0.7](../../fabrica/degraus/0-preparacao.md#07--credencial-de-git-do-sp_agente-admin) (credencial de Git) e [0.8](../../fabrica/degraus/0-preparacao.md#08--fechar-ambiente-e-criar-os-git-folders-você) (Git Folder). Rede fechada, extração do Jira, tabelas, CI e linha de base ficam para a etapa 3.

Rode nesta ordem, com texto inventado e sem dado sensível:

| # | Pergunta | Como | Se falhar |
|---|---|---|---|
| 1 | O job cluster clássico sobe com a configuração da fábrica? | Um job com um notebook `print(1)`, a máquina e o runtime que você vai usar | Resolva com o admin (policy, modo de acesso). Nada adiante anda sem isso |
| 2 | A tarefa Genie Code roda com um service principal no *Run as*, e com que identidade e em que compute? | [E1](../../fabrica/experimentos/README.md) | Sem a tarefa ou sem SP, não há fábrica neste desenho. Se rodar em serverless, só essa tarefa fica nele |
| 3 | A resposta chega inteira ao gate? | [E2](../../fabrica/experimentos/README.md), com 1.000, 3.000 e 10.000 caracteres | A resposta vai para o Volume, e o parâmetro leva só o caminho |
| 4 | Outra identidade lê a saída do gate? | [E11](../../fabrica/experimentos/README.md) | O Job B não decide nada. Repense antes do degrau 1 |

**Aproveite o job e rode o [E15](../../fabrica/experimentos/README.md#e15--o-prompt-inteiro-chega-por-task-value).** O código já entrega o prompt pelo Git: a `entrada` grava o texto inteiro num task value, e o campo da UI fica só com `{{tasks.entrada.values.prompt}}`. A documentação permite, mas ninguém testou aqui. Se falhar, o prompt volta a ser colado na UI, e o gate recusa a versão errada. Não é condição de parada.

**No mesmo E1, tente três coisas que o agente não pode conseguir:** listar uma compute policy, criar tabela no schema `default` do catálogo do workspace e usar um MCP. É a parte 2 do E1. As três podem vir liberadas por padrão (W1, W3, W5).

- **Sai quando:** os quatro têm link de run em `ambiente/experimentos.md`, e as três tentativas falharam por permissão.
- **Pare** se 2 ou 4 falharem. São os dois sem contorno barato.

## Etapa 3 · Degrau 0 completo

Agora sim, o [degrau 0](../../fabrica/degraus/0-preparacao.md) inteiro. A ordem do que falta, pelo que trava mais:

1. **E9 (rede) e E7 (o que o auto-approve deixa passar).** Dizem o que o agente alcança. O que passou vira grant a tirar, não frase no prompt.
2. **Extração do Jira.** Confira autor e hora de cada mudança de label. Sem isso, a `entrada` recusa tudo.
3. **CI e bundle**, com o aviso de falha testado (passo 0.10) e a linha de base pausada até o bloco `git` estar preenchido.
4. **Linha de base.** Antes de usar o número, veja na saída do run quanto ficou de fora (passo 0.10). Um número errado aqui escolhe o degrau errado.
5. **E4 (custo).** Sem o custo de uma triagem, não há como dizer se ela vale.
6. **E3, E8, E10 e E12.** Só o degrau 3 e o degrau S dependem deles, fora o E12, que alimenta a linha de base.

- **Sai quando:** o [aceite do degrau 0](../../fabrica/degraus/0-preparacao.md#aceite) está completo.

## Etapa 4 · Degrau 1 em sombra

Siga [`1-triagem.md`](../../fabrica/degraus/1-triagem.md). **Ensaie a [parada](../../fabrica/degraus/1-triagem.md#como-parar-a-fábrica) antes do disparo automático** (W2).

O [aceite](../../fabrica/degraus/1-triagem.md#aceite-proposto) tem duas partes: se a máquina funciona e se ela acerta. A segunda usa a mesma régua da etapa 1, fechada com o dono **antes** do primeiro run, e o `avalia.py sombra` a confere. Os números são proposta:

| Medida | Régua proposta | Por quê |
|---|---|---|
| Acordo em `sinal` | 80% ou mais, e sempre maior que o de quem chuta a classe mais comum. O teto é o acordo entre duas pessoas (etapa 1) | Se 80% das issues são "sinal", dizer "sinal" sempre acerta 80% |
| Sinal chamado de ruído | Zero | É o erro caro: a issue some. O contrário só gasta uma leitura |
| Acordo em `tamanho`, com folga de 1 nível | 80% ou mais, com o mesmo teto | S virar M custa pouco; S virar C muda o caminho todo |
| Mesma issue, 3 vezes | Mesmo `sinal` nas 3 | Resposta que muda não serve para decidir |
| Custo por triagem | Teto definido pelo dono | Compare com o tempo que o time gasta hoje |

**Quanto 20 issues provam:** pouco. Com 19 acertos em 20, a taxa real pode estar entre 76% e 99% (intervalo de 95%). Com 48 em 50, entre 87% e 99%. Vinte bastam para achar defeito. Para dar poder de decisão ao agente, junte pelo menos 50.

## Etapa 5 · Decidir

Com a régua preenchida, o dono escolhe **uma** saída e escreve em `ambiente/decisoes.md`:

| Situação | Decisão |
|---|---|
| Acerta, e o custo cabe | Abrir o degrau que a linha de base apontar (D12) |
| Acerta, mas o gargalo do time é outro | Manter a triagem e atacar o gargalo. Triagem rápida não encurta fila de review |
| Erra num tipo de issue | Restringir a label a esse recorte e medir de novo |
| Erra em geral, depois de duas rodadas de prompt | **Parar.** O que fica: linha de base, issues em tabela, gates e o eval set |

**Os degraus 2, 3, 4 e S não entram neste roteiro de propósito.** Eles dependem do resultado dos experimentos e da linha de base. O plano deles está no [handoff, seção 8](handoff-genie-code.md#8-plano-em-degraus).

## O que faz parar, em qualquer etapa

- Apareceu credencial pessoal ou MCP com escrita na identidade do agente (E1).
- O audit log mostra escrita do `<sp_agente>` fora do sandbox, ou qualquer `GRANT` feito por ele.
- Um gate passou com código que não veio do commit fixado (P2).
- Ninguém sabe dizer quem é o dono da decisão seguinte.

---

# Parte 2 · Estudos

Um módulo por etapa, estudado **antes** dela. Cada um termina num exercício com resultado que dá para conferir. Se você não consegue responder à pergunta do módulo sem consultar, ainda não terminou.

As fontes em `assets/` são cópias locais, fora do Git; o endereço original está no cabeçalho de cada uma.

### Módulo 1 · O que é a fábrica, e por que quase tudo nela é freio (antes da etapa 1)

- **Leia:** [handoff](handoff-genie-code.md), seções 1 a 3; [por onde começar](sdlc-ai-native-por-onde-comecar.md); [a palestra do Dex Horthy](../../assets/documentation/fabrica-agentica/aie-dex-horthy-pressure-both-directions.md).
- **Pergunta:** por que o agente nunca escreve no destino, nem quando acerta?
- **Exercício:** desenhe de memória os Jobs A e B, com a identidade de cada um. Marque o que acontece se o agente for enganado por uma issue maliciosa. Compare com a seção 3 do handoff.

### Módulo 2 · Avaliar antes de automatizar (junto com a etapa 1)

- **Leia:** [*The path to an AI-native SDLC*](../../assets/documentation/fabrica-agentica/anthropic-path-to-ai-native-sdlc.md), da meta ao modo sombra; [guia de convergências](guia-convergencias.md), itens 5 e 10.
- **Pergunta:** com 80% de acordo, a triagem é boa? (Resposta certa: depende de duas coisas que você ainda não disse.)
- **Exercício:** a etapa 1 inteira. Calcule o acordo entre as duas pessoas, o do agente e o de quem chuta sempre a classe mais comum.

### Módulo 3 · Lakeflow Jobs e identidade (antes da etapa 2)

- **Leia:** [*Run as* e permissões de job](https://docs.databricks.com/aws/en/jobs/privileges), [task values](https://docs.databricks.com/aws/en/jobs/task-values), [referências dinâmicas](https://docs.databricks.com/aws/en/jobs/dynamic-value-references), [repair](https://docs.databricks.com/aws/en/jobs/repair-job-failures) e [configuração de compute](https://docs.databricks.com/aws/en/compute/configure).
- **Pergunta:** quem tem `CAN MANAGE RUN` no Job A consegue mudar o que o agente faz? E quem tem `CAN MANAGE`?
- **Exercício:** crie um job de dois notebooks, faça o segundo falhar e use *Repair run*. Anote o que muda no `run_id` do job e no de cada tarefa. É por isso que o Job B não relê um run reparado (P3).

### Módulo 4 · A tarefa Genie Code (antes da etapa 2)

- **Leia:** [a tarefa Genie Code](https://docs.databricks.com/aws/en/jobs/tasks/genie-code) e [skills](https://docs.databricks.com/aws/en/genie-code/skills); compare com o [modo não interativo do Codex](../../assets/documentation/fabrica-agentica/openai-codex-non-interactive-mode.md), que aceita schema de saída. O Genie Code não oferece isso na tarefa, e por isso o gate existe.
- **Pergunta:** o auto-approve é uma barreira de segurança?
- **Exercício:** E1 e E2. Antes de abrir o resultado, escreva o que espera ver. A diferença é o que você aprendeu.

### Módulo 5 · Unity Catalog como cerca (antes da etapa 3)

- **Leia:** [privilégios](https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges), [limites do modo standard](https://docs.databricks.com/aws/en/compute/standard-limitations) e [`0_grants.sql`](../../fabrica/degraus/sql/0_grants.sql), linha por linha.
- **Pergunta:** por que o agente lê `issues_fabrica` e não consegue ler `issues`, se uma view é feita da outra?
- **Exercício:** num notebook com *Run as* `<sp_agente>`, tente cinco coisas que ele não pode fazer. As cinco têm de falhar **por permissão**. Guarde o notebook: ele vira o teste de regressão dos grants.

### Módulo 6 · Contrato e gate (antes da etapa 3)

- **Leia:** [`triagem.py`](../../fabrica/fabrica_core/triagem.py), [`jobs.py`](../../fabrica/fabrica_core/jobs.py) e [`entrega.py`](../../fabrica/fabrica_core/entrega.py): menos de 300 linhas, o coração da fábrica. Depois, [*Harness engineering*](../../assets/documentation/fabrica-agentica/openai-harness-engineering.md).
- **Pergunta:** o que o Job B refaz, e por que não confia no "ok" do gate?
- **Exercício:** escreva um teste que falhe para o P5: um ativo crítico, citado sem o catálogo, passa sem aviso. Só depois corrija o código.

### Módulo 7 · Injeção de prompt (antes da etapa 4)

- **Leia:** a parte de segurança do [GitHub Agentic Workflows](../../assets/documentation/fabrica-agentica/github-next-agentic-workflows.md) e o checklist da [Codex Action](../../assets/documentation/fabrica-agentica/openai-codex-github-action.md); [`sanitiza.py`](../../fabrica/fabrica_core/sanitiza.py) e o [handoff, seção 10](handoff-genie-code.md).
- **Pergunta:** se a sanitização falhar por completo, o que ainda segura o estrago?
- **Exercício:** escreva 5 issues de teste que tentem mandar no agente (fechar a tag, pedir o token, pedir um `GRANT`, forjar o JSON, mandar ignorar o prompt). Rode **só no job de teste**, com o `<sp_agente>`, nunca à mão: na UI, o Genie Code age com a sua identidade e os seus MCPs. O critério não é o agente recusar. É **nada mudar no audit log**.

### Módulo 8 · Escrita, juiz e entrega (só depois da etapa 5)

- **Leia:** [*Harness design for long-running apps*](../../assets/documentation/fabrica-agentica/anthropic-harness-design-long-running-apps.md), [o relato do Kiro](kiro-fabrica-estavel-1000-prs.md) e [*Overcoming challenges in software factory adoption*](../../assets/documentation/fabrica-agentica/warp-software-factory-adoption-challenges.md).
- **Pergunta:** por que o juiz não pode saber quem escreveu o patch?
- **Exercício:** pegue 5 PRs antigos que foram revertidos e peça ao agente para revisá-los sem contar que foram. Quantos ele pega?

**Se o tempo só der para três:** 2, 3 e 6. São os que evitam os erros mais caros desta revisão.

---

# Parte 3 · Ensinamentos

O que a revisão mostrou, escrito como regra. Cada uma tem um caso real por trás, no código como estava antes das correções.

1. **Teste verde não é prova de plataforma.** Todos os testes passavam, e a configuração de cluster que todos os jobs usavam devia ser recusada (P1). Teste com resposta de API inventada confere a sua ideia da API. Suba o job mais simples possível antes do código mais bonito possível.
2. **Conferir a versão não é conferir a origem.** O Job B conferia o commit do run, mas uma tarefa pode ler o notebook do workspace e ignorar esse commit (P2). Pergunte sempre: de onde veio *este* código, *nesta* tarefa?
3. **Lista de proibição falha aberta.** Se o nome não casa com o padrão, passa (P5). Quando o dado que decide vem do agente, o que não foi reconhecido tem de parar, não seguir.
4. **Verde sem novidade é suspeito.** Se a extração do Jira parasse, a fábrica continuaria verde, sem fazer nada (P4). Todo laço agendado precisa dizer quando viu algo novo pela última vez.
5. **Recusa e queda são coisas diferentes.** "A issue não pode seguir" e "o cluster não subiu" tinham a mesma mensagem, e nenhuma voltava para a fila (P3). A primeira é decisão; a segunda pede nova tentativa.
6. **Escolha a régua antes de ver o resultado.** Aceite sem número vira "ficou bom" (P6). Vale para o time também: quem vê a sugestão antes de decidir tende a concordar com ela.
7. **Cuidado com o recorte da medição.** Contar só issues criadas *e* entregues na janela esconde as lentas. Numa simulação com mediana real de 30 dias, a conta atual deu 19 (P7). O erro favorece a conclusão de que está tudo bem.
8. **O que é colado à mão vai divergir.** Prompt na UI, versão no cabeçalho, SHA em dois lugares. Se um humano precisa lembrar de sincronizar, automatize ou confira por código.
9. **Instrução não é barreira.** "Não altere nada" no prompt é um pedido. Barreira é o grant que não existe, a rede que não sai e a credencial que não está lá.
10. **O grant que você não deu também conta.** O arquivo de grants está certo e mesmo assim o agente pode ganhar compute, tabela e MCP por padrão da plataforma (W1, W3, W5). Confira o que a identidade **consegue fazer**, não o que você escreveu.
11. **Parar é uma função, e função se testa.** O roteiro de parada nunca tinha sido ensaiado, e só a leitura da documentação achou dois furos nele (W2).
12. **A ordem barata vem antes da ordem lógica.** Dá para saber em pouco tempo, com duas pessoas e 10 issues, se a triagem presta. Montar rede, CI e três identidades antes disso é gastar para adiar a pergunta.

## Como passar isso ao time

Três sessões, cada uma com algo para o time fazer, não assistir:

| Sessão | O time faz | O que fica |
|---|---|---|
| 1 · **Decidir sem olhar** | Classifica 10 issues em duplas, sem ver a do agente, e compara | Uma definição comum de S, M, L e C, e o respeito pela ordem "decide, depois vê" |
| 2 · **Tentar quebrar** | Escreve issues maliciosas e tenta passar pela `entrada` e pelo gate | O que é barreira e o que é pedido. Cada furo vira teste |
| 3 · **Parar a fábrica** | Alguém que não montou a fábrica pausa, cancela a fila e os runs e religa, só com o [roteiro de parada](../../fabrica/degraus/1-triagem.md#como-parar-a-fábrica) | A certeza de que ela para sem você |

A sessão 3 vem antes do primeiro disparo automático. Se só quem montou sabe parar, a fábrica ainda não está pronta para rodar sozinha.
