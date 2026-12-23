---
name: "MAPA — Fábrica agêntica de dados"
description: "Estudo da fábrica agêntica de dados (ideia #29): guia de convergências das fontes primárias, que falam em fábrica de software, e esboço aplicado ao Databricks"
tipo: mapa
updated_at: 2026-12-22
---

# Fábrica agêntica de dados

Trilha de estudo da ideia #29 do banco de ideias, o desafio de estudo para 2027. As fontes falam em fábrica de software; a nossa é de dados, e o nome segue isso. As fontes primárias (texto integral de terceiros) ficam em [assets/documentation/fabrica-agentica/](../../assets/documentation/fabrica-agentica/), cópia local fora do git (`.gitignore`).

**Por onde começar:** para ver o agente triar uma issue, o [primeiro teste](../../fabrica/PRIMEIRO_TESTE.md), passo a passo. Para implantar, o [roteiro](roteiro.md) diz a ordem, quando parar e o que estudar antes de cada etapa.

**Qual vale:** para o desenho e as decisões, o handoff. A visão executiva, o board executivo e o PDF dele foram alinhados ao handoff em 22/12. O esboço é de antes de 21/12 e ainda mostra só S e M seguindo pela fábrica. A decisão atual é que todos os tamanhos seguem, com paradas humanas por fase (handoff, seção 3.1, D5 e D14 a D16).

| Arquivo | Para quê |
|---|---|
| [roteiro.md](roteiro.md) | Implantação em etapas, com o que faz seguir ou parar; plano de estudos com um exercício por módulo; lições da revisão e como passá-las ao time |
| [revisao-2026-12-22.md](revisao-2026-12-22.md) | Problemas achados na fábrica, nos gates e nas skills antes da implantação, com evidência e correção, e as melhorias sugeridas |
| [guia-convergencias.md](guia-convergencias.md) | As 13 convergências entre Factory (com Dex Horthy, hoje na Factory), Warp, GitHub, OpenAI e Anthropic, com as divergências e o viés das fontes |
| [board-fabrica-agentica-fundamentos.excalidraw](board-fabrica-agentica-fundamentos.excalidraw) · [PDF](board-fabrica-agentica-fundamentos.pdf) | Board de estudo só com a teoria: definição, mapa e detalhe das 13 convergências, divergências e viés. O PDF tem uma página por seção do board, para ler sem abrir o Excalidraw |
| [visao-executiva.md](visao-executiva.md) | Uma página para liderança técnica: tese, 5 princípios, arquitetura no Databricks, maturidade das peças, linha de base e PoC em degraus, riscos, métricas, construir × comprar e próximo passo |
| [board-fabrica-agentica-executivo.excalidraw](board-fabrica-agentica-executivo.excalidraw) · [PDF](board-fabrica-agentica-executivo.pdf) | A visão executiva em board (18/12; alinhada ao handoff em 22/12): pré-requisitos, SDD e as 8 estações. O PDF tem uma página por seção do board, para ler sem abrir o Excalidraw |
| [handoff-genie-code.md](handoff-genie-code.md) | Guia para construir a fábrica num workspace Databricks com Genie Code CLI e UI: regras R1–R13, decisões D1–D16, os quatro tamanhos com suas fases e paradas humanas, um service principal por papel, experimentos E1–E15 com condição de parada, linha de base por etapa, degraus 0–4 e S (revisor em sombra) com aceite, três fases (à mão, sombra, automatizado) e matriz de 30 dias, schemas, prompts-modelo, segurança. O código nasce neste repo, em `fabrica/`, e roda de um clone privado com os valores reais em `ambiente/` (D15) |
| [esboco-databricks.md](esboco-databricks.md) | O esboço v2 da fábrica no Databricks, revisado pelo guia: peças, fluxo, score de risco, PoC em degraus e riscos a testar |
| [sdlc-ai-native-por-onde-comecar.md](sdlc-ai-native-por-onde-comecar.md) | Síntese do artigo da Anthropic de 17/12, par do *AI-native SDLC playbook*: pré-requisitos, meta de velocidade × qualidade, 3 classes de risco, achar o gargalo, piloto em modo sombra, matriz de 30 dias, e o encaixe de cada ponto na fábrica |
| [kiro-fabrica-estavel-1000-prs.md](kiro-fabrica-estavel-1000-prs.md) | Síntese do post do Kiro Crew (26/10): confiança vinda de teste, os 5 estágios do review, veredito único PR Readiness, revisores por papel e por família de modelo, definição de bloqueio, loop `prepare-pr`, freio de over-engineering e checagens depois do merge, com o que converge e o que diverge da fábrica |
