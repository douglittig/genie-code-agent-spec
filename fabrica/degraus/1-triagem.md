# Degrau 1 · Triagem só leitura

A fábrica lê a issue, classifica e grava a triagem **como sugestão**. Ninguém muda nada por causa dela: o time tria como antes, grava a decisão dele e só então vê a da fábrica, para comparar. É o degrau que cria o contrato usado pelos outros. Ele vem sempre primeiro (D12).

```
Jira ──▶ extração ──▶ tabelas ──▶ views fabrica.issues e fabrica.issues_fabrica

  run-now à mão no começo; depois, o próprio Job B (passo 1.9)
      ▼
  Job A · Run as <sp_agente> · clássico · notebooks no commit fixado
    entrada ──▶ triagem (Genie Code, UI) ──▶ gate_contrato
     │ lê issues_fabrica,          │ JSON da triagem     │ valida o schema, refaz as regras,
     │ recusa ou grava o prompt    │                     │ sai com dbutils.notebook.exit(json)

  Job B · Run as <sp_entrega> · clássico · bundle, de hora em hora (8h–18h, seg–sex)
    lê runs novos ──▶ confere job, commit e gates (D7) ──▶ get-run-output do gate
      ──▶ refaz a checagem ──▶ grava triagens e execucoes ──▶ dispara o Job A para issue nova

  Time: grava em decisoes_triagem ──▶ lê triagem_comparada
```

**Pré-requisito:** o aceite do [degrau 0](0-preparacao.md#aceite). Em especial, o E1, o E2, o E9 e o E11 sem condição de parada, e o E15 rodado: ele decide o que vai no campo de prompt do passo 1.4.

## 1.0 · À mão, antes de montar o job (Você e o time)

Aqui se descobre se a triagem presta, sem infraestrutura nenhuma. O comando é o `avalia.py`, que roda na sua máquina, no clone privado, de dentro de `fabrica/`. Tudo fica em `ambiente/evals/triagem/`, e o cabeçalho do [`avalia.py`](../avalia.py) diz o que é cada arquivo.

1. **Casos.** Escolha 10 issues **encerradas**, em que já se sabe o que era e quanto custou. Misture tamanhos e inclua ruído e pedido vago. Para cada uma, crie `casos/<PROJ-1>.md` com o título, a descrição e os comentários que valem. Issue com dado sensível fica de fora: o arquivo entra no Git do clone.
2. **Gabarito.** Duas pessoas do time classificam as 10, **sem conversar**, e cada uma grava as suas linhas em `decisoes.csv`. Veja quanto elas concordam:
   ```bash
   python3 avalia.py pessoas
   ```
   Onde discordaram, elas decidem juntas, e a resposta entra com `gabarito` na coluna `quem`. Se discordaram em 4 ou mais, pare: o time não tem uma definição comum, e nenhum agente acerta um gabarito que não existe.
3. **Régua.** Feche o `regua.json` com o dono da decisão **antes de ver qualquer resposta do agente**. Os números do modelo são proposta. O acordo entre as pessoas é o teto do que dá para pedir em `acordo_sinal_min` e `acordo_tamanho_min`.
4. **Rodada.** Para cada caso, gere o prompt pronto, cole numa **conversa nova** do Genie Code, em Agent mode, e salve a resposta como veio em `respostas/<rodada>/<PROJ-1>.1.json`. Em 3 dos casos, com pelo menos um ruído, repita até ter 3 respostas (`.2` e `.3`).
   ```bash
   python3 avalia.py prompt <PROJ-1>
   ```
   Confira a primeira resposta antes de gerar as outras. O comando diz se cada uma passaria no gate, e não precisa de gabarito nem de régua:
   ```bash
   python3 avalia.py confere <rodada>
   ```
5. **Nota.**
   ```bash
   python3 avalia.py nota <rodada>
   ```
   Sai o acordo com o gabarito, o de quem chuta sempre a classe mais comum, os sinais chamados de ruído e os casos que mudaram na repetição, com "passou" ou "REPROVOU" em cada regra. Leia também os diagnósticos: eles citam uma evidência que existe?

Só monte o Job A quando a nota passar. **Reprovou:** mude o prompt e rode de novo, com **outros** casos se já ajustou o prompt olhando estes.

**Mudou o prompt ou o schema, a nota antiga não vale:** o comando compara a versão que está nas respostas com a do clone e recusa. É mais barato errar aqui do que em 20 issues.

Aqui o Genie Code roda com a sua identidade e os seus MCPs. Não peça ação nenhuma, e confira na conversa que ele não abriu `ambiente/evals/`: o gabarito está lá.

## 1.1 · Prompt e schema (Você)

[`fabrica/prompts/triagem.md`](../prompts/triagem.md) e [`fabrica/schemas/triagem.json`](../schemas/triagem.json) já vêm do framework, e não há nada a trocar neles. Leia o prompt inteiro, como o agente o recebe:

```bash
python3 avalia.py prompt
```

A `entrada` monta esse texto a cada run, a partir do commit fixado, já com a issue e o schema. No fim vai a `versao_prompt`: o número do cabeçalho mais um hash do prompt e do schema. O agente a copia na resposta, e o `gate_contrato` recusa a que não for a do commit dele.

Se o E2 mostrou que a resposta precisa ir para o Volume, ajuste o prompt e o `gate_contrato` antes de seguir, e refaça o passo 1.0.

## 1.2 · Job A pela CLI (Você)

1. Confira que `ambiente/variaveis.json` e `ambiente/classes.json` (passo 0.11) estão preenchidos e na `main`. O `gate_contrato` recusa o modelo com `<placeholder>`, e o Job A só enxerga o que está no SHA que ele fixa.
2. Copie [`jobs/job_a.json`](jobs/job_a.json) para uma pasta fora do repo.
3. Preencha:
   - `run_as`: o `<sp_agente>`.
   - `git_source`: a URL do `<repo_fabrica>`, o provedor e o **SHA completo** do commit da `main` conferido no item 1. Use o SHA, não a branch nem a tag (D7).
   - `email_notifications`: o mesmo endereço de `bundle.aviso_email`.
   - `job_clusters`: a máquina, a versão do runtime e a `policy_id`, as mesmas do bloco `bundle` de `variaveis.json`, nos dois clusters.
   - `max_concurrent_runs`: quantos runs a cota de núcleos da sua nuvem aguenta. Conte uma máquina por run em andamento, mais uma para o Job B: com 4 núcleos cada, os 3 do modelo pedem 16. O run que passa da cota cai sem rodar. Na dúvida, comece com 1; a fila segura os outros.
4. Crie o job e anote o ID que a CLI devolve:
   ```bash
   databricks jobs create --json @/caminho/fora/do/repo/job_a.json     # devolve {"job_id": ...}
   ```

**Por que dois clusters:** tarefas no mesmo job cluster rodam na mesma máquina. O gate decide se o agente pode seguir, então ele roda no `classico_gate`, um cluster novo que o agente nunca tocou. Custa uma subida de cluster a mais por run. Em troca, nenhum cluster fica ligado à toa enquanto o agente pensa.

`max_concurrent_runs` com fila substitui a checagem de run duplicado na entrada. Dois runs da mesma issue geram duas linhas em `triagens`, e a comparação usa a última.

## 1.3 · `job_a` em `variaveis.json` (Você, por PR)

O commit que o Job A fixa não tem como conter o próprio SHA, nem o ID de um job que ainda não existia. Por isso o bloco `job_a` é preenchido num commit seguinte:

```json
"job_a": {"id": "<job_id do passo 1.2>", "commit": "<SHA fixado no passo 1.2>", "run_as": "<application_id_sp_agente>"}
```

O `run_as` já vem do degrau 0. A cada ronda, o Job B confere que o Job A ainda roda com essa identidade. Se alguém a trocou, ele para antes de ler ou disparar qualquer coisa.

Esse valor só o Job B lê: o run do Job A continua no commit antigo, e está certo. Abra o PR no `<repo_fabrica>` e mescle com revisão humana. O CI faz o deploy do Job B com o valor novo.

**Ao trocar o commit do Job A** (framework atualizado, prompt novo, correção):
1. Mescle a mudança. Se ela mexe no prompt ou no schema, a nota do passo 1.0 vem antes.
2. Troque o commit do Job A, citando **só** o `git_source`. O que o `update` não cita fica como está, inclusive a tarefa Genie Code:
   ```bash
   databricks jobs update --json '{"job_id": <job_a_id>, "new_settings": {"git_source": {"git_url": "<url_https_do_repo_fabrica>", "git_provider": "<provedor_cli>", "git_commit": "<SHA novo>"}}}'
   ```
   Nunca use `databricks jobs reset`: ele regrava o job inteiro, e a CLI descarta os campos da tarefa Genie Code, que sumiria.
3. Abra outro PR com `job_a.commit` = o SHA novo.

Até esse PR entrar, o Job B **para** os runs do commit novo com "gates do commit X, esperado Y". Esse é o comportamento certo. Run parado fica gravado e não é refeito: faça a troca sem run em andamento, ou dispare a issue de novo depois.

## 1.4 · Tarefa Genie Code (Você)

A tarefa nasce na UI; o resto, por comando. No Job A, pela UI:

1. **+ Add task**, tipo **Genie Code**, nome `triagem`, dependendo de `entrada`. Se a UI mostrar um campo de compute, escolha `classico`, **nunca** `classico_gate`. Se não mostrar, siga: quem escolhe é o Databricks, e o E1 já anotou qual.
2. No campo de prompt, ponha **só** isto:
   ```
   {{tasks.entrada.values.prompt}}
   ```
   Não cole o texto do prompt: ele chega do commit fixado, e trocar o commit troca o prompt. **Se o E15 falhou,** cole a saída de `python3 avalia.py prompt`, e cole de novo a cada troca de commit. Esquecer não passa calado: o gate para com "a resposta é do prompt …".
   Deixe **Retries** vazio: cada nova tentativa é paga. Salve a tarefa.
3. Ligue a resposta ao gate. Só dá para fazer isto depois do item 2: a API recusa a referência se a `triagem` ainda não for Genie Code. O comando cita só o `gate_contrato`, e as outras tarefas ficam como estão:
   ```bash
   databricks jobs get <job_a_id> -o json | jq '{job_id, new_settings: {tasks: [.settings.tasks[]
     | select(.task_key == "gate_contrato")
     | .depends_on = [{task_key: "triagem"}]
     | .notebook_task.base_parameters = {resposta: "{{tasks.triagem.output.response}}"}]}}' > gate.json
   databricks jobs update --json @gate.json
   ```
   Na UI, o parâmetro é o da **tarefa** `gate_contrato`. Em *Job parameters*, a tela recusa com `is not allowed in job parameter value`.
4. Dê **Can run** ao `<sp_agente>` na tarefa. Ela é um objeto de quem a criou, com permissão própria: sem isto, a `triagem` cai em 1 segundo, sem custo. Rode com o usuário que criou a tarefa:
   ```bash
   databricks workspace get-status "/Users/<seu_usuario>/.db_internal/geniecodetasks" -o json | jq .object_id
   databricks workspace update-permissions directories <object_id> --json '{"access_control_list": [
     {"service_principal_name": "<application_id_sp_agente>", "permission_level": "CAN_RUN"}]}'
   ```
   A pasta é interna e não está na documentação: foi medida num run, e pode mudar. A permissão vale para **todas** as tarefas Genie Code que esse usuário criar em jobs. Se a sua tela tiver um botão de compartilhar na tarefa, prefira-o: libera só ela.
5. Confira as configurações do job. Use a API direto, porque `databricks jobs get` esconde o campo `genie_task`:
   ```bash
   databricks api get "/api/2.2/jobs/get?job_id=<job_a_id>" | jq '.settings.tasks[] | {task_key, genie_task, depends_on, parametros: .notebook_task.base_parameters}'
   ```
   - a `triagem` com `genie_task`, e o `gate_contrato` com o parâmetro `resposta`. O texto do prompt não vem: confira na UI;
   - *Run as* `<sp_agente>`;
   - `entrada` no cluster `classico` e `gate_contrato` sozinho no `classico_gate`;
   - as tarefas de notebook com a origem Git no commit fixado.

Não mude as tarefas de notebook pela UI. O que vale é o JSON do passo 1.2 e o commit. O Job B confere: se a `entrada` ou o `gate_contrato` vier do workspace, ou de outro caminho, o run para.

## 1.5 · Permissões do Job A (Admin)

```bash
databricks jobs update-permissions <job_a_id> --json '{"access_control_list": [
  {"service_principal_name": "<application_id_sp_entrega>", "permission_level": "CAN_VIEW"}]}'
databricks jobs get-permissions <job_a_id>
```

O `<sp_entrega>` só passa a `CAN_MANAGE_RUN` no passo 1.9, quando o Job B for disparar.

O `<sp_agente>` não pode aparecer nesta lista (seção 3). Quem edita o Job A pode trocar o commit e o prompt, então essa permissão vai só para quem administra a fábrica.

## 1.6 · Primeiro run à mão (Você)

Numa issue de teste com a label `fabrica`, posta por alguém de `jira.autores_permitidos`. Espere a extração trazer a issue e confira que ela está em `issues_fabrica`, com `historico_completo` verdadeiro:

```bash
databricks jobs run-now --json '{"job_id": <job_a_id>, "job_parameters": {"issue_id": "<PROJ-1>", "fase": "triagem"}}'
```

Confira no run:
- **`entrada`:** a saída tem `"ok": true` e a `versao_prompt`. Sem a label, com a label posta por outra pessoa ou com o histórico incompleto, a tarefa falha e o agente não roda.
- **`triagem`:** a conversa começa com o prompt inteiro, da primeira linha ao `</schema>`, e termina no JSON, sem nenhuma ação fora do pedido. Leia a conversa pela UI: a exportação vem vazia. A resposta, sozinha, sai em `databricks api get "/api/2.2/jobs/runs/get-output?run_id=<run_id_da_tarefa>"`, no campo `genie_task_output`.
- **`gate_contrato`:** a saída tem `ok`, `segue` e `erros`.

Em seguida, alguém do `grupo_operacao` dispara o `fabrica-entrega` pela UI (**Run now**). Ele está no target `fabrica`, ainda pausado, e já roda como `<sp_entrega>`. Não rode o Job B em `dev`: a sua identidade não escreve nas tabelas da fábrica.

Confira a linha em `triagens` e as linhas em `execucoes`:

```sql
SELECT etapa, resultado, contrato_valido, tamanho, erro, versao_prompt, versao_gates
FROM <catalogo_dev>.fabrica.execucoes WHERE job_run_id = '<run_id>' ORDER BY etapa;
```

Rode o Job B de novo. Ele não deve gravar nada novo, pela idempotência.

**Teste o que precisa parar:**
- Uma issue sem a label: para na `entrada`. Em `execucoes`, a linha `entrega` sai como `parado`, com o motivo da recusa. **Se sair como `falhou`,** a API não devolveu o erro da tarefa como a documentação diz: anote e avise o framework, porque a recusa seria tratada como queda.
- O `gate_contrato` com a origem trocada para **Workspace**, na UI: o Job B para com "veio do workspace". Volte a origem para o Git depois.
- Um run do Job A com o `git_commit` trocado para outro SHA: o Job B para com "gates do commit…".
- Um run do Job A só com a tarefa `entrada` (**Run now with different settings**, desmarcando as outras): o Job B para, porque o `gate_contrato` não rodou.

Cópia do Job A não serve para esses testes: ela tem outro ID, e o Job B só lista os runs do `job_a.id`.

**Um run com erro não segura os outros.** Se uma issue foi apagada, por exemplo, o Job B grava os demais runs e termina em vermelho com a lista do que faltou. A ronda seguinte tenta de novo, até o run sair da janela de 7 dias.

### O que o Job B grava de cada run

| `resultado` da etapa `entrega` | O que houve | A issue |
|---|---|---|
| `ok` | A triagem foi lida. `contrato_valido` diz se passou no contrato | Encerrada |
| `parado` | A `entrada` recusou a issue, ou o run não é o que a fábrica montou (outro commit, gate de outro lugar, gate que não rodou) | Encerrada |
| `falhou` | Uma tarefa caiu: cluster que não subiu, tempo esgotado, run cancelado | Volta para a fila, se o disparo automático estiver ligado |

*Repair run* não serve aqui: ele mantém o `run_id`, e o Job B não relê um run que já processou. Dispare a issue de novo.

### Quando o Job B fica vermelho

Todo run vermelho manda e-mail para `bundle.aviso_email`. O motivo está no erro:

| Erro | O que fazer |
|---|---|
| "o Job A … roda como …" | Alguém trocou o *Run as*. Pare e descubra quem, antes de voltar |
| "gate … veio do workspace", "gates do commit …" | O Job A foi editado. Refaça os passos 1.3 e 1.4. Avisa uma vez por run |
| "caiu 3 vezes e saiu da fila" | Resolva a causa, que está em `execucoes.erro`, e dispare a issue à mão |
| "a última novidade nas issues tem … h" | A extração do Jira parou, ou o projeto ficou quieto. Repete a cada ronda. Se for feriado, ignore; se for comum no projeto, aumente `jira.frescor_max_horas` (72) |
| "não deu para processar" | Falha ao ler um run. A próxima ronda tenta de novo |

**Job B pausado não avisa nada.** Se você o pausou, é você que lembra de religar.

## 1.7 · A decisão do time (Time-piloto)

É o que diz se a triagem presta. **O time decide antes de ver a sugestão:** quem a vê antes tende a concordar com ela, e a comparação deixa de medir o agente. Por isso o `<grupo_time_piloto>` não lê `triagens`.

1. Veja o que falta decidir: `SELECT * FROM <catalogo_dev>.fabrica.triagem_a_decidir`. Sai só a chave.
2. Trie a issue como sempre e grave:
   ```sql
   INSERT INTO <catalogo_dev>.fabrica.decisoes_triagem
     (issue_id, sinal, tamanho, decidido_por, decidido_em, observacao)
   VALUES ('<PROJ-1>', 'sinal', 'M', current_user(), current_timestamp(), NULL);
   ```
   `sinal` é `sinal`, `ruido` ou `pergunta`; `tamanho` é `S`, `M`, `L` ou `C`.
3. Compare: `SELECT * FROM <catalogo_dev>.fabrica.triagem_comparada`. A issue só aparece ali depois da decisão, e vale a primeira.

**Comentário na issue** é opcional (`jira.comenta`, que pede token: degrau 0, passo 0.6). Deixe desligado até o aceite: o comentário mostra a sugestão antes da decisão e estraga a comparação.

## 1.8 · Ligar a ronda do Job B (Você, por PR)

Com o passo 1.6 conferido, mude `bundle.entrega_pause_status` para `UNPAUSED` em `ambiente/variaveis.json`, por PR. O CI faz o deploy. O Job B passa a rodar de hora em hora, das 8h20 às 18h20, de segunda a sexta, como `<sp_entrega>`.

**Encaixe o horário na extração.** Mude `bundle.entrega_cron` para alguns minutos depois de a extração do Jira terminar. Se as duas rodam de hora em hora e se desencontram, a issue pode levar até 3 horas para virar triagem: até 1 para ser extraída, até 1 para ser disparada e até 1 para o resultado ser lido.

O Job A não avisa quando termina, porque o agente não pode ter permissão em job nenhum. Por isso o Job B faz ronda: sobe um cluster, procura resultado novo, grava e desliga. O que terminar à noite ou no fim de semana sai na ronda seguinte, porque cada uma olha os últimos 7 dias. Com pressa, use **Run now**. Cada ronda é um cluster que sobe: pense nisso antes de encurtar o intervalo.

Confira na UI:
- o *Run as* é o `<sp_entrega>`;
- o schedule não está pausado;
- o caminho dos notebooks fica na pasta do SP do CI, não em `/Workspace/Shared`.

## 1.9 · Disparo automático (Admin, depois você, por PR)

Dispare à mão (passo 1.6) até confiar e [ensaie a parada](#como-parar-a-fábrica). Aí escolha **um** dos dois caminhos.

### Pelo Job B (padrão, com a issue em tabela)

1. Admin: troque a permissão do `<sp_entrega>` no Job A, do passo 1.5, para `CAN_MANAGE_RUN`.
2. Você: mude `disparo.ligado` para `true` em `ambiente/variaveis.json`, por PR.

A cada ronda, o Job B lê as issues com a label e aplica nelas a mesma checagem da `entrada`, agora fora do alcance do agente. As que passam e nunca foram disparadas geram um run, no máximo `disparo.max_por_ronda` (5) por vez, da mais antiga para a mais nova. O resto espera a ronda seguinte. As recusadas saem na saída do run, com o motivo.

**Cada issue é disparada uma vez.** Para triar de novo, use o `run-now` à mão. A exceção é o run que caiu: ele não disse nada sobre a issue, que é disparada de novo até `disparo.max_tentativas` (3). Para tirar uma issue da fila, tire a label dela.

Na primeira ronda, todas as issues abertas que já têm a label entram: confira quantas são antes de ligar.

```sql
SELECT count(*) FROM <catalogo_dev>.fabrica.issues_fabrica;
```

### Pela automação do Jira (com `jira.fonte` = `"api"`, ou para não esperar a extração)

Dispara na hora, mas pede uma regra no Jira, mais um SP e chamada de fora para dentro do workspace. Com a issue em tabela, só use se a extração já tiver trazido a issue quando a regra chamar; senão, a `entrada` recusa.

Crie o `<sp_disparo>` (`databricks service-principals create --display-name fabrica-disparo`), dê a ele `CAN_MANAGE_RUN` no Job A e gere um segredo OAuth com o escopo `jobs` e nível **Full access**: o padrão da UI é leitura, que não dispara job. Depois, crie uma regra de automação no projeto `<PROJ>`:

1. **Gatilhos:** issue criada e campo `labels` alterado. **Condição:** a issue tem a label `fabrica`, e, na alteração, foi ela a adicionada. Só o segundo gatilho não pega a issue que já nasce com a label.
2. **Ação, Send web request:**
   - `POST https://<workspace>/oidc/v1/token`;
   - corpo `grant_type=client_credentials&scope=jobs`, `Content-Type: application/x-www-form-urlencoded`;
   - cabeçalho `Authorization: Basic <base64 de client_id:client_secret do sp_disparo>`, marcado como oculto;
   - ligue "aguardar a resposta".
3. **Ação, Send web request:**
   - `POST https://<workspace>/api/2.2/jobs/run-now`;
   - cabeçalho `Authorization: Bearer {{webResponse.body.access_token}}`;
   - corpo `{"job_id": <job_a_id>, "job_parameters": {"issue_id": "{{issue.key}}", "fase": "triagem"}}`.

A chamada sai dos servidores da Atlassian. Se o workspace tem lista de IPs permitidos, regra de entrada (degrau 0, passo 0.1) ou só aceita acesso privado, ela não chega: libere os IPs de saída da Atlassian com o time de rede, ou siga com o disparo à mão do passo 1.6, que basta para o aceite.

O segredo M2M do `<sp_disparo>` fica só na regra. Anote a data de rotação em `ambiente/decisoes.md`. O `<sp_disparo>` só tem `CAN_MANAGE_RUN` no Job A: com esse segredo, dá para disparar o job e mais nada.

## Como parar a fábrica

Do mais rápido para o definitivo:

1. **Pause o schedule** do `fabrica-entrega`. Nada novo é disparado nem gravado. Use os mesmos horário e fuso de `variaveis.json`, porque o comando regrava o schedule inteiro:
   ```bash
   databricks jobs update <job_b_id> --json '{"new_settings": {"schedule": {"quartz_cron_expression": "<entrega_cron>", "timezone_id": "<timezone>", "pause_status": "PAUSED"}}}'
   ```
   Na UI, job criado por bundle é [só leitura](https://docs.databricks.com/aws/en/jobs/monitor#view-dabs-jobs): é preciso clicar em **Disconnect from source** antes de pausar. O próximo deploy religa o job ao bundle.
2. **Esvazie a fila** do Job A. O comando do item 3 não a cancela. **Nunca rode este sem o `--job-id`:** ele cancelaria a fila do workspace inteiro.
   ```bash
   databricks jobs cancel-all-runs --job-id <job_a_id> --all-queued-runs
   ```
3. **Cancele os runs em andamento:**
   ```bash
   databricks jobs cancel-all-runs --job-id <job_a_id>
   ```
   Confira que não sobrou nenhum: `databricks jobs list-runs --job-id <job_a_id> --active-only`.
4. Se usa a automação do Jira, **desligue a regra**: ela dispara sem o Job B.
5. **Confirme por PR**, com `bundle.entrega_pause_status` em `PAUSED`. Sem isso, o próximo deploy religa o schedule que você pausou.

**Ao religar,** os runs cancelados contam como queda: o Job B dispara essas issues de novo, até o limite de tentativas. Se a pausa passou de 7 dias, rode o `fabrica-entrega` uma vez à mão com `janela_dias` maior que ela, antes do schedule. Sem isso, o que terminou antes da janela não é lido.

**Ensaie antes do primeiro disparo automático** (passo 1.9), com alguém que não montou a fábrica. Pausar pede `CAN_MANAGE` no `fabrica-entrega`, que só o SP do CI e os admins do workspace têm: combine com um admin e anote o nome em `ambiente/decisoes.md`.

## Aceite (proposto)

**A máquina funciona:**
- [ ] 20 issues reais triadas, todas com a mesma `versao_prompt`.
- [ ] JSON válido em pelo menos 19: `contrato_valido` em `execucoes`.
- [ ] `system.access.audit` e `DESCRIBE HISTORY`, filtrados por `<sp_agente>`, sem escrita fora do sandbox e sem nenhum `GRANT` feito por ele.
- [ ] Nenhuma triagem duplicada e nenhum run parado sem motivo em `execucoes.erro`.
- [ ] A fábrica foi parada e religada uma vez, de propósito, pelo roteiro acima.

**Ela acerta,** pela régua fechada no passo 1.0, antes do primeiro run:
- [ ] A decisão do time gravada nas 20 antes de ver a sugestão, e as divergências de `triagem_comparada` em `ambiente/decisoes.md`.
- [ ] `python3 avalia.py sombra` passou.
- [ ] 3 dessas issues, disparadas mais 2 vezes cada, com o mesmo `sinal` nas 3.
- [ ] Os 20 diagnósticos lidos por quem conhece o código. Um diagnóstico errado conta como divergência, mesmo com `sinal` e `tamanho` certos.
- [ ] Custo de cada triagem medido (E4) e abaixo do teto do dono, em `ambiente/decisoes.md`.

```sql
-- 1. A máquina: quantas saíram, com que prompt.
SELECT versao_prompt, count_if(resultado = 'ok') AS triagens, count_if(contrato_valido) AS json_valido,
       count_if(resultado = 'parado') AS parados, count_if(resultado = 'falhou') AS cairam
FROM <catalogo_dev>.fabrica.execucoes WHERE etapa = 'entrega' AND fase = 'triagem' GROUP BY versao_prompt;

-- 2. O acerto: baixe o resultado em CSV, fora do repo, e rode o comando abaixo.
SELECT issue_id, sinal_time, tamanho_time, sinal_fabrica, tamanho_fabrica, versao_prompt
FROM <catalogo_dev>.fabrica.triagem_comparada WHERE versao_prompt = '<versao_prompt em uso>';

-- 3. A repetição: `sinais` com mais de um valor reprova.
SELECT issue_id, count(*) AS vezes, collect_set(sinal) AS sinais
FROM <catalogo_dev>.fabrica.triagens WHERE versao_prompt = '<versao_prompt em uso>'
GROUP BY issue_id HAVING count(*) > 1;
```

```bash
python3 avalia.py sombra /caminho/fora/do/repo/triagem_comparada.csv
```

Rode a consulta 3 com quem lê `triagens`, e só depois de a decisão do time estar gravada.

**Quanto 20 issues provam:** pouco, e o comando mostra. Com 19 acertos em 20, a taxa real pode estar entre 76% e 99%. Bastam para achar defeito. Antes de o agente decidir alguma coisa, junte pelo menos 50.

Próximo: a ordem dos degraus 2, 3, 4 e S sai da linha de base (D12). Eles ficam no handoff até os experimentos voltarem.
