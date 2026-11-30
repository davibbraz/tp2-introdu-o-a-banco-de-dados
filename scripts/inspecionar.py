#!/usr/bin/env python3
"""Inspeção somente leitura. Usa credencial externa gerida pelo mysql_config_editor."""
import argparse
import datetime
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TABELAS = ('Professor', 'Aluno', 'Projeto', 'Pesquisa', 'Artigo',
           'Participa', 'Leitura', 'Citacao', 'PalavraChave')


def executar(sql, login_path):
    return subprocess.run(
        ['mysql', f'--login-path={login_path}', '--protocol=TCP',
         '--host=127.0.0.1', '--port=3306', '--user=ibd',
         '--database=gestao_pesquisa', '--default-character-set=utf8mb4',
         '--batch', '--execute', sql],
        capture_output=True, text=True, timeout=60)


def consultas():
    yield 'ambiente', """SELECT VERSION() AS versao, CURRENT_USER() AS conta,
        DATABASE() AS banco, @@sql_mode AS sql_mode,
        @@transaction_isolation AS isolamento, @@autocommit AS autocommit,
        @@foreign_key_checks AS foreign_key_checks,
        @@session.time_zone AS fuso_sessao, @@system_time_zone AS fuso_sistema;
        SELECT CURRENT_ROLE(); SHOW GRANTS; SHOW TABLES;"""
    yield 'colunas', """SELECT TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME,
        COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_KEY, EXTRA,
        COLLATION_NAME FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME, ORDINAL_POSITION;"""
    yield 'chaves_estrangeiras', """SELECT k.TABLE_NAME, k.CONSTRAINT_NAME,
        k.COLUMN_NAME, k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME,
        r.DELETE_RULE, r.UPDATE_RULE FROM information_schema.KEY_COLUMN_USAGE k
        JOIN information_schema.REFERENTIAL_CONSTRAINTS r
          ON r.CONSTRAINT_SCHEMA=k.CONSTRAINT_SCHEMA
         AND r.TABLE_NAME=k.TABLE_NAME AND r.CONSTRAINT_NAME=k.CONSTRAINT_NAME
        WHERE k.TABLE_SCHEMA=DATABASE() ORDER BY k.TABLE_NAME, k.CONSTRAINT_NAME;"""
    yield 'rotinas', """SELECT ROUTINE_NAME, SECURITY_TYPE, DEFINER, SQL_MODE,
        ROUTINE_DEFINITION FROM information_schema.ROUTINES
        WHERE ROUTINE_SCHEMA=DATABASE(); SHOW TRIGGERS;"""
    for tabela in TABELAS:
        yield f'tabela_{tabela}', (
            f'SHOW CREATE TABLE `{tabela}`; SHOW INDEX FROM `{tabela}`; '
            f'SELECT COUNT(*) AS quantidade FROM `{tabela}`;')
    for rotina in ('CriarPesquisa', 'RemoverParticipante'):
        yield f'rotina_{rotina}', f'SHOW CREATE PROCEDURE `{rotina}`;'
    yield 'totalidade_pesquisa', """SELECT p.id_pesquisa, p.titulo
        FROM Pesquisa p WHERE NOT EXISTS
        (SELECT 1 FROM Participa a WHERE a.id_pesquisa=p.id_pesquisa);"""
    yield 'datas_aluno', """SELECT matricula, data_ingresso,
        CAST(data_ingresso AS CHAR) AS texto_servidor,
        DATE_FORMAT(data_ingresso,'%Y-%m-%d') AS iso,
        DATE_FORMAT(data_ingresso,'%d/%m/%Y') AS formato_br,
        YEAR(data_ingresso) AS ano, MONTH(data_ingresso) AS mes,
        DAYOFMONTH(data_ingresso) AS dia FROM Aluno ORDER BY matricula LIMIT 20;"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--login-path', default='ibd@127.0.0.1:3306')
    args = parser.parse_args()
    # Interrompe antes das demais consultas se a autenticação falhar.
    teste = executar('SELECT 1;', args.login_path)
    pasta = ROOT / 'resultados' / 'finalizacao' / datetime.datetime.now(
        datetime.timezone.utc).strftime('inspecao_cli_%Y%m%dT%H%M%S%fZ')
    pasta.mkdir(parents=True, exist_ok=True)
    if teste.returncode:
        (pasta / 'conexao.txt').write_text(teste.stderr, encoding='utf-8')
        raise SystemExit('Conexão recusada; consulte resultados/inspecao/conexao.txt. '
                         'Nenhuma alteração foi feita no banco.')
    evidencias = {'data_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'etapa': 'inspecao_somente_leitura', 'consultas': []}
    for nome, sql in consultas():
        resultado = executar(sql, args.login_path)
        (pasta / f'{nome}.tsv').write_text(resultado.stdout, encoding='utf-8')
        evidencias['consultas'].append({
            'nome': nome, 'sql': sql, 'codigo_saida': resultado.returncode,
            'erro': resultado.stderr})
    (pasta / 'execucao.json').write_text(
        json.dumps(evidencias, ensure_ascii=False, indent=2), encoding='utf-8')
    falhas = sum(c['codigo_saida'] != 0 for c in evidencias['consultas'])
    print(f'Inspeção salva em {pasta}; {falhas} consulta(s) com erro.')
    raise SystemExit(bool(falhas))


if __name__ == '__main__':
    main()
