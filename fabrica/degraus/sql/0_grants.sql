-- Degrau 0, passo 0.5 · Grants dos service principals (handoff, seção 3). Roda o admin.
-- Principal = application ID do SP, entre crases. Nada além disto: o que não está aqui o SP não tem.

-- <sp_agente>: escreve só no sandbox; lê clones e metadado de produção.
GRANT USE CATALOG ON CATALOG <catalogo_dev> TO `<application_id_sp_agente>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA <catalogo_dev>.<schema_sandbox> TO `<application_id_sp_agente>`;
GRANT READ VOLUME, WRITE VOLUME ON VOLUME <catalogo_dev>.<schema_sandbox>.patches TO `<application_id_sp_agente>`;
GRANT USE SCHEMA, SELECT ON SCHEMA <catalogo_dev>.<schema_clones> TO `<application_id_sp_agente>`;
GRANT BROWSE ON CATALOG <catalogo_prod> TO `<application_id_sp_agente>`;

-- <sp_entrega>: lê o Volume de patches, escreve só nas tabelas da fábrica.
GRANT USE CATALOG ON CATALOG <catalogo_dev> TO `<application_id_sp_entrega>`;
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.<schema_sandbox> TO `<application_id_sp_entrega>`;
GRANT READ VOLUME ON VOLUME <catalogo_dev>.<schema_sandbox>.patches TO `<application_id_sp_entrega>`;
GRANT USE SCHEMA ON SCHEMA <catalogo_dev>.fabrica TO `<application_id_sp_entrega>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.execucoes TO `<application_id_sp_entrega>`;
GRANT SELECT, MODIFY ON TABLE <catalogo_dev>.fabrica.linha_base TO `<application_id_sp_entrega>`;

-- Custo (E4) e, no degrau 4, as faixas: leitura de system.*, só se o admin liberar.
-- GRANT USE CATALOG ON CATALOG system TO `<application_id_sp_entrega>`;
-- GRANT USE SCHEMA, SELECT ON SCHEMA system.billing TO `<application_id_sp_entrega>`;
-- GRANT USE SCHEMA, SELECT ON SCHEMA system.lakeflow TO `<application_id_sp_entrega>`;

-- Conferência: nenhum dos dois pode ter ALL PRIVILEGES nem MANAGE em lugar nenhum.
SHOW GRANTS `<application_id_sp_agente>` ON CATALOG <catalogo_dev>;
SHOW GRANTS `<application_id_sp_agente>` ON SCHEMA <catalogo_dev>.<schema_sandbox>;
SHOW GRANTS `<application_id_sp_entrega>` ON SCHEMA <catalogo_dev>.fabrica;
