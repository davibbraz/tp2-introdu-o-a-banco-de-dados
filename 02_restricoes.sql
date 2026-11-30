
USE gestao_pesquisa;

DROP PROCEDURE IF EXISTS CriarPesquisa;

DELIMITER $$

CREATE PROCEDURE CriarPesquisa(
    IN p_titulo VARCHAR(255),
    IN p_area VARCHAR(100),
    IN p_sub_area VARCHAR(100),
    IN p_data_inicio DATE,
    IN p_status VARCHAR(30),
    IN p_id_projeto INT UNSIGNED,
    IN p_matricula VARCHAR(15),
    IN p_papel VARCHAR(100),
    IN p_data_entrada DATE
)
BEGIN
    DECLARE v_id_pesquisa INT UNSIGNED;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO Pesquisa (
        titulo, area, sub_area,
        data_inicio, status, id_projeto
    )
    VALUES (
        p_titulo, p_area, p_sub_area,
        p_data_inicio, p_status, p_id_projeto
    );

    SET v_id_pesquisa = LAST_INSERT_ID();

    INSERT INTO Participa (
        matricula, id_pesquisa,
        papel, data_entrada
    )
    VALUES (
        p_matricula, v_id_pesquisa,
        p_papel, p_data_entrada
    );

    COMMIT;
END$$

DELIMITER ;


DROP PROCEDURE IF EXISTS RemoverParticipante;

DELIMITER $$

CREATE PROCEDURE RemoverParticipante(
    IN p_matricula VARCHAR(15),
    IN p_id_pesquisa INT UNSIGNED
)
BEGIN
    DECLARE v_total INT;
    DECLARE v_pesquisa INT UNSIGNED DEFAULT NULL;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    SELECT id_pesquisa INTO v_pesquisa
    FROM Pesquisa
    WHERE id_pesquisa = p_id_pesquisa
    FOR UPDATE;

    IF v_pesquisa IS NULL THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Pesquisa inexistente.';
    END IF;

    DELETE FROM Participa
    WHERE matricula = p_matricula
      AND id_pesquisa = p_id_pesquisa;

    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Participante inexistente.';
    END IF;

    SELECT COUNT(*) INTO v_total
    FROM Participa
    WHERE id_pesquisa = p_id_pesquisa;

    IF v_total = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT =
            'A pesquisa deve ter pelo menos um participante.';
    END IF;

    COMMIT;
END$$

DELIMITER ;

