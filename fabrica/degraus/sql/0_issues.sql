-- Degrau 0, passo 0.3 · A issue por tabela (`jira.fonte` = "tabela"). Roda quem é dono das tabelas
-- em que a extração do Jira grava, ou quem tem SELECT nelas: a view lê com o acesso do dono dela,
-- e os SPs da fábrica só recebem SELECT na view (0_grants.sql).
--
-- É um MODELO. Mude o lado esquerdo de cada AS para as suas colunas; o nome, a ordem e o tipo do
-- lado direito são o contrato (fabrica_core/issues_tabela.py) e não mudam. Uma linha por issue.
--
-- O que cada coluna precisa ser:
--   issue_id            a chave da issue (PROJ-123), não o número interno
--   descricao, texto    texto simples ou o JSON (ADF) que a API devolve; os dois funcionam
--   labels              ARRAY. Se a extração guarda texto: split(labels, ' ')
--   *_id de pessoa      accountId do Jira, o mesmo de `jira.autores_permitidos`; nem nome nem e-mail
--   historico           mudanças de status e de labels, com `de` e `para` como o Jira grava (em
--                       labels, a lista inteira separada por espaço)
--   historico_completo  true só se `historico` traz TODO o changelog da issue até a última
--                       atualização dela. Com false, a linha de base ainda mede o tempo de cada
--                       status, mas a fábrica recusa a issue: sem saber quem pôs a label, qualquer
--                       pessoa dispararia o agente.
--
-- De onde tirar o histórico: do changelog da API do Jira (GET /rest/api/3/issue/{chave}/changelog,
-- todas as páginas). Ele é retroativo e diz quem mudou. Fotografia periódica da issue (SCD) serve
-- para o status daqui em diante, mas não diz quem pôs a label: nesse caso, historico_completo = false.

CREATE OR REPLACE VIEW <catalogo_dev>.fabrica.issues
  COMMENT 'Fábrica: todas as issues do projeto, uma linha por issue. Só o Job B e a linha de base leem.' AS
WITH h AS (
  SELECT <chave_da_issue> AS issue_id,
         collect_list(named_struct(
           'quando',   CAST(<data_da_mudanca> AS TIMESTAMP),
           'autor_id', CAST(<account_id_de_quem_mudou> AS STRING),
           'campo',    CAST(<campo> AS STRING),
           'de',       CAST(<valor_anterior> AS STRING),
           'para',     CAST(<valor_novo> AS STRING))) AS historico
  FROM <tabela_do_changelog>
  WHERE <campo> IN ('status', 'labels')
  GROUP BY 1
),
c AS (
  SELECT <chave_da_issue> AS issue_id,
         collect_list(named_struct(
           'id',         CAST(<id_do_comentario> AS STRING),
           'autor_id',   CAST(<account_id_do_autor> AS STRING),
           'autor_nome', CAST(<nome_do_autor> AS STRING),
           'texto',      CAST(<texto_do_comentario> AS STRING),
           'criado_em',  CAST(<data_do_comentario> AS TIMESTAMP))) AS comentarios
  FROM <tabela_de_comentarios>
  GROUP BY 1
)
SELECT CAST(i.<chave_da_issue> AS STRING)          AS issue_id,
       CAST(i.<titulo> AS STRING)                  AS titulo,
       CAST(i.<descricao> AS STRING)               AS descricao,
       CAST(i.<labels> AS ARRAY<STRING>)           AS labels,
       CAST(i.<status> AS STRING)                  AS status,
       CAST(i.<data_de_criacao> AS TIMESTAMP)      AS criada_em,
       CAST(i.<account_id_de_quem_criou> AS STRING) AS criador_id,
       h.historico                                 AS historico,
       -- O changelog foi lido depois da última atualização da issue? Se a extração traz os dois na
       -- mesma chamada, troque por: true.
       coalesce(i.<changelog_lido_em> >= i.<data_de_atualizacao>, false) AS historico_completo,
       c.comentarios                               AS comentarios
FROM <tabela_de_issues> i
LEFT JOIN h ON h.issue_id = i.<chave_da_issue>
LEFT JOIN c ON c.issue_id = i.<chave_da_issue>;

-- A única que o agente lê: só as issues que alguém marcou para a fábrica. A label é a mesma de
-- `jira.label_fabrica`.
CREATE OR REPLACE VIEW <catalogo_dev>.fabrica.issues_fabrica
  COMMENT 'Fábrica: só as issues com a label da fábrica. É a única que o agente lê.' AS
SELECT * FROM <catalogo_dev>.fabrica.issues WHERE array_contains(labels, 'fabrica');

-- Conferência. Tem de dar: repetidas = 0, e sem_autor = 0 nas issues que a fábrica vai atender.
SELECT count(*) AS issues, count(*) - count(DISTINCT issue_id) AS repetidas,
       count_if(NOT historico_completo) AS sem_autor, max(criada_em) AS mais_nova
FROM <catalogo_dev>.fabrica.issues;
SELECT issue_id, labels, historico_completo, historico FROM <catalogo_dev>.fabrica.issues_fabrica LIMIT 20;
