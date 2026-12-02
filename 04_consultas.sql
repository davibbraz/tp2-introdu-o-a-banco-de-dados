USE gestao_pesquisa;

SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE data_publicacao >= '2024-01-01' AND data_publicacao < '2025-01-01';


SELECT id_artigo, titulo, data_publicacao FROM Artigo WHERE YEAR(data_publicacao) = 2024;


SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND nivel IN ('Mestrado', 'Doutorado');


SELECT matricula, nome, email FROM Aluno WHERE curso = 'Computação' AND (nivel = 'Mestrado' OR nivel = 'Doutorado');


SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Aluno a JOIN Professor p ON p.siape = a.siape_professor WHERE p.area = 'Computação' AND a.nivel = 'Doutorado';

SELECT a.matricula, a.nome AS aluno, p.nome AS orientador FROM Professor p, Aluno a WHERE a.siape_professor = p.siape AND a.nivel = 'Doutorado' AND p.area = 'Computação';


SELECT a.id_artigo, a.titulo FROM Artigo a JOIN PalavraChave pc ON pc.id_artigo = a.id_artigo WHERE pc.palavra_chave = 'aprendizado de máquina';


SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM PalavraChave pc WHERE pc.id_artigo = a.id_artigo AND pc.palavra_chave = 'aprendizado de máquina');


SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p JOIN Projeto j ON j.id_projeto = p.id_projeto WHERE p.status = 'Em andamento' AND j.agencia_fomento = 'CNPq';


SELECT p.id_pesquisa, p.titulo, p.id_projeto FROM Pesquisa p WHERE p.status = 'Em andamento' AND p.id_projeto IN (SELECT j.id_projeto FROM Projeto j WHERE j.agencia_fomento = 'CNPq');


SELECT l.matricula, l.id_artigo, a.nome AS aluno, r.titulo, l.nota FROM Leitura l JOIN Aluno a ON a.matricula = l.matricula JOIN Artigo r ON r.id_artigo = l.id_artigo WHERE a.curso = 'Computação' AND l.nota >= 9 AND r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01';


SELECT l.matricula, l.id_artigo, a.nome AS aluno, (SELECT r.titulo FROM Artigo r WHERE r.id_artigo = l.id_artigo) AS titulo, l.nota FROM Aluno a JOIN Leitura l ON l.matricula = a.matricula WHERE a.curso = 'Computação' AND l.nota >= 9 AND l.id_artigo IN (SELECT r.id_artigo FROM Artigo r WHERE r.data_publicacao >= '2024-01-01' AND r.data_publicacao < '2025-01-01');
T versus EXISTS; várias participações da mesma pesquisa não devem duplicar o resultado.


SELECT DISTINCT p.id_pesquisa, p.titulo FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Aluno a ON a.matricula = pa.matricula WHERE a.siape_professor = 'S000001';


SELECT p.id_pesquisa, p.titulo FROM Pesquisa p WHERE EXISTS (SELECT 1 FROM Participa pa JOIN Aluno a ON a.matricula = pa.matricula WHERE pa.id_pesquisa = p.id_pesquisa AND a.siape_professor = 'S000001');


SELECT DISTINCT a.id_artigo, a.titulo FROM Artigo a JOIN Citacao ci ON ci.id_artigo = a.id_artigo JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE p.area = 'Computação' AND ci.relevancia >= 8;


SELECT a.id_artigo, a.titulo FROM Artigo a WHERE EXISTS (SELECT 1 FROM Citacao ci JOIN Pesquisa p ON p.id_pesquisa = ci.id_pesquisa WHERE ci.id_artigo = a.id_artigo AND ci.relevancia >= 8 AND p.area = 'Computação');

SELECT p.siape, p.nome, COUNT(a.matricula) AS total_orientandos FROM Professor p LEFT JOIN Aluno a ON a.siape_professor = p.siape GROUP BY p.siape, p.nome;


SELECT p.siape, p.nome, (SELECT COUNT(*) FROM Aluno a WHERE a.siape_professor = p.siape) AS total_orientandos FROM Professor p;


SELECT p.id_pesquisa, p.titulo, COUNT(*) AS total_leituras, CAST(AVG(l.nota) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN Leitura l ON l.matricula = pa.matricula WHERE l.nota >= 8 GROUP BY p.id_pesquisa, p.titulo;

SELECT p.id_pesquisa, p.titulo, CAST(SUM(x.total) AS UNSIGNED) AS total_leituras, CAST(SUM(x.soma) / SUM(x.total) AS DECIMAL(10,2)) AS media_notas FROM Pesquisa p JOIN Participa pa ON pa.id_pesquisa = p.id_pesquisa JOIN (SELECT matricula, COUNT(*) AS total, SUM(nota) AS soma FROM Leitura WHERE nota >= 8 GROUP BY matricula) x ON x.matricula = pa.matricula GROUP BY p.id_pesquisa, p.titulo;
