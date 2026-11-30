-- Executar somente após autorização explícita. Não altera ibd.
-- A senha aleatória retornada por CREATE USER deve ficar apenas em memória.
-- O executor não registra esse resultado e não grava credenciais.
CREATE DATABASE gestao_pesquisa_testes_tp2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'tp2_operacional'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
GRANT SELECT ON gestao_pesquisa.* TO 'tp2_operacional'@'localhost';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.CriarPesquisa TO 'tp2_operacional'@'localhost';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa.RemoverParticipante TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Professor TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Aluno TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Projeto TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Artigo TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Leitura TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.Citacao TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa.PalavraChave TO 'tp2_operacional'@'localhost';
GRANT DELETE ON gestao_pesquisa.Pesquisa TO 'tp2_operacional'@'localhost';
GRANT UPDATE(titulo,area,sub_area,data_inicio,status,id_projeto) ON gestao_pesquisa.Pesquisa TO 'tp2_operacional'@'localhost';
GRANT INSERT ON gestao_pesquisa.Participa TO 'tp2_operacional'@'localhost';
GRANT UPDATE(papel,data_entrada) ON gestao_pesquisa.Participa TO 'tp2_operacional'@'localhost';
GRANT SELECT ON gestao_pesquisa_testes_tp2.* TO 'tp2_operacional'@'localhost';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa_testes_tp2.CriarPesquisa TO 'tp2_operacional'@'localhost';
GRANT EXECUTE ON PROCEDURE gestao_pesquisa_testes_tp2.RemoverParticipante TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Professor TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Aluno TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Projeto TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Artigo TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Leitura TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.Citacao TO 'tp2_operacional'@'localhost';
GRANT INSERT, UPDATE, DELETE ON gestao_pesquisa_testes_tp2.PalavraChave TO 'tp2_operacional'@'localhost';
GRANT DELETE ON gestao_pesquisa_testes_tp2.Pesquisa TO 'tp2_operacional'@'localhost';
GRANT UPDATE(titulo,area,sub_area,data_inicio,status,id_projeto) ON gestao_pesquisa_testes_tp2.Pesquisa TO 'tp2_operacional'@'localhost';
GRANT INSERT ON gestao_pesquisa_testes_tp2.Participa TO 'tp2_operacional'@'localhost';
GRANT UPDATE(papel,data_entrada) ON gestao_pesquisa_testes_tp2.Participa TO 'tp2_operacional'@'localhost';
-- O executor cria as nove tabelas e as duas rotinas ORIGINAIS no banco de testes
-- depois do CREATE DATABASE e antes dos GRANTs relativos às rotinas de testes.
-- Nenhum DROP, REVOKE, ALTER USER, mudança de ibd ou DML na carga principal.
-- Não executar este arquivo inteiro isoladamente: usar scripts/finalizar_tecnico.py.
-- Para definir depois uma senha conhecida, usar --definir-senha (getpass sem eco).
