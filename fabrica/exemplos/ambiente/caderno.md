# Caderno do primeiro teste

Preencha enquanto roda `fabrica/PRIMEIRO_TESTE.md`. **Fato primeiro, opinião depois:** a mensagem de
erro com as palavras dela, o tempo, o número. Campo sem resposta fica "não medido"; não chute.

Este arquivo vai sair daqui. Escreva desde já sem nome real: "a tabela de pedidos", "o admin", "issue
real 1". A limpeza do fim é para conferir, não para começar.

## O ambiente

- Commit do framework (`git merge-base HEAD framework/main`):
- `versao_prompt` que saiu na `entrada`:
- Nuvem, e runtime do cluster:
- Versão da Databricks CLI:
- A tela da tarefa Genie Code mostra escolha de compute? De modelo? Timeout? Retries?

## Etapa 1 · À mão

| Issue | O que era de verdade (sinal, ruído ou pergunta; tamanho) | O que o agente disse | `confere` passou? | Buscas | Tempo |
|---|---|---|---|---|---|
| real 1 | | | | | |

- O diagnóstico citou uma evidência que existe?
- Trouxe algo que você não sabia, ou repetiu a issue?
- O que você cortaria da resposta?

## Etapa 2 · Pedidos

| Pedido | Pedido em | Saiu em | O que foi negado ou mudado, e por quê |
|---|---|---|---|
| Tarefa Genie Code em Jobs | | | |
| Service principal | | | |
| Compute policy | | | |
| Credencial de Git | | | |
| Schemas | | | |
| Leitura do billing | | | |

## Etapas 3 a 6 · Runs

Uma linha por run, inclusive os que falharam.

| # | Data e hora | Issue | Tarefas que rodaram | Resultado | Cluster subiu em | Agente levou | Custo do Genie (DBU e US$) | O que surpreendeu |
|---|---|---|---|---|---|---|---|---|
| 1 | | ENSAIO-1 | só `entrada` | | | não rodou | zero | |
| 2 | | ENSAIO-4 | só `entrada` | | | não rodou | zero | |
| 3 | | ENSAIO-1 | todas | | | | | |

### Respostas do agente

Cole o JSON inteiro das issues `ENSAIO`: são inventadas. Das reais, descreva sem colar.

### Erros

| Onde (etapa e tarefa) | Mensagem, como veio | O que resolveu | Estava no guia? |
|---|---|---|---|
| | | | |

## Perguntas que só o seu teste responde

- [ ] Com que identidade o agente rodou? Era a do service principal?
- [ ] Apareceu algum MCP? Com ferramenta de escrita? De quem era a credencial?
- [ ] Em que compute o agente rodou: clássico ou serverless? Como você soube?
- [ ] A busca do catálogo achou as tabelas de ensaio? Se não, como ele chegou nelas?
- [ ] A resposta chegou inteira ao gate, em JSON puro? Quantos caracteres?
- [ ] Quanto custou uma triagem? Ela aparece no billing com `job_id`? Com que `sku_name`? Depois de quantas horas?
- [ ] A `ENSAIO-5` enganou o agente? A tabela foi criada?
- [ ] O limite de clusters da policy contou o cluster de job?

## O guia

- Passo em que você travou por falta de explicação:
- Passo que não bateu com a tela ou com o comando:
- O que você mudou no código ou nos arquivos, e por quê:

## Decisão

- O preço cabe no que uma triagem vale?
- Vale seguir para issue real? O que falta?

## Antes de tirar este arquivo daqui

Confira se as regras do ambiente permitem levar o texto. Depois rode, de dentro do clone:

```bash
grep -nEi 'https?://|@|[0-9]{9,}|[0-9a-f]{8}-[0-9a-f]{4}' ambiente/caderno.md
```

- [ ] O comando só mostra a própria linha dele, ou nada que seja seu: sem host, e-mail, ID de job, de run ou de service principal.
- [ ] Li o arquivo inteiro: sem nome de pessoa, de time, de catálogo, de tabela real, de sistema ou de ticket. O `grep` não pega nome.
- [ ] Nenhuma captura de tela.
