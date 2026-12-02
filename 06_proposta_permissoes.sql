
CREATE ROLE 'tp2_aplicacao';
GRANT SELECT ON gestao_pesquisa.* TO 'tp2_aplicacao';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.CriarPesquisa TO 'tp2_aplicacao';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.RemoverParticipante TO 'tp2_aplicacao';


GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Professor TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Aluno TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Projeto TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Artigo TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Leitura TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Citacao TO 'tp2_aplicacao';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.PalavraChave TO 'tp2_aplicacao';

GRANT DELETE ON gestao_pesquisa.Pesquisa TO 'tp2_aplicacao';
GRANT UPDATE(titulo, area, sub_area, data_inicio, status, id_projeto)
    ON gestao_pesquisa.Pesquisa TO 'tp2_aplicacao';

GRANT INSERT ON gestao_pesquisa.Participa TO 'tp2_aplicacao';
GRANT UPDATE(papel, data_entrada) ON gestao_pesquisa.Participa TO 'tp2_aplicacao';


