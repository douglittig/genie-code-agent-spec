-- Degrau 0, passo 0.3 · Objetos do Unity Catalog. Roda o admin (ou o dono de <catalogo_dev>).
-- Troque os <placeholder> pelos valores de ambiente/variaveis.json.

CREATE SCHEMA IF NOT EXISTS <catalogo_dev>.<schema_sandbox>
  COMMENT 'Fábrica: onde o agente escreve. Nada aqui é dado de produção.';
CREATE SCHEMA IF NOT EXISTS <catalogo_dev>.<schema_clones>
  COMMENT 'Fábrica: clones de tabelas sem PII, escritos só pelo <sp_preparo>; o agente só lê.';
CREATE SCHEMA IF NOT EXISTS <catalogo_dev>.fabrica
  COMMENT 'Fábrica: execucoes e linha_base, escritas só pelo <sp_entrega>.';

CREATE VOLUME IF NOT EXISTS <catalogo_dev>.<schema_sandbox>.patches
  COMMENT 'Patches e arquivos que o agente deixa para o Job B (D2).';

-- D8: VACUUM em clone de tabela gerenciada pode apagar arquivos da origem, e a predictive
-- optimization roda VACUUM sozinha. Desligar nos dois schemas e conferir com DESCRIBE.
ALTER SCHEMA <catalogo_dev>.<schema_sandbox> DISABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA <catalogo_dev>.<schema_clones> DISABLE PREDICTIVE OPTIMIZATION;
DESCRIBE SCHEMA EXTENDED <catalogo_dev>.<schema_sandbox>;
DESCRIBE SCHEMA EXTENDED <catalogo_dev>.<schema_clones>;
