USE gestao_pesquisa;


CREATE INDEX idx_artigo_data ON Artigo(data_publicacao);
CREATE INDEX idx_aluno_curso_nivel ON Aluno(curso, nivel);
CREATE INDEX idx_palavra_termo ON PalavraChave(palavra_chave);
