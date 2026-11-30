"""Confere dados e correspondência estrutural, sem modificar o banco."""
import datetime
import re
from banco import ROOT, conectar, query, scalar, contagens, json_save


def run(c, destino=None):
    testes = []
    def check(nome, ok, **detalhes):
        testes.append(dict(teste=nome, passou=bool(ok), **detalhes))
    # Derivar colunas e PKs diretamente do DDL fornecido, sem criar banco auxiliar.
    ddl = (ROOT/'01_schema.sql').read_text(encoding='utf-8')
    for tabela, corpo in re.findall(r'CREATE TABLE (\w+)\s*\((.*?)\n\);', ddl, re.S):
        esperadas = []
        pk = []
        for linha in corpo.splitlines():
            m = re.match(r'\s*(\w+)\s+(VARCHAR\(\d+\)|INT UNSIGNED|DATE|DECIMAL\(\d+,\d+\)|TEXT)(.*)', linha)
            if m:
                col, tipo, resto = m.groups()
                if 'PRIMARY KEY' in resto:
                    pk.append(col)
                esperadas.append((col, tipo.lower(), 'NOT NULL' in resto or 'PRIMARY KEY' in resto,
                                   'AUTO_INCREMENT' in resto))
        composto = re.search(r'PRIMARY KEY \(([^)]+)\)', corpo)
        if composto:
            pk = [x.strip() for x in composto[1].split(',')]
        esperadas = [(col, tipo, notnull or col in pk, auto) for col,tipo,notnull,auto in esperadas]
        reais = query(c, "SELECT COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE='NO',EXTRA='auto_increment' FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s ORDER BY ORDINAL_POSITION", (tabela,))[1]
        check(f'DDL: colunas de {tabela}', esperadas == [tuple(x) for x in reais], esperado=esperadas, real=reais)
        pk_real = [r[0] for r in query(c, "SELECT COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND CONSTRAINT_NAME='PRIMARY' ORDER BY ORDINAL_POSITION", (tabela,))[1]]
        check(f'DDL: PK de {tabela}', pk == pk_real, esperado=pk, real=pk_real)
        fks = re.findall(r'FOREIGN KEY\s*\((\w+)\)\s*REFERENCES (\w+)\((\w+)\)\s*ON DELETE (RESTRICT|CASCADE|SET NULL)', corpo)
        real = query(c, '''SELECT k.COLUMN_NAME,k.REFERENCED_TABLE_NAME,k.REFERENCED_COLUMN_NAME,r.DELETE_RULE
            FROM information_schema.KEY_COLUMN_USAGE k JOIN information_schema.REFERENTIAL_CONSTRAINTS r
            ON r.CONSTRAINT_SCHEMA=k.CONSTRAINT_SCHEMA AND r.TABLE_NAME=k.TABLE_NAME AND r.CONSTRAINT_NAME=k.CONSTRAINT_NAME
            WHERE k.TABLE_SCHEMA=DATABASE() AND k.TABLE_NAME=%s ORDER BY k.COLUMN_NAME''', (tabela,))[1]
        check(f'DDL: FKs de {tabela}', sorted(fks) == sorted(real), esperado=fks, real=real)
    for rotina in ['CriarPesquisa', 'RemoverParticipante']:
        original = (ROOT/'02_restricoes.sql').read_text(encoding='utf-8')
        esperado = re.search(r'CREATE PROCEDURE '+rotina+r'\(.*?END\$\$', original, re.S)[0][:-2]
        real = query(c, f'SHOW CREATE PROCEDURE `{rotina}`')[1][0][2]
        real = re.sub(r'CREATE DEFINER=`[^`]+`@`[^`]+` PROCEDURE', 'CREATE PROCEDURE', real)
        # SHOW CREATE acrescenta crases ao nome da rotina.
        norm = lambda s: re.sub(r'\s+', ' ', s.replace('`'+rotina+'`', rotina)).strip()
        check(f'DDL: corpo de {rotina}', norm(esperado) == norm(real))
    checks = {
        'Pesquisas sem participantes': 'SELECT COUNT(*) FROM Pesquisa p WHERE NOT EXISTS (SELECT 1 FROM Participa pa WHERE pa.id_pesquisa=p.id_pesquisa)',
        'Cadastro anterior à publicação ou ao ingresso': 'SELECT COUNT(*) FROM Artigo r JOIN Aluno a ON a.matricula=r.matricula_aluno WHERE r.data_cadastro<r.data_publicacao OR r.data_cadastro<a.data_ingresso',
        'Leitura anterior ao cadastro ou ingresso': 'SELECT COUNT(*) FROM Leitura l JOIN Aluno a ON a.matricula=l.matricula JOIN Artigo r ON r.id_artigo=l.id_artigo WHERE l.data_leitura<r.data_cadastro OR l.data_leitura<a.data_ingresso',
        'Participação anterior à pesquisa ou ingresso': 'SELECT COUNT(*) FROM Participa pa JOIN Pesquisa p ON p.id_pesquisa=pa.id_pesquisa JOIN Aluno a ON a.matricula=pa.matricula WHERE pa.data_entrada<p.data_inicio OR pa.data_entrada<a.data_ingresso',
        'Pesquisa anterior ao projeto': 'SELECT COUNT(*) FROM Pesquisa p JOIN Projeto j ON j.id_projeto=p.id_projeto WHERE p.data_inicio<j.data_inicio',
        'Projeto com fim anterior ao início': 'SELECT COUNT(*) FROM Projeto WHERE data_fim<data_inicio',
        'Notas fora da escala sintética': 'SELECT COUNT(*) FROM Leitura WHERE nota<0 OR nota>10',
        'Relevâncias fora da escala sintética': 'SELECT COUNT(*) FROM Citacao WHERE relevancia<0 OR relevancia>10',
        'Temporários antigos remanescentes': "SELECT (SELECT COUNT(*) FROM Professor WHERE siape='TESTE001')+(SELECT COUNT(*) FROM Aluno WHERE matricula='TESTE001')"}
    for nome, sql in checks.items():
        n = scalar(c, sql)
        check(nome, n == 0, violacoes=n, sql=sql)
    fks = query(c, '''SELECT TABLE_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME,REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL''')[1]
    check('Onze FKs', len(fks) == 11)
    for tabela, coluna, ref, pk in fks:
        sql = f'SELECT COUNT(*) FROM `{tabela}` a LEFT JOIN `{ref}` b ON b.`{pk}`=a.`{coluna}` WHERE a.`{coluna}` IS NOT NULL AND b.`{pk}` IS NULL'
        n = scalar(c, sql)
        check(f'Órfãos {tabela}.{coluna}', n == 0, violacoes=n, sql=sql)
    check('FKs ativas na sessão', scalar(c, 'SELECT @@foreign_key_checks') == 1)
    resumo = {'instante_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'contagens': contagens(c), 'testes': testes,
              'todos_passaram': all(t['passou'] for t in testes),
              'limite': 'Ausência de violações na carga não elimina a brecha de permissões identificada.'}
    destino = destino or ROOT/'resultados/finalizacao'/datetime.datetime.now(
        datetime.timezone.utc).strftime('validacao_%Y%m%dT%H%M%S%fZ.json')
    json_save(destino, resumo)
    print('Validação:', resumo['todos_passaram'], '| Verificações:', len(testes))
    for t in testes:
        if not t['passou']:
            print(t)
    assert resumo['todos_passaram']
    return resumo


if __name__ == '__main__':
    with conectar() as c:
        run(c)
