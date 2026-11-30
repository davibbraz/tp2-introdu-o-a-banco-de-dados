
USE gestao_pesquisa;

-- Professor
CREATE TABLE Professor (
    siape VARCHAR(15) PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL,
    area VARCHAR(100) NOT NULL
);

-- Aluno
CREATE TABLE Aluno (
    matricula VARCHAR(15) PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL,
    nivel VARCHAR(50) NOT NULL,
    curso VARCHAR(100) NOT NULL,
    data_ingresso DATE NOT NULL,
    siape_professor VARCHAR(15) NOT NULL,

    FOREIGN KEY (siape_professor)
        REFERENCES Professor(siape)
        ON DELETE RESTRICT
);

-- Projeto
CREATE TABLE Projeto (
    id_projeto INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    agencia_fomento VARCHAR(100),
    data_inicio DATE NOT NULL,
    data_fim DATE,
    siape_professor VARCHAR(15) NOT NULL,

    FOREIGN KEY (siape_professor)
        REFERENCES Professor(siape)
        ON DELETE RESTRICT
);

-- Pesquisa
CREATE TABLE Pesquisa (
    id_pesquisa INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    area VARCHAR(100) NOT NULL,
    sub_area VARCHAR(100) NOT NULL,
    data_inicio DATE NOT NULL,
    status VARCHAR(30) NOT NULL,
    id_projeto INT UNSIGNED,

    FOREIGN KEY (id_projeto)
        REFERENCES Projeto(id_projeto)
        ON DELETE SET NULL
);

-- Artigo
CREATE TABLE Artigo (
    id_artigo INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    veiculo VARCHAR(200) NOT NULL,
    data_publicacao DATE NOT NULL,
    doi VARCHAR(255),
    tipo VARCHAR(50) NOT NULL,
    matricula_aluno VARCHAR(15) NOT NULL,
    data_cadastro DATE NOT NULL,

    FOREIGN KEY (matricula_aluno)
        REFERENCES Aluno(matricula)
        ON DELETE RESTRICT
);

-- Participa
CREATE TABLE Participa (
    matricula VARCHAR(15),
    id_pesquisa INT UNSIGNED,
    papel VARCHAR(100) NOT NULL,
    data_entrada DATE NOT NULL,

    PRIMARY KEY (matricula, id_pesquisa),

    FOREIGN KEY (matricula)
        REFERENCES Aluno(matricula)
        ON DELETE RESTRICT,

    FOREIGN KEY (id_pesquisa)
        REFERENCES Pesquisa(id_pesquisa)
        ON DELETE CASCADE
);

-- Leitura
CREATE TABLE Leitura (
    matricula VARCHAR(15),
    id_artigo INT UNSIGNED,
    data_leitura DATE NOT NULL,
    nota DECIMAL(4,2),
    comentario TEXT,

    PRIMARY KEY (matricula, id_artigo),

    FOREIGN KEY (matricula)
        REFERENCES Aluno(matricula)
        ON DELETE CASCADE,

    FOREIGN KEY (id_artigo)
        REFERENCES Artigo(id_artigo)
        ON DELETE CASCADE
);

-- Citacao
CREATE TABLE Citacao (
    id_pesquisa INT UNSIGNED,
    id_artigo INT UNSIGNED,
    secao VARCHAR(100) NOT NULL,
    relevancia DECIMAL(4,2) NOT NULL,

    PRIMARY KEY (id_pesquisa, id_artigo),

    FOREIGN KEY (id_pesquisa)
        REFERENCES Pesquisa(id_pesquisa)
        ON DELETE CASCADE,

    FOREIGN KEY (id_artigo)
        REFERENCES Artigo(id_artigo)
        ON DELETE RESTRICT
);

-- Palavra-chave
CREATE TABLE PalavraChave (
    id_artigo INT UNSIGNED,
    palavra_chave VARCHAR(100),

    PRIMARY KEY (id_artigo, palavra_chave),

    FOREIGN KEY (id_artigo)
        REFERENCES Artigo(id_artigo)
        ON DELETE CASCADE
);
