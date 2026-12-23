# Degrau 0 · Preparação

Monta a fundação sobre a qual os degraus seguintes se apoiam: identidades, segredos, o clone privado com os valores do ambiente, as tabelas da fábrica, os experimentos e a linha de base. Nada aqui roda agente em issue real.

Os passos seguem a ordem em que dependem um do outro. Cada um diz quem faz:

- **Admin:** workspace ou conta.
- **Você:** CLI ou UI.
- **CI:** o pipeline do clone.

Os `<placeholder>` são os de `ambiente/variaveis.json`.

> **Confira no seu ambiente.** Os nomes de menu da UI e alguns comandos da CLI mudam entre versões. Quando um passo não bater, siga a documentação oficial e anote a diferença em `ambiente/decisoes.md`.

## Antes de começar: o que pedir

Estes itens dependem de outra pessoa e costumam demorar. Peça todos no primeiro dia:

| Pedir a | O quê | Passo |
|---|---|---|
| Admin do workspace | Genie Code ligado em Agent mode, com a tarefa **Genie Code** disponível em Jobs | E1 |
| Admin do workspace | 3 service principals, os papéis e os segredos OAuth deles | 0.4 |
| Admin do workspace | A compute policy só de job, com uso liberado para os SPs: sem ela, o Job A não sobe cluster | 0.4 |
| Admin do workspace | O que o agente ganharia sem ninguém dar: a policy Personal Compute, os grants do schema `default` do catálogo do workspace e os MCPs da Databricks | 0.4, 0.5 |
| Dono do `<catalogo_dev>` | 3 schemas, 1 Volume, 4 tabelas, 4 views e os grants | 0.3, 0.5 |
| Dono da extração do Jira | As issues em tabela, com o changelog e os comentários; `SELECT` nelas para quem cria a view | 0.3 |
| Admin da conta | Um orçamento com alerta para o gasto do Genie Code | 0.4 |
| Admin do Git | `<repo_fabrica>` privado e 2 tokens só leitura (`<repo_fabrica>` e `<repo_time>`) | 0.2, 0.6, 0.7 |
| Rede e account admin | Saída liberada só para o Git e o que o Databricks exige (e o Jira, se a fábrica usar a API dele); regra de entrada para o CI e para a rede de quem implanta | 0.1 |

**Token do Jira não está na lista.** No padrão, a issue vem de tabelas do Unity Catalog, que uma extração do Jira mantém, e a triagem sai em outra tabela: a fábrica não fala com o Jira. A API é a alternativa, no [passo 0.6](#06--segredos-admin).

Só GitHub e Bitbucket Cloud têm leitura de PR pronta (`fabrica_core/git_api.py`). Com outro provedor, a linha de base e o E12 param com uma mensagem que diz isso; o degrau 1 não depende deles.

## 0.1 · Decidir onde a fábrica roda (Admin)

A fábrica roda em **job cluster clássico**, por custo (D10). A exceção possível é a tarefa Genie Code: a documentação não diz em que compute ela roda em job, e o E1 mede.

O degrau 3 exige a saída de rede fechada. São duas travas, porque uma não cobre o compute da outra:

| Compute | Trava | Libera | Quem faz |
|---|---|---|---|
| Clássico | Firewall ou proxy de saída na rede do workspace, na sua nuvem ([AWS](https://docs.databricks.com/aws/en/security/network/classic/customer-managed-vpc#configure-a-firewall-and-outbound-access)) | Os endereços que o Databricks exige, o Git e o CI; o Jira, só com a API dele | Time de rede ou nuvem |
| Serverless | [Network policy](https://docs.databricks.com/aws/en/security/network/serverless-network-security/network-policies) de egress em modo restrito; exige o plano Enterprise | Nada; o Jira, só com a API dele | Account admin |

A policy continua necessária mesmo com os jobs em clássico: o agente pode rodar em serverless ou abrir uma sessão nele.

As duas travas valem para o workspace inteiro. Decida, com quem cuida delas, entre:

- um **workspace dedicado** à fábrica;
- **regras negociadas** para o workspace atual.

**Peça junto a regra de entrada.** No plano Enterprise, a API do workspace passa a recusar chamada de fora sem regra de rede: já vale em conta criada desde 17/12/2026 e chega às demais a partir de 15/03/2027. Vale para usuário e para service principal; só a UI escapa. Isso atinge:
- **a sua CLI**, que este roteiro usa a partir do passo 0.3;
- o CI do clone, que faz o deploy;
- a automação do Jira, se você a usar.

Enquanto as travas não existem, rode só experimento e issue de teste, sem dado sensível. O E9 mede as duas, e é pré-requisito do degrau 1.

Registre a decisão em `ambiente/decisoes.md`. Nesse mesmo passo, desligue a busca na web do Genie Code na página de Previews do workspace.

## 0.2 · Clone privado com `ambiente/` (Você)

O framework é público e só tem código genérico. Os valores reais ficam num clone privado, o `<repo_fabrica>`, numa versão fixada (D15).

```bash
git clone https://github.com/douglittig/genie-code-agent-spec.git <repo_fabrica>
cd <repo_fabrica>
git checkout <sha_do_framework>                       # o commit da main que você testou
git switch -c main-fabrica
git remote rename origin framework
git remote set-url --push framework NAO_FAZER_PUSH   # o clone nunca volta para o framework
git remote add origin <url_do_repo_privado>

cp -r fabrica/exemplos/ambiente ambiente
# Preencha o que já sabe de ambiente/variaveis.json. Os application IDs saem no passo 0.4, e o
# "job_a" fica vazio até o degrau 1 (passo 1.3). O passo 0.8 fecha e confere o arquivo.
git add -f ambiente/            # o .gitignore do framework ignora ambiente/; aqui ele é versionado
git commit -m "chore(ambiente): valores do ambiente"
git push -u origin main-fabrica:main
```

Proteja a `main` do `<repo_fabrica>`:
- exija revisão humana;
- não deixe nenhum SP aprovar nem mesclar.

O Job A lê os gates deste repo, então quem escreve na `main` decide o que o gate faz.

**Para atualizar o framework depois:**
1. `git fetch framework`.
2. Faça merge do SHA novo numa branch.
3. Abra PR.
4. Depois do merge, refaça o passo 1.3 (commit novo do Job A).

## 0.3 · Schemas, Volume, tabelas e issues (Admin)

Rode, num SQL warehouse ou notebook, com os `<placeholder>` trocados:

1. [`sql/0_objetos.sql`](sql/0_objetos.sql) cria os schemas `<schema_sandbox>`, `<schema_clones>` e `fabrica`, o Volume `patches` e desliga a predictive optimization nos dois primeiros (D8).
2. [`sql/0_tabelas.sql`](sql/0_tabelas.sql) cria `execucoes`, `linha_base`, `triagens` e `decisoes_triagem`, e duas views por onde o time compara a decisão dele com a da fábrica.
3. [`sql/0_issues.sql`](sql/0_issues.sql) cria as views `issues` e `issues_fabrica` por cima das tabelas da sua extração. **É um modelo:** troque o nome das colunas de origem. Rode as duas consultas do fim dele e só siga com `repetidas` = 0.

### O que a extração do Jira precisa trazer

| Precisa | Para quê | Se faltar |
|---|---|---|
| Chave, título, descrição, labels, status, criação e `accountId` de quem criou | Entrada e linha de base | A fábrica não roda |
| **Changelog inteiro da issue**, com `accountId` de quem mudou | Saber **quem pôs a label** e quando o status mudou | A entrada recusa toda issue; a linha de base perde Plan e Build |
| Comentários, com `accountId` do autor | O agente ler as respostas do time na issue | Só isso: a triagem roda sem eles |

- **Changelog, não SCD.** Guardar uma foto da issue a cada extração mostra que a label apareceu, mas não quem a pôs, e só vale da primeira foto em diante. O changelog da API do Jira tem o autor e traz o passado inteiro. É ele que impede uma pessoa qualquer de disparar o agente.
- **A identidade da extração fica só na extração.** Não a use como SP da fábrica: ela tem o token do Jira, que o agente passaria a alcançar.
- **Token pessoal e MCP pessoal não entram em job.** Servem para você usar o Genie Code na UI.
- **Ligue o aviso de falha no job da extração.** Se ela parar, a fábrica continua verde e sem issue nova.

### Pasta de trabalho

Crie também a `<pasta_trabalho>`, a pasta do workspace onde o agente escreve. A permissão sai depois que o `<sp_agente>` existir (0.4):

```bash
databricks workspace mkdirs <pasta_trabalho>
databricks workspace get-status <pasta_trabalho> -o json      # anote o object_id
databricks workspace update-permissions directories <object_id> --json '{"access_control_list": [
  {"service_principal_name": "<application_id_sp_agente>", "permission_level": "CAN_EDIT"}]}'
```

O `fabrica_core` e o `sdd_gates` só usam a biblioteca padrão, então o `<volume_deps>` do handoff só é preciso quando um gate ganhar dependência.

## 0.4 · Service principals (Admin)

```bash
databricks service-principals create --json '{"displayName": "fabrica-agente",  "active": true, "entitlements": [{"value": "workspace-access"}]}'   # <sp_agente>
databricks service-principals create --json '{"displayName": "fabrica-entrega", "active": true, "entitlements": [{"value": "workspace-access"}]}'   # <sp_entrega>
databricks service-principals create --json '{"displayName": "fabrica-ci",      "active": true, "entitlements": [{"value": "workspace-access"}]}'   # bundle.sp_deploy
# <sp_disparo> só se a automação do Jira for disparar (degrau 1, passo 1.9).
# <sp_preparo> no degrau 3; <sp_revisor> só se houver degrau S.
```

Anote o `applicationId` de cada um em `ambiente/variaveis.json`, nos lugares indicados, e em `ambiente/decisoes.md`.

- **Entitlements:** diga quais na criação. Sem dizer, a API dá ao SP [os que o grupo `users` tinha](https://docs.databricks.com/aws/en/security/auth/system-group-entitlements-migration), que você não escolheu. Confira o que veio com `databricks service-principals get <id> -o json`.
- **Run as:** o papel **Service principal: User** é exigido de quem põe o SP como *Run as*. Na UI, é a página do SP, aba de permissões. São dois casos:
  - você, que cria o Job A e os jobs de teste: em `<sp_agente>` e em `<sp_entrega>`;
  - o `fabrica-ci`, que faz o deploy do Job B e da linha de base: em `<sp_entrega>`.
- **Segredo do CI:** na página do `fabrica-ci`, gere o segredo OAuth que vai para o CI no passo 0.10, com os escopos `workspace`, `jobs` e `access-management` (o deploy grava a permissão dos jobs) e nível **Full access**. A UI não oferece mais `all-apis` desde 17/12/2026. Os três saem da [lista de escopos](https://docs.databricks.com/api/workspace/scopes); se o deploy acusar falta de outro, acrescente no segredo e no modelo do CI, e anote.
- **Prazo do segredo:** escolha o prazo ao gerar (até 1 ano) e anote a rotação em `ambiente/decisoes.md`. Sem prazo, ele vence em 14 dias em conta criada desde 17/12/2026, e nas demais a partir de 15/03/2027.
- **Teto de gasto:** o SP paga o Genie Code desde o primeiro uso, porque a franquia mensal é por usuário. Peça ao admin da conta um orçamento com alerta, filtrado pela tag `databricks-product: genie`. Cuidado com **Block usage** num limite compartilhado: ele bloqueia todo mundo daquele escopo, não só a fábrica. E a contagem atrasa: o orçamento avisa, não segura o gasto no centavo.
- **Quem opera:** crie um grupo com quem vai disparar os jobs à mão e ponha o nome dele em `bundle.grupo_operacao`. O deploy dá a ele permissão de rodar os jobs do target `fabrica`, e nada além disso. Não use `admins`.
- **Compute policy:** quem cria o job cluster é o *Run as* do job, e um SP só com `workspace-access` não pode. Sem policy, o run cai antes de começar, com `You are not authorized to create clusters`. Crie uma que sirva **só para job**, com a máquina fixa:
  ```bash
  databricks cluster-policies create --name fabrica-jobs --max-clusters-per-user <max_concurrent_runs × 2> --definition '{
    "cluster_type":   {"type": "fixed", "value": "job"},
    "node_type_id":   {"type": "fixed", "value": "<node_type_id>"},
    "is_single_node": {"type": "fixed", "value": true}}'
  databricks cluster-policies update-permissions <policy_id> --json '{"access_control_list": [
    {"service_principal_name": "<application_id_sp_agente>", "permission_level": "CAN_USE"},
    {"service_principal_name": "<application_id_do_sp_do_ci>", "permission_level": "CAN_USE"},
    {"service_principal_name": "<application_id_sp_entrega>", "permission_level": "CAN_USE"}]}'
  ```
  O `<sp_agente>` roda o Job A, o `<sp_entrega>` roda os do bundle, e o `fabrica-ci` os cria. Ponha o ID em `bundle.policy_id` e no `policy_id` dos JSON de job deste roteiro.
- **Genie Code:** só o `<sp_agente>` usa. Os outros SPs não recebem esse acesso.
- **Só a `fabrica-jobs`:** o `<sp_agente>` não recebe `allow-cluster-create` nem o uso de outra policy. Confira o campo `entitlements` e os grupos dele. **O que sobra de risco:** com a policy, o agente consegue criar um job dele e gastar cluster, só de job e só na máquina fixada. O limite de clusters por usuário segura a quantidade; a documentação não diz se ele conta cluster de job. Aceite por escrito em `ambiente/decisoes.md`, e confira no E7.
- **Personal Compute:** essa policy vem [liberada para todos os usuários da conta](https://docs.databricks.com/aws/en/admin/clusters/personal-compute) e deixa criar um cluster interativo. Não aparece em `entitlements`. Peça ao admin para restringi-la a um grupo que não tenha os SPs. A documentação não diz se ela alcança service principal: o E1 confere.
- **MCPs da Databricks:** a partir de meados de dezembro de 2026, uma policy da plataforma (`default_mcp_access`) [dá a todos os usuários da conta](https://docs.databricks.com/aws/en/release-notes/whats-coming) o uso dos MCPs que ela fornece. O admin tira cada um com a tag de sistema `system.block_default_access` = `mcp`. Faça isso antes do E1, que para se aparecer MCP com escrita.
- **Sem permissão em job:** o `<sp_agente>` não recebe permissão em job nenhum, nem no Job A.

## 0.5 · Grants (Admin)

Rode [`sql/0_grants.sql`](sql/0_grants.sql). Ele dá só o que a tabela de identidades do handoff (seção 3) permite. No schema `fabrica`, o `<sp_agente>` lê uma view só, a `issues_fabrica`: as issues que alguém marcou com a label. O `<grupo_time_piloto>` é quem vai gravar a decisão humana no degrau 1. A consulta `SHOW GRANTS` no fim confere: nenhum dos dois SPs pode ter `ALL PRIVILEGES` nem `MANAGE`.

**O arquivo não cobre o que vem de fábrica.** Em workspace com Unity Catalog habilitado automaticamente, todo usuário pode [criar tabela, volume e função no schema `default`](https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/#workspace-catalog) do catálogo do workspace. O fim do `0_grants.sql` mostra a quem esse acesso foi dado e traz o `REVOKE`. Ele tira o acesso de todo mundo, não só do agente: combine com quem usa o schema, ou aceite o risco por escrito em `ambiente/decisoes.md`.

## 0.6 · Segredos (Admin)

Cada scope tem um SP dono, com ACL só para ele. Os nomes das chaves são os de `segredos` em `variaveis.json`. No padrão, há um segredo só, o token de Git da linha de base:

```bash
databricks secrets create-scope <scope_entrega>
databricks secrets put-secret <scope_entrega> git-leitura-repo-time    # pede o valor; fica fora do histórico
databricks secrets put-acl <scope_entrega> <application_id_sp_entrega> READ
databricks secrets list-acls <scope_entrega>
```

O `<sp_agente>` não pode aparecer nesse ACL. Quem cria o scope fica com `MANAGE` nele. Tire esse acesso de quem não administra a fábrica.

### Alternativa: falar com a API do Jira

Pule esta parte se `jira.fonte` é `"tabela"` e `jira.comenta` é `false`, como vem no modelo. Ela vale em dois casos, que são independentes:

| Em `variaveis.json` | O que muda | Token |
|---|---|---|
| `jira.fonte`: `"api"` | O Job A e a linha de base leem a issue pela API | Leitura, no `<scope_leitura>`; a linha de base usa o de entrega |
| `jira.comenta`: `true` | O Job B também comenta a triagem na issue | Entrega, no `<scope_entrega>` |

Preencha também `jira.host`, `jira.usuario_leitura` e `jira.usuario_entrega`.

O token do Jira é de uma **conta técnica**, com acesso só ao projeto `<PROJ>`. O token não restringe projeto por si: quem restringe é a permissão da conta. Há dois tipos, e o tipo decide o `jira.host` de `variaveis.json`:

| Token | `jira.host` | Escopo |
|---|---|---|
| Com escopo (recomendado) | `https://api.atlassian.com/ex/jira/<cloudId>` | Leitura: `read:jira-work`. Entrega: também `write:jira-work` |
| Sem escopo | `https://<site>.atlassian.net` | Tudo o que a conta pode |

Os dois tokens usam o mesmo `jira.host`, então crie os dois do mesmo tipo. O `<cloudId>` está em `https://<site>.atlassian.net/_edge/tenant_info`. Confira cada token antes de guardar. O `curl` pede o token, que assim fica fora do histórico:

```bash
curl -sS -u '<e-mail da conta técnica>' '<jira.host>/rest/api/3/issue/<PROJ-1>?fields=summary'
```

```bash
# Leitura: token Jira só leitura. O agente alcança este token (risco aceito, seção 3).
databricks secrets create-scope <scope_leitura>
databricks secrets put-secret <scope_leitura> jira-leitura          # pede o valor; fica fora do histórico
databricks secrets put-acl <scope_leitura> <application_id_sp_agente> READ

databricks secrets list-acls <scope_leitura>

# Entrega: Jira que comenta. O scope já existe.
databricks secrets put-secret <scope_entrega> jira-entrega
```

## 0.7 · Credencial de Git do `<sp_agente>` (Admin)

O Job A lê os notebooks do `<repo_fabrica>` por Git remoto, com a credencial de Git do *Run as*. Essa credencial **só lê** o `<repo_fabrica>`, porque o agente a alcança.

1. No provedor de Git, crie um token só leitura do `<repo_fabrica>`.
2. Como admin do workspace, registre a credencial em nome do SP. O `<id_sp_agente>` é o `id` numérico que a criação devolveu, não o `applicationId`. O token entra sem aparecer na tela nem no histórico:
   ```bash
   read -rsp "Token: " T; echo
   printf %s "$T" | jq -Rs --argjson id <id_sp_agente> '{git_provider: "<provedor_cli>", git_username: "<usuario>", personal_access_token: ., principal_id: $id}' | databricks git-credentials create --json @/dev/stdin
   unset T
   databricks git-credentials list --principal-id <id_sp_agente>
   ```
   O `<provedor_cli>` é `gitHub` ou `bitbucketCloud`. Não é o `git.provedor` de `variaveis.json`, que se escreve `github` ou `bitbucket_cloud`. Medido com GitHub; com Bitbucket, confira no primeiro run.
3. Anote a rotação do token em `ambiente/decisoes.md`.

**Se a API recusar o `principal_id`,** registre a credencial como o próprio SP:

1. Gere um segredo OAuth do `<sp_agente>` na página do SP, com o escopo `workspace` e o menor prazo. Monte um perfil temporário em `~/.databrickscfg`. Sem a linha `scopes`, a CLI pede `all-apis` e o login falha:
   ```ini
   [<perfil_sp_agente>]
   host          = https://<workspace>
   client_id     = <application_id_sp_agente>
   client_secret = <segredo>
   auth_type     = oauth-m2m
   scopes        = workspace
   ```
2. Rode o comando do passo 2 acima com `-p <perfil_sp_agente>` e sem o `principal_id`.
3. Apague o segredo OAuth do SP e o perfil.

## 0.8 · Fechar `ambiente/` e criar os Git Folders (Você)

Com os IDs do passo 0.4 em mãos, termine `ambiente/variaveis.json` e confira. O comando recusa `<placeholder>` esquecido e variável do bundle vazia. O que ainda não tem valor, como o bloco `git` antes de escolher o `<repo_time>`, fica `""`:

```bash
python3 fabrica/bundle_vars.py
```

Leve para a `main` do `<repo_fabrica>` por PR. **O SHA desse merge é o que os jobs de teste fixam.** Um SHA anterior traz `ambiente/` incompleto, e os notebooks param. Só depois crie os Git Folders:

```bash
databricks workspace mkdirs /Workspace/<pasta>      # a pasta de cima precisa existir
databricks repos create <url_do_repo_fabrica> <provedor_cli> --path /Workspace/<pasta>/fabrica      # <git_folder_fabrica>
databricks repos create <url_do_repo_fabrica> <provedor_cli> --path /Workspace/<pasta>/sdd-gates    # <git_folder_sdd_gates>, D11
databricks repos update <repo_id> --branch main
# Leitura para os SPs que usam cada pasta:
databricks repos update-permissions <repo_id_fabrica> --json '{"access_control_list": [
  {"service_principal_name": "<application_id_sp_entrega>", "permission_level": "CAN_READ"}]}'
databricks repos update-permissions <repo_id_sdd_gates> --json '{"access_control_list": [
  {"service_principal_name": "<application_id_sp_agente>", "permission_level": "CAN_READ"}]}'
```

O Git Folder não se atualiza sozinho. Depois de cada merge na `main`, repita o `databricks repos update <repo_id> --branch main` nas duas pastas.

O Job A não usa o Git Folder: os notebooks, o prompt e o schema vêm do commit fixado. A pasta `fabrica` só serve aos jobs de teste do `<sp_entrega>`, e por isso o `<sp_agente>` não a lê.

## 0.9 · Experimentos (Você)

Siga o [kit de experimentos](../experimentos/README.md). No degrau 0, rode E1, E2, E3, E7, E8, E9, E10, E11 e E12. Registre cada um em `ambiente/experimentos.md`.

## 0.10 · CI e linha de base (Você, depois CI)

1. **Testes no clone:** `python3 -m unittest discover -s fabrica/tests -t fabrica`.
2. **Deploy em `dev`,** com a sua identidade e os schedules pausados. Serve para conferir o bundle; **não rode os jobs aqui**, porque a sua identidade não lê o `<scope_entrega>` nem escreve nas tabelas:
   ```bash
   cd fabrica
   vars="$(python3 bundle_vars.py)" && eval "$vars"
   databricks bundle validate -t dev     # confira Host e User: a CLI pode usar outro perfil seu
   databricks bundle deploy -t dev
   ```
   Na pasta do deploy, confira que `files/ambiente/variaveis.json` subiu.
3. **CI do clone:** copie o modelo de [`exemplos/ci/`](../exemplos/ci/) (GitHub Actions ou Bitbucket Pipelines), com o nome que está no cabeçalho dele. Guarde nos segredos do repositório o host e o OAuth M2M do `fabrica-ci`. O modelo escreve o perfil da CLI com os escopos do passo 0.4; mudou o segredo, mude lá também. Daí em diante, o target `fabrica` só sobe pelo CI, a partir da `main`.
4. **Primeiro run no target `fabrica`:** depois do deploy pelo CI, alguém do `grupo_operacao` dispara `fabrica-linha-base` pela UI (**Run now**). Confira as linhas de `<catalogo_dev>.fabrica.linha_base`.
5. **Ligar a linha de base:** ela sobe **pausada**, porque sem o bloco `git` preenchido falharia toda semana. Com o item 4 conferido, mude `bundle.linha_base_pause_status` para `UNPAUSED`, por PR. Ela passa a rodar às segundas, às 6h.
6. **Teste o aviso de falha.** Os jobs mandam e-mail para `bundle.aviso_email` quando um run falha. Dispare o `fabrica-entrega` uma vez agora: ele falha com "job_a.id vazio", porque o Job A não existe. Se o e-mail não chegar, ninguém vai saber quando a fábrica parar.

O Job B (`fabrica-entrega`) sobe nesse mesmo deploy, **pausado**: o Job A ainda não existe. Ele é ligado no degrau 1, passo 1.8.

**O que entra na conta:** os PRs **mesclados** nos últimos `janela_dias` (90) e as issues que eles citam, criadas quando for. A issue que ainda não terminou não aparece: se o time tem muitas paradas, conte-as à parte. Antes de usar os números, olhe na saída do run:
- `fracao_pr_sem_chave`: o que ficou fora do ponta a ponta. Quanto maior, menos o número fala do time todo.
- `issues_nao_achadas`: chaves citadas em PR que não estão na view `issues`. Muitas, a extração não traz as issues antigas.
- `issues_com_historico_cortado`: nessas, o início da construção pode estar errado.
- `plan_itens`, `build_itens` e os outros: quantos itens cada mediana resume.

A saída do run traz também `fracao_reverts`, a fração de PRs que desfazem outro. É o ponto de partida da meta de qualidade. Só conta o revert feito pelo botão do GitHub ou do Bitbucket; o que o time desfaz à mão fica de fora, e isso vai anotado junto.

A linha de base mede Plan, Build, Review e o ponta a ponta. Para cada etapa que ela não lê, anote em `ambiente/decisoes.md` de onde vem o número e quem o mede:

| Etapa | Fonte |
|---|---|
| Design | Requisito aprovado → spec aprovada, se o time tiver esse marco |
| CI | Histórico do CI |
| Release | Deploy do bundle |
| Maintain | Incidentes e `system.lakeflow` |

## 0.11 · Donos, classes e evals (Admin e time)

- Preencha os donos em `ambiente/decisoes.md`.
- Um engenheiro sênior e o dono do controle escrevem `ambiente/classes.json` (D13), a partir de mudanças recentes, com a justificativa.
- O dono do controle e o tech lead escrevem `ambiente/aprovadores.json` (D14).
- O tech lead escreve `ambiente/REVIEW.md`.
- Monte o eval set da triagem em `ambiente/evals/triagem/`, com 10 issues encerradas e a decisão de duas pessoas (degrau 1, passo 1.0). Dá para fazer antes de tudo isto: não depende de infraestrutura.
- Guarde em `ambiente/evals/` os incidentes, reverts e bugs que passaram no review, cada um confirmado por quem conhece o código. São os casos do degrau 3, que ainda não tem quem os execute.

## Se der erro

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `placeholder não preenchido em …` | Valor do modelo esquecido em `ambiente/`, ou o SHA do job é anterior ao preenchimento | Preencha, mescle e fixe o SHA novo |
| `não achei a raiz do clone` ou `ambiente/` não encontrado | `ambiente/` fora do commit (faltou `git add -f`) ou do deploy | `git ls-files ambiente` no clone; no bundle, confira `sync.include` |
| `'spark.databricks.cluster.profile' is not allowed when choosing an access mode` | Cópia antiga do JSON do job, com o perfil `singleNode` no `spark_conf` | Use o `new_cluster` atual do framework: `kind` e `is_single_node`, sem `spark_conf` |
| O cluster é recusado por causa do modo de acesso | O workspace ou a policy não aceita um nó só com `USER_ISOLATION` | Troque nos cinco arquivos por `"data_security_mode": "SINGLE_USER"` e `"single_user_name": "<application ID do Run as>"` e anote. Nesse modo, [ler uma view](https://docs.databricks.com/aws/en/compute/dedicated-limitations) pede `SELECT` nas tabelas de origem (runtime até 15.3) ou workspace com serverless: prefira gravar `issues` e `issues_fabrica` como **tabelas**, com as mesmas colunas, no fim da extração |
| `REPOSITORY_CHECKOUT_FAILED` | A credencial de Git do *Run as* não lê o repo, venceu, ou o Git caiu. No GitHub, o app da Databricks só vê os repos liberados na instalação dele | Libere o repo no app ou refaça a credencial (passo 0.7). O Job B trata o run como queda, e a issue volta para a fila |
| `STOCKOUT` ou máquina indisponível ao subir o cluster | A nuvem está sem essa máquina na região | Troque a máquina em `bundle.node_type_id` e nos JSON de job, ou ligue os *flexible node types* no workspace |
| `QUOTA_EXCEEDED` ao subir o cluster | Os runs ao mesmo tempo passam da cota de núcleos da nuvem | Diminua `max_concurrent_runs` do Job A, ou peça mais cota (degrau 1, passo 1.2) |
| `exceeds the limit of 10000 characters` | Uma tarefa cita um task value maior que o limite de uma referência, que a documentação não traz | O framework atual já corta a issue para o prompt caber. Se você mudou o prompt, rode os testes do clone |
| `You are not authorized to create clusters` | O *Run as* do job não tem uso da compute policy, ou o `new_cluster` está sem `policy_id` | Os dois, no passo 0.4. Nunca `allow-cluster-create` para o `<sp_agente>` |
| `The job's run-as identity doesn't have Can run permission on this Genie Code task` | A tarefa Genie Code é um objeto de quem a criou, com permissão própria, separada da do job | Dê "Can run" ao `<sp_agente>` (degrau 1, passo 1.4) |
| `CERTIFICATE_VERIFY_FAILED` | Proxy da rede que inspeciona TLS | Instale o certificado da rede no cluster por init script |
| Tempo esgotado ao chamar Jira ou Git | Firewall, ou saída só por proxy | Libere o host. Com proxy, defina `HTTPS_PROXY` e `NO_PROXY` (com o host do workspace) em `spark_env_vars` do cluster |
| `faltam as colunas …` ou `precisa ser ARRAY` | A view `issues` não segue o contrato | Ajuste a view pelo [`sql/0_issues.sql`](sql/0_issues.sql); os nomes e os tipos da direita não mudam |
| O login OAuth falha com erro de escopo (`invalid_scope`) | A CLI pediu `all-apis`, e o segredo é restrito | Perfil com a linha `scopes` (passo 0.7) |
| Funcionava e o OAuth passou a recusar | Segredo vencido: sem prazo escolhido, dura 14 dias | Gere outro com prazo e anote a rotação |
| Jira responde 401 ou 404 com token certo | `jira.host` do outro tipo de token, ou conta sem acesso ao projeto | Refaça o `curl` do passo 0.6 |

## Aceite

- [ ] E1, E2, E3, E7, E8, E9, E10, E11, E12 e E15 registrados em `ambiente/experimentos.md`, com evidência.
- [ ] Nenhuma condição de parada aberta.
- [ ] O aviso de falha chegou em `bundle.aviso_email` (passo 0.10).
- [ ] As consultas de conferência do `0_issues.sql`: nenhuma issue repetida, e `historico_completo` verdadeiro nas issues com a label.
- [ ] CI do clone rodando os testes em todo PR e fazendo o deploy do target `fabrica` depois do merge.
- [ ] `fabrica-linha-base` rodou no target `fabrica`.
- [ ] Em `ambiente/decisoes.md`: a etapa que mais espera e o dono dela.
- [ ] Em `ambiente/decisoes.md`: a meta de velocidade (issue criada → PR mesclado, com o alvo da mediana e a fração de PR sem chave).
- [ ] Em `ambiente/decisoes.md`: a meta de qualidade (merge sem arrependimento em 30 dias), com a fração de reverts de hoje.
- [ ] Em `ambiente/decisoes.md`: a ordem dos degraus (D12).

Próximo: [degrau 1](1-triagem.md).
