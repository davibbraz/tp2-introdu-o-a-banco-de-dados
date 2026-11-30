"""Utilidades pequenas para os experimentos MySQL do TP2."""
import csv
import datetime
import decimal
import getpass
import os
import subprocess
import json
from pathlib import Path
import pymysql

ROOT = Path(__file__).resolve().parents[1]
TABELAS = ['Professor', 'Aluno', 'Projeto', 'Pesquisa', 'Artigo',
           'Participa', 'Leitura', 'Citacao', 'PalavraChave']


def configuracao(login_path=None, database='gestao_pesquisa'):
    """Credencial apenas em memória: perfil existente ou prompt sem eco.

    Nunca registrar o dicionário retornado nem a saída de my_print_defaults.
    Não cria arquivos de autenticação nem passa senha na linha de comando.
    """
    login_path = login_path or os.environ.get('TP2_LOGIN_PATH')
    config = dict(host='127.0.0.1', port=3306, user='ibd', database=database,
                  charset='utf8mb4', autocommit=True, connect_timeout=10)
    if login_path:
        result = subprocess.run(
            ['my_print_defaults', '--no-defaults', '--login-path='+login_path,
             '--show', 'client'], capture_output=True, text=True, timeout=10)
        if result.returncode:
            raise RuntimeError('Não foi possível ler o perfil local; saída omitida por segurança.')
        options = {}
        for line in result.stdout.splitlines():
            if line.startswith('--') and '=' in line:
                key, value = line[2:].split('=', 1)
                options[key] = value
        if not options.get('password'):
            raise RuntimeError('Perfil sem senha; use um perfil válido ou o prompt interativo.')
        for key in ('host', 'user', 'password'):
            if key in options:
                config[key] = options[key]
        config['port'] = int(options.get('port', 3306))
        if config['host'] not in ('127.0.0.1', 'localhost'):
            raise ValueError('Esta ferramenta permite somente o MySQL local.')
    else:
        config['password'] = getpass.getpass('Senha MySQL (sem eco): ')
    return config


def conectar(login_path=None, database='gestao_pesquisa'):
    return pymysql.connect(**configuracao(login_path, database))


def query(c, sql, args=None):
    with c.cursor() as cur:
        cur.execute(sql, args)
        nomes = [d[0] for d in cur.description] if cur.description else []
        rows = list(cur.fetchall()) if cur.description else []
        while cur.nextset():
            pass
        return nomes, rows


def scalar(c, sql, args=None):
    return query(c, sql, args)[1][0][0]


def json_save(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def csv_save(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def contagens(c):
    return {t: scalar(c, f'SELECT COUNT(*) FROM `{t}`') for t in TABELAS}
