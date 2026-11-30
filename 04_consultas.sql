USE gestao_pesquisa;

-- Q01 | selecao_projecao
-- Listar os artigos publicados em 2024 para revisão da produção bibliográfica desse ano.
-- Intervalo de datas que pode usar índice versus aplicação de YEAR à coluna.
-- Formulação A
SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE data_publicacao >= '2024-01-01' AND data_publicacao < '2025-01-01';

-- Formulação B
SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE YEAR(data_publicacao) = 2024;

-- Q02 | selecao_projecao
-- Listar nome e contato dos mestrandos e doutorandos de Computação para divulgação de seminários.
-- IN versus disjunção OR; o otimizador pode produzir o mesmo acesso.
-- Formulação A
SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND nivel IN ('Mestrado', 'Doutorado');

-- Formulação B
SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND (nivel = 'Mestrado' OR nivel = 'Doutorado');

-- Q03 | juncao_duas
-- Listar os doutorandos orientados por professores de Computação e seus orientadores.
-- JOIN explícito versus produto com condição de junção no WHERE.
-- Formulação A
SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Aluno a JOIN Professor p ON p.siape = a.siape_professor WHERE p.area = 'Computação' AND a.nivel = 'Doutorado';

-- Formulação B
SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Professor p, Aluno a WHERE a.siape_professor = p.siape AND a.nivel = 'Doutorado' AND p.area = 'Computação';

-- Q04 | juncao_duas
-- Localizar artigos catalogados com a palavra-chave aprendizado de máquina.
-- Junção filtrada por palavra-chave versus EXISTS. A PK impede duas palavras iguais no mesmo artigo.
-- Formulação A
SELECT a.id_artigo, a.titulo FROM Artigo a JOIN PalavraChave pc ON pc.id_artigo = a.id_artigo WHERE pc.palavra_chave = 'aprendizado de máquina';

-- Formulação B
SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM PalavraChave pc WHERE pc.id_artigo = a.id_artigo AND pc.palavra_chave = 'aprendizado de máquina');

-- Q05 | juncao_duas
-- Listar pesquisas em andamento vinculadas a projetos financiados pelo CNPq.
-- Junção por FK versus pertinência IN a subconsulta de projetos.
-- Formulação A
SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p JOIN Projeto j ON j.id_projeto = p.id_projeto WHERE p.status = 'Em andamento' AND j.agencia_fomento = 'CNPq';

-- Formulação B
SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p WHERE p.status = 'Em andamento' AND p.id_projeto IN (SELECT j.id_projeto FROM Projeto j WHERE j.agencia_fomento = 'CNPq');

-- Q06 | juncao_tres_mais
-- Listar leituras de artigos publicados em 2024 avaliadas com nota pelo menos 9 por alunos de Computação.
-- Junção de três tabelas versus junção de alunos/leituras com subconsulta correlacionada para o título e IN para o ano.
-- Formulação A
SELECT l.matricula, l.id_artigo, a.nome AS aluno, r.titulo, l.nota FROM Leitura l JOIN Aluno a ON a.matricula = l.matricula JOIN Artigo r ON r.id_artigo = l.id_artigo WHERE a.curso = 'Computação' AND l.nota >= 9 AND r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01';

-- Formulação B
SELECT l.matricula, l.id_artigo, a.nome AS aluno, (SELECT r.titulo FROM Artigo r WHERE r.id_artigo = l.id_artigo) AS titulo, l.nota FROM Aluno a JOIN Leitura l ON l.matricula = a.matricula WHERE a.curso = 'Computação' AND l.nota >= 9 AND l.id_artigo IN (SELECT r.id_artigo FROM Artigo r WHERE r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01');

-- Q07 | juncao_tres_mais
-- Listar as pesquisas que contam com pelo menos um orientando do professor S000001.
-- JOIN com DISTINCT versus EXISTS; várias participações da mesma pesquisa não devem duplicar o resultado.
-- Formulação A
SELECT DISTINCT p.id_pesquisa, p.titulo FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Aluno a ON a.matricula = pa.matricula WHERE a.siape_professor = 'S000001';

-- Formulação B
SELECT p.id_pesquisa, p.titulo FROM Pesquisa p WHERE EXISTS (SELECT 1 FROM Participa pa JOIN Aluno a ON a.matricula = pa.matricula WHERE pa.id_pesquisa = p.id_pesquisa AND a.siape_professor = 'S000001');

-- Q08 | juncao_tres_mais
-- Listar artigos citados com relevância pelo menos 8 por alguma pesquisa de Computação.
-- Junção e eliminação de duplicatas versus teste existencial sobre citações e pesquisas.
-- Formulação A
SELECT DISTINCT a.id_artigo, a.titulo FROM Artigo a JOIN Citacao ci ON ci.id_artigo = a.id_artigo JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE p.area = 'Computação' AND ci.relevancia >= 8;

-- Formulação B
SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM Citacao ci JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE ci.id_artigo = a.id_artigo AND ci.relevancia >= 8 AND p.area = 'Computação');

-- Q09 | agregacao_juncao
-- Contar orientandos por professor, incluindo professores sem orientandos.
-- LEFT JOIN com COUNT da PK não nula do aluno versus contagem correlacionada por professor.
-- Formulação A
SELECT p.siape, p.nome, COUNT(a.matricula) AS total_orientandos FROM Professor p LEFT JOIN Aluno a ON a.siape_professor = p.siape GROUP BY p.siape, p.nome;

-- Formulação B
SELECT p.siape, p.nome, (SELECT COUNT(*) FROM Aluno a WHERE a.siape_professor = p.siape) AS total_orientandos FROM Professor p;

-- Q10 | agregacao_juncao
-- Contar leituras com nota pelo menos 8 feitas pelos participantes de cada pesquisa e calcular sua nota média com duas casas decimais. Uma leitura conta uma vez por pesquisa de que o aluno participa.
-- Agregar após juntar todas as leituras versus pré-agregar por aluno e combinar soma e contagem para preservar a média ponderada.
-- Formulação A
SELECT p.id_pesquisa, p.titulo, COUNT(*) AS total_leituras, CAST(AVG(l.nota) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Leitura l ON l.matricula = pa.matricula WHERE l.nota >= 8 GROUP BY p.id_pesquisa, p.titulo;

-- Formulação B
SELECT p.id_pesquisa, p.titulo, CAST(SUM(x.total) AS UNSIGNED) AS total_leituras, CAST(SUM(x.soma) / SUM(x.total) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN (SELECT matricula, COUNT(*) AS total, SUM(nota) AS soma FROM Leitura WHERE nota >= 8 GROUP BY matricula) x ON x.matricula = pa.matricula GROUP BY p.id_pesquisa, p.titulo;
