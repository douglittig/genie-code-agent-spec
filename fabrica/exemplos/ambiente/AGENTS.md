# Fábrica agêntica de dados · instruções deste ambiente

O Genie Code lê sozinho o `AGENTS.md` da raiz, que é o do framework. Comece a sessão pedindo para
ler este também.

Leia `docs/fabrica-agentica/handoff-genie-code.md` antes de qualquer tarefa. As regras R1–R13, as
decisões D1–D16 e as regras de segurança da seção 10 valem sempre. O passo a passo de implantação
está em `fabrica/README.md` e em `fabrica/degraus/`.

## Ao trabalhar neste repo
- Ambiente: <catalogo_dev>.<schema_sandbox> e target `dev` do bundle. Nada fora disso.
- Antes de dizer que algo funciona, rode e mostre a saída (testes, gate, run do job).
- Mudou fabrica/ ou skill: a mudança nasce no framework, não neste clone; aqui só se atualiza a versão.
- Prompt de tarefa Genie Code: edite em fabrica/prompts/, suba a versão no cabeçalho e avise que
  precisa ser colado na UI do Job A.
- Mudou fabrica/: avise que o Job A precisa apontar para o novo commit (SHA) e que
  `job_a.commit` de `ambiente/variaveis.json` muda num PR seguinte (degrau 1, passo 1.3).
- Resultado de experimento vai para ambiente/experimentos.md com data e evidência.
- ambiente/classes.json, ambiente/aprovadores.json e ambiente/REVIEW.md: só com ok do dono.
- Valor real (host, catálogo, job, pessoa) só em ambiente/. Nunca faça push deste clone para o framework.
- Push, merge, deploy fora do `dev`, grant e escrita em produção: só com ok explícito.

## Comandos
- Testes da fábrica: `python3 -m unittest discover -s fabrica/tests -t fabrica`
- Deploy em dev: `cd fabrica && databricks bundle deploy -t dev`
- Jobs agendados (linha de base, Job B): target `fabrica`, deploy só pelo CI a partir da `main`
- Disparo manual do Job A: `databricks jobs run-now --json '{"job_id": <job_a_id>, "job_parameters": {"issue_id": "<PROJ-1>", "fase": "triagem"}}'`
- Parar a fábrica: `fabrica/degraus/1-triagem.md`, seção "Como parar a fábrica"
- Gates do SDD: `PYTHONPATH=<git_folder_sdd_gates>/gates python3 -m sdd_gates <gate>`
