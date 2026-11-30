-- PROPOSTA ADMINISTRATIVA PARA REVISÃO. NÃO EXECUTADA.
-- Executar somente após autorização e por uma conta administradora.
-- A conta ibd permanece como mantenedora/DEFINER; não deve ser a conta da aplicação.
-- Não contém senha e não cria usuário. A concessão a uma conta nova depende de aprovação.
CREATE ROLE 'tp2_aplicacao';
GRANT SELECT ON gestao_pesquisa.* TO 'tp2_aplicacao';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.CriarPesquisa TO 'tp2_aplicacao';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.RemoverParticipante TO 'tp2_aplicacao';

-- FKs, NOT NULL e PKs preservam as totalidades simples nestas tabelas.
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Professor TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Aluno TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Projeto TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Artigo TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Leitura TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Citacao TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.PalavraChave TO 'tp2_aplicacao';

-- Inserir pesquisa somente por CriarPesquisa. Apagar pesquisa remove seus vínculos.
GRANT DELETE ON gestao_pesquisa.Pesquisa TO 'tp2_aplicacao';
GRANT UPDATE(titulo, area, sub_area, data_inicio, status, id_projeto)
    ON gestao_pesquisa.Pesquisa TO 'tp2_aplicacao';
-- Acrescentar participantes é seguro; remover só por RemoverParticipante.
-- Não permitir mover participantes entre pesquisas nem trocar chaves por UPDATE.
GRANT INSERT ON gestao_pesquisa.Participa TO 'tp2_aplicacao';
GRANT UPDATE(papel, data_entrada) ON gestao_pesquisa.Participa TO 'tp2_aplicacao';

-- Após aprovar e criar uma conta sem outros privilégios, um administrador deverá:
-- GRANT 'tp2_aplicacao' TO '<conta_aprovada>'@'localhost';
-- SET DEFAULT ROLE 'tp2_aplicacao' TO '<conta_aprovada>'@'localhost';
-- Conferir SHOW GRANTS e quaisquer outras roles/permissões herdadas.
-- Validar com a conta nova: INSERT Pesquisa, DELETE Participa, UPDATE de suas
-- chaves, TRUNCATE, ALTER e DROP precisam ser recusados; CALL precisa funcionar.
-- Nunca aplicar REVOKE global a ibd: ela é também o DEFINER das rotinas.
