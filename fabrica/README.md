# fabrica · a fábrica agêntica de dados (v3)

Código da fábrica descrita no [handoff](../docs/fabrica-agentica/handoff-genie-code.md): os jobs que levam uma issue do Jira até um PR, com o Genie Code escrevendo e gates por código decidindo. A issue vem de uma tabela do Unity Catalog, mantida por uma extração do Jira; a API do Jira é a alternativa. O framework traz só código genérico. Quem adota roda tudo de um **clone privado**, com os valores reais em `ambiente/` (D15).

## Status

| Degrau | O que é | Aqui |
|---|---|---|
| 0 · Preparação | Identidades, segredos, tabelas, experimentos, linha de base | ✅ roteiro, SQL, kit de experimentos, job `fabrica-linha-base` |
| 1 · Triagem só leitura | Job A (entrada → triagem → gate_contrato) e Job B (grava `triagens` e `execucoes`, dispara issue nova) | ✅ notebooks, prompt, schema, views da issue, Job B no bundle, roteiro |
| 2, 3, 4, S | Detecção, redator e executor, entrega e medição, revisor em sombra | ⏳ só no handoff: dependem do resultado dos experimentos |

## Por onde começar

**Só quer ver o agente triar uma issue?** Siga o [primeiro teste](PRIMEIRO_TESTE.md): um caminho só, do zero ao primeiro run pago, com issues inventadas. A primeira etapa não precisa de infraestrutura.

Para implantar:

1. Leia o [roteiro](../docs/fabrica-agentica/roteiro.md): a ordem que descobre cedo se a fábrica funciona no seu workspace, e o que corrigir antes do primeiro job.
2. Leia o handoff (seções 3, 4 e 7) e o [degrau 0](degraus/0-preparacao.md).
3. Faça o clone privado (passo 0.2) e preencha `ambiente/` a partir de [`exemplos/ambiente/`](exemplos/ambiente/).
4. Rode o [kit de experimentos](experimentos/README.md).
5. Siga para o [degrau 1](degraus/1-triagem.md).

## O que tem aqui

```
fabrica/
├── PRIMEIRO_TESTE.md    # passo a passo do zero ao primeiro run pago
├── fabrica_core/        # núcleo em Python puro (só biblioteca padrão): contrato, sanitização,
│                        # issue por tabela, Jira, Git, Jobs API, prompts, triagem, entrada,
│                        # entrega, disparo, linha de base, evals
├── notebooks/           # notebooks do Job A (entrada, gate_contrato), do Job B (entrega) e da linha de base
├── schemas/             # contratos JSON das saídas do agente (triagem.json)
├── prompts/             # prompts das tarefas Genie Code; a `entrada` os monta a partir do commit (D9)
├── degraus/             # roteiro de implantação, passo a passo, com SQL e o JSON do Job A
├── experimentos/        # E1–E15: roteiro, notebooks, jobs de teste e consulta de custo
├── exemplos/            # modelo de ambiente/ e do CI do clone, e issues inventadas para o primeiro teste
├── resources/           # jobs do bundle (Job B e linha de base); o Job A fica fora, só UI
├── avalia.py            # na sua máquina: monta o prompt, confere a resposta e dá a nota da triagem
├── databricks.yml       # bundle: targets dev e fabrica
├── bundle_vars.py       # exporta BUNDLE_VAR_* de ambiente/variaveis.json
└── tests/               # unittest, com respostas de API gravadas
```

## Como o código chega ao job

- **Job A**, com Run as `<sp_agente>`: lê os notebooks por **Git remoto, fixado num SHA** do clone privado. O agente roda com o mesmo acesso do job e não consegue mudar esse commit (D7). Cada notebook põe `fabrica/` no `sys.path` (`notebooks/_caminho.py`) e importa o `fabrica_core`.
- **Prompt:** vem do mesmo commit. A `entrada` o monta com a issue e o schema e grava num task value; na UI fica só `{{tasks.entrada.values.prompt}}`. A resposta traz a versão do prompt, com hash, e o gate recusa a de outro commit.
- **Job B e linha de base**, com Run as `<sp_entrega>`: sobem pelo **bundle**, que leva `fabrica/` e `ambiente/` juntos (`sync.paths`). O target `fabrica` só recebe deploy do CI, a partir da `main` do clone.
- **Decisão em duas pontas:** o gate do Job A decide e sai com JSON. O Job B confere o job, o *Run as*, o commit e de onde veio cada gate, lê essa saída pela Jobs API e **refaz a checagem** antes de gravar.
- **Quando algo dá errado:** run adulterado para e avisa; tarefa que caiu volta para a fila, com limite; extração parada deixa o Job B vermelho. Os avisos vão para `bundle.aviso_email` (degrau 1, "Quando o Job B fica vermelho").

## Testes

```bash
cd fabrica
python3 -m unittest discover -s tests -t .
uv run --no-project --python 3.10 python -m unittest discover -s tests -t .   # versão mínima
```

Os testes não precisam de workspace, e cobrem três frentes:
- **o núcleo:** contra respostas gravadas de Jira, Git e Jobs API, e linhas de tabela como o Spark as devolve;
- **os notebooks:** se cada `modulo.funcao` do núcleo chamada neles existe; a `entrada`, o `gate_contrato` e a linha de base rodam inteiros, com Spark e `dbutils` de mentira;
- **os modelos de `ambiente/`:** se carregam depois de preenchidos.

A CI do framework ([`fabrica.yml`](../.github/workflows/fabrica.yml)) roda os testes em Python 3.10 e 3.12 e reprova se `ambiente/` estiver versionado. Essa última checagem só vale no framework: no clone, `ambiente/` é versionado de propósito.

## Regras

- **Valor real só em `ambiente/`, no clone privado.** No framework, todo host, catálogo, job, pessoa e ID é `<placeholder>`. O `.gitignore` ignora `ambiente/`, e no clone ele entra com `git add -f` uma vez.
- **O clone nunca faz push para o framework.** Melhoria genérica nasce no framework, por PR, e chega ao clone por merge de uma versão nova.
- **Mudou o que o Job A roda:** suba a versão (prompt no cabeçalho, núcleo em `fabrica_core/__init__.py`), aponte o Job A para o SHA novo e atualize `job_a.commit` (degrau 1, passo 1.3).
- **As colunas da view `issues` também são um contrato.** Mudou `fabrica_core/issues_tabela.py`: mude `degraus/sql/0_issues.sql` junto (um teste confere os nomes) e avise quem adota, que tem a view adaptada.
- **O cluster é um modelo só, em cinco arquivos** (`job_a.json`, os dois jobs de teste e os dois de `resources/`). Mudou um, mude todos: um teste compara.
- **Schema e gate são um contrato.** Mudou `schemas/triagem.json`: mude `fabrica_core/triagem.py`, o prompt e os testes juntos.
- **Mudou o prompt ou o schema da triagem: rode a nota de novo** (`avalia.py nota`, degrau 1, passo 1.0), no clone. A régua é fechada com o dono antes do primeiro resultado, nunca depois.
