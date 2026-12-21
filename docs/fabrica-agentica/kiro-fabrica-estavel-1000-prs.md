---
name: "Kiro: fábrica estável a 1.000 PRs por semana"
description: "Síntese do post do time do Kiro Crew (26/10/2026) sobre como manter a qualidade com agentes mesclando 1.000 PRs por semana: confiança vinda de teste, os 5 estágios do review, veredito único PR Readiness, revisores por papel e por família de modelo, definição de bloqueio, loop prepare-pr, freio de over-engineering e checagens depois do merge, com o encaixe de cada ponto na fábrica agêntica"
tipo: guia
updated_at: 2026-12-21
---

# Kiro: fábrica estável a 1.000 PRs por semana

**↑** [fabrica-agentica/](MAPA.md)

**Fonte:** *Keeping a software factory stable at 1,000 PRs a week*, de Zejiang (Joe) Guo, Bolin Chen e Zezhen Xu (Kiro), publicado em 26/10/2026. [Post original](https://kiro.dev/blog/software-factory-stability/).

**Par:** o [*AI-native SDLC playbook*](../../assets/documentation/fabrica-agentica/anthropic-ai-native-sdlc-playbook.md) descreve o estado final e o [*por onde começar*](sdlc-ai-native-por-onde-comecar.md) diz como chegar lá. Este post é um relato de quem já chegou: um time pequeno em que o gargalo virou review e qualidade, e o que ele montou para isso.

## A tese

No post anterior, o time contou que três engenheiros e um grupo de agentes mesclaram 1.000 PRs numa semana. Este responde como isso não quebra tudo, e troca a pergunta: como um humano responde por um PR que não escreveu e não leu linha por linha?

A resposta deles: **a confiança nunca veio só da leitura no review, veio do teste.** Uma pessoa não lê toda mudança, mas um pipeline testa todas, sempre do mesmo jeito. A qualidade vira problema de CI/CD e de teste. O time gasta cerca de 20% do tempo em infraestrutura de automação e diz ter passado de 90% de cobertura, com meta de 100%.

"Conhecer um PR" também muda. Ninguém decora o diff: o time pede ao agente um resumo em linguagem simples, apoiado no código, na evidência de teste (prints, vídeos, dados) e no registro de review que o CI escreve em todo PR: cada achado, como foi corrigido ou respondido com evidência, cada check e o veredito final. **É por esse registro que o time responde.**

## Os 5 estágios

Ninguém planejou tudo de antemão. Cada estágio resolveu um problema e revelou o seguinte, e nenhum está terminado.

| Estágio | O que fizeram | O que aprenderam |
|---|---|---|
| Antes | Review humano de toda mudança, no início de março | Durou menos de um dia |
| 1. Bot de review | Regra: todo comentário da IA resolvido antes do merge | Virou atrito. Sem teste ponta a ponta, o humano testava à mão. Comentários chegavam rodada após rodada, e cada correção puxava comentário novo. Não dava para ver por que uma regra disparou ou falhou |
| 2. Severidade e 2º revisor | Achado bloqueante e preocupação real se corrigem no mesmo PR; nit vira issue de follow-up. Um agente de review próprio, em várias passadas, cada uma pulando o que as anteriores acharam, para sair tudo numa rodada. Skills para rodar teste e review na máquina antes de abrir o PR | Os revisores de IA acharam problemas mais fundos do que um humano costuma achar, e o time largou a leitura linha por linha. O loop movido por humano afastava quem contribuía |
| 3. CI de verdade e revisores por papel | No GitHub: build, teste unitário e ponta a ponta em todo PR; um pod de teste roda a mudança isolada e anexa prints e vídeos ao PR | Mais checks geram mais resultado para ler, e o humano virou o gargalo |
| 4. Loop fechado | Skill `prepare-pr` leva o PR até o verde; veredito único PR Readiness; merge automático de PR simples | Com um sinal só, o agente roda o loop e o humano decide só o que precisa dele |
| 5. Depois do merge | Testes no produto antes do release, segurança em camadas, refatoração periódica, checks em escala e processo de entrada | Passar em tudo antes do merge não é ficar saudável com o tempo |

## As peças que importam para a fábrica

**Quem julga vem da main.** PR de fork roda sem segredo nenhum e só entrega resultado como dado. As regras de review são carregadas da `main`, nunca do PR. Na figura: *A PR never writes its own judge.*

**Revisores por papel e por família de modelo.** Um revisor de design (a mudança cabe na arquitetura? há solução muito mais simples?), um de primeiros princípios (corrige a causa? o usuário precisa disso?), um de UX para o que o usuário vê. O código passa por revisores de **famílias de modelo diferentes**, porque um modelo revisando código da própria família tem os mesmos pontos cegos. Integração é onde o agente mais erra, porque cada mudança parece certa sozinha.

**Uma definição de bloqueio.** Um achado só bloqueia com **local concreto, evidência citada, gatilho e consequência**. Se o revisor não diz o que quebra e como, o achado é só aviso. Crítica de design só bloqueia se for porta de mão única, uma escolha que não se desfaz; a reversível eles aceitam, porque refatorar depois também é fácil.

**PR Readiness, um veredito para 80+ checks.** O check consolida todas as ações de CI/CD e só fica verde quando **todo check esperado rodou e passou**. Num PR novo, "nada falhou" e "nada rodou ainda" parecem iguais. O `prepare-pr` lê esse veredito, puxa as falhas e os achados, corrige o que é real, responde com evidência o que não é e faz push de novo, até ficar verde. Humano e agente usam a mesma definição de pronto.

**Merge automático só no PR simples.** Cada PR recebe um nível. O simples é aprovado e mesclado sozinho; nos outros, a IA rascunha sugestões de review para o humano. O agente reescreve a descrição do PR a cada mudança, num template fixo, às vezes com diagrama, e um check de CI confere se a descrição bate com o código.

**Depois do merge.**
- Antes de cada release, testes agênticos: um agente instala e usa o app real nos fluxos principais.
- Segurança em camadas: compliance de hora em hora, varredura diária, um bot sempre ligado tentando furar as proteções e uma caixa para relatos externos.
- Refatoração em agenda fixa, para tirar arquivo grande, lógica duplicada e código morto.
- Checks em escala: bateram no limite do GitHub e passaram a rodar em grupos, os baratos primeiro; levaram o review para o AWS CodeCommit e parte dos testes para máquinas próprias.
- Processo de entrada: todo pedido é classificado antes de alguém construir. Simples vai direto, médio pede design de uma página, complexo passa pelo time todo.

## Os dois problemas que eles tiveram que vencer

**Over-engineering.** O revisor aponta um caso de borda, o agente cria um mecanismo; a próxima rodada aponta um caso de borda no mecanismo novo. Em cinco rodadas, um fix de dez linhas vira um subsistema. O freio:
- **Retrospectiva** no `prepare-pr` e no CI: depois de várias rodadas na mesma área (na figura, a 3ª), o loop olha a própria história e recomenda parar, reverter ou simplificar. O primeiro passo costuma ser tirar mecanismo.
- **Proporção:** o fix é a mudança direta que resolve o que a descrição do PR diz; o resto vira follow-up. A exceção é crash alcançável, falha de segurança ou perda de dado, que sempre se corrige.
- **Conductor:** um segundo agente lê a recomendação da retrospectiva e faz a primeira escolha. O humano só entra quando ele não decide.

**Segurança exagerada.** A IA, com um achado real, adiciona três camadas, uma flag e uma validação que nunca roda. Os casos: um sandbox apertado a cada rodada até barrar build e leitura de arquivo do projeto, e uma proteção contra um atacante que já está na máquina. A regra deles: **corrigir o problema que o usuário alcança, com a menor mudança.**

## Onde encaixa na fábrica

| Kiro | Fábrica hoje | Leitura |
|---|---|---|
| O juiz vem da `main`, o PR não escreve o próprio juiz | D7 (gates de Git fixado num SHA, fora do alcance do agente), D11, R9 | Converge. Reforça D7 |
| Revisores por papel e por família de modelo | R5 (juiz separado, sem saber o autor), R12 (não depender de um modelo) | Converge no princípio. Se o Genie Code permite escolher outra família de modelo para o juiz não está verificado |
| Bloqueio só com local, evidência, gatilho e consequência | D4 (saída em JSON pequeno validado), D6 (juiz simples, 1 rodada por run) | Adotado no handoff: D6, `schemas/juiz.json` e `prompts/juiz.md` |
| PR Readiness: tudo rodou e passou | D7: o Job B lê a saída de cada gate por `get-run-output` e refaz as checagens que decidem | Converge. Adotado no handoff: o Job B confere a lista de gates esperados (D7) |
| `prepare-pr` em loop até o verde | D6: o DAG não tem laço; rodada 2 ou 3 é um novo run, disparado por humano | Diverge, de propósito, na PoC |
| Merge automático do PR simples | R10 (sem automerge na PoC), R13 (PR com aprovação humana nomeada) | Diverge. É o estágio 4 deles, que veio depois de CI completo e teste ponta a ponta |
| Conductor decide antes do humano | R13 | Diverge. Na fábrica, a decisão de seguir é do humano |
| Retrospectiva e proporção contra over-engineering | D6 (máximo de 3 rodadas), R6 | Converge no limite de rodadas. A regra de proporção (fix direto, o resto vira follow-up) está no D5 e nos prompts do executor e do juiz |
| Severidade: bloqueio no PR, nit vira follow-up | Estação review | Adotado no handoff: achado é bloqueio ou aviso; avisos e follow-ups vão na descrição do PR |
| Testes agênticos antes do release e varreduras depois do merge | R1 (o loop fecha no monitoramento), R4 (prova no comportamento), degrau 2 | Converge. Para dados, o "app real" é a tabela em sandbox |
| Classificar o pedido antes de construir | R2 (triagem antes de codar), D5 e D13 (S/M/L/C e classe de risco) | Converge |

## Viés e limites

É o blog de quem vende o produto: o Kiro Crew é open source, e o post termina convidando a testar. Os números (1.000 PRs numa semana, 20% do tempo em infraestrutura, mais de 90% de cobertura, 80+ checks) são autodeclarados. O 1.000 vem do post anterior, que não está entre as fontes deste estudo. O time é pequeno, o projeto começou como paralelo, e o código é de aplicação, não de dados. Nada aqui roda no Databricks: o que se aproveita é o desenho (veredito único, bloqueio com evidência, juiz fora do alcance do PR, freio de rodadas), não as ferramentas.
