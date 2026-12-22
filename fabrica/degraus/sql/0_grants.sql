-- Degrau 0, passo 0.5 · Grants dos service principals (handoff, seção 3). Roda o admin.
-- Principal = application ID do SP, entre crases. Nada além disto, fora o que a plataforma dá a
-- todo usuário: veja o fim do arquivo.

-- <sp_agente>: escreve só no sandbox; lê clones e metadado de produção.
GRANT USE CATALOG ON CATALOG <catalogo_dev> TO `<application_id_sp_agente>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA <catalogo_dev>.<schema_sandbox> TO `<application_id_sp_agente>`;
GRANT READ VOLUME, WRITE VOLUME ON VOLUME <catalogo_dev>.<schema_sandbox>.patches TO `<application_id_sp_agente>`;
GRANT USE SCHEMA, SELECT ON SCHEMA <catalogo_dev>.<schema_clones> TO `<application_id_sp_agente>`;
GRANT BROWSE ON CATALOG <catalogo_prod> TO `<application_id_sp_agente>`;
-- A issue por tabela: SELECT só nesta view. Nunca no schema `fabrica` inteiro, nem em `issues`.
-- Com `jira.fonte` = "api", pule estas duas linhas.
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.fabrica TO `<application_id_sp_agente>`;
GRANT SELECT ON TABLE <catalogo_dev>.fabrica.issues_fabrica TO `<application_id_sp_agente>`;

-- <sp_entrega>: lê o Volume de patches, escreve só nas tabelas da fábrica.
GRANT USE CATALOG ON CATALOG <catalogo_dev> TO `<application_id_sp_entrega>`;
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.<schema_sandbox> TO `<application_id_sp_entrega>`;
GRANT READ VOLUME ON VOLUME <catalogo_dev>.<schema_sandbox>.patches TO `<application_id_sp_entrega>`;
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.fabrica TO `<application_id_sp_entrega>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.execucoes TO `<application_id_sp_entrega>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.linha_base TO `<application_id_sp_entrega>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.triagens TO `<application_id_sp_entrega>`;
-- Com `jira.fonte` = "api", pule esta linha.
GRANT SELECT ON TABLE <catalogo_dev>.fabrica.issues TO `<application_id_sp_entrega>`;

-- Time-piloto: grava a decisão dele e lê a comparação. Sem SELECT em `triagens`.
GRANT USE CATALOG ON CATALOG <catalogo_dev> TO `<grupo_time_piloto>`;
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.fabrica TO `<grupo_time_piloto>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.decisoes_triagem TO `<grupo_time_piloto>`;
GRANT SELECT ON TABLE <catalogo_dev>.fabrica.triagem_a_decidir TO `<grupo_time_piloto>`;
GRANT SELECT ON TABLE <catalogo_dev>.fabrica.triagem_comparada TO `<grupo_time_piloto>`;

-- Custo (E4) e, no degrau 4, as faixas: leitura de system.*, só se o admin liberar.
-- GRANT USE CATALOG ON CATALOG system TO `<application_id_sp_entrega>`;
-- GRANT USE SCHEMA, SELECT ON SCHEMA system.billing TO `<application_id_sp_entrega>`;
-- GRANT USE SCHEMA, SELECT ON SCHEMA system.lakeflow TO `<application_id_sp_entrega>`;

-- Conferência: nenhum dos dois pode ter ALL PRIVILEGES nem MANAGE em lugar nenhum.
SHOW GRANTS `<application_id_sp_agente>` ON CATALOG <catalogo_dev>;
SHOW GRANTS `<application_id_sp_agente>` ON SCHEMA <catalogo_dev>.<schema_sandbox>;
SHOW GRANTS `<application_id_sp_agente>` ON SCHEMA <catalogo_dev>.fabrica;      -- só USE SCHEMA
SHOW GRANTS `<application_id_sp_entrega>` ON SCHEMA <catalogo_dev>.fabrica;

-- O que ninguém deu, mas o agente tem. Com o Unity Catalog habilitado automaticamente, todo usuário
-- do workspace ganha USE CATALOG no catálogo do workspace e CREATE TABLE, VOLUME, MODEL, FUNCTION e
-- MATERIALIZED VIEW no schema `default` dele. Veja a quem foi dado (coluna Principal) e tire. O REVOKE
-- vale para TODO MUNDO que usa o schema: combine antes. O E1 (parte 2) confere pelo lado do agente.
SHOW GRANTS ON SCHEMA <catalogo_do_workspace>.default;
-- REVOKE CREATE TABLE, CREATE VOLUME, CREATE MODEL, CREATE FUNCTION, CREATE MATERIALIZED VIEW
--   ON SCHEMA <catalogo_do_workspace>.default FROM `<principal que apareceu>`;
