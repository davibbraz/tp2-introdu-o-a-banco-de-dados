"""Testes reais com fixtures exclusivas e limpeza explícita; nunca recria o banco."""
from concurrent.futures import ThreadPoolExecutor
import datetime
import threading
import uuid
import pymysql
from banco import ROOT, conectar, query, scalar, contagens, json_save


def run(c, config, destino=None):
    banco = c.db.decode() if isinstance(c.db, bytes) else c.db
    if banco != 'gestao_pesquisa_testes_tp2':
        raise RuntimeError('Testes com escrita são permitidos somente na base isolada gestao_pesquisa_testes_tp2.')
    tag = 'T' + uuid.uuid4().hex[:9]
    alunos = [tag + str(n) for n in range(3)]
    antes = contagens(c)
    log = {'tag': tag, 'inicio_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'antes': antes, 'eventos': []}
    ids = {}

    def sql(s, args=None):
        cols, rows = query(c, s, args)
        log['eventos'].append({'sql': s, 'parametros': args, 'colunas': cols, 'linhas': rows})
        return rows

    def check(nome, condition):
        log['eventos'].append({'teste': nome, 'passou': bool(condition)})
        if not condition:
            raise AssertionError(nome)

    def erro(nome, s, args, codigo):
        try:
            sql(s, args)
        except pymysql.MySQLError as e:
            log['eventos'].append({'teste': nome, 'erro': e.args,
                                   'passou': e.args[0] == codigo})
            if e.args[0] != codigo:
                raise
        else:
            raise AssertionError(f'{nome}: não houve erro esperado {codigo}')

    def tentativa(nome, comando, args, codigo):
        c.begin()
        try:
            erro(nome, comando, args, codigo)
        finally:
            c.rollback()

    try:
        sql('INSERT INTO Professor VALUES (%s,%s,%s,%s)', (tag, 'Docente Integridade', tag+'@example.invalid', 'Computação'))
        for aluno in alunos:
            sql('INSERT INTO Aluno VALUES (%s,%s,%s,%s,%s,%s,%s)',
                (aluno, 'Discente Integridade', aluno+'@example.invalid', 'Mestrado', 'Computação', '2026-04-07', tag))
        sql('INSERT INTO Projeto(titulo,data_inicio,siape_professor) VALUES (%s,%s,%s)', (tag, '2026-01-01', tag))
        ids['projeto'] = scalar(c, 'SELECT LAST_INSERT_ID()')
        args = (tag, 'Computação', 'Banco de Dados', '2026-02-13', 'Em andamento', ids['projeto'], alunos[0], 'Pesquisador', '2026-02-13')
        call = 'CALL CriarPesquisa(%s,%s,%s,%s,%s,%s,%s,%s,%s)'
        sql(call, args)
        ids['pesquisa'] = scalar(c, 'SELECT id_pesquisa FROM Pesquisa WHERE titulo=%s', (tag,))
        rid = ids['pesquisa']
        check('CriarPesquisa sucesso cria pesquisa e participação', scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s AND matricula=%s', (rid, alunos[0])) == 1)
        total_p = scalar(c, 'SELECT COUNT(*) FROM Pesquisa')
        total_a = scalar(c, 'SELECT COUNT(*) FROM Participa')
        for nome, pos, value, code in [('aluno inexistente', 6, 'NAO_EXISTE', 1452),
                                       ('projeto inexistente', 5, 4294967295, 1452),
                                       ('titulo nulo', 0, None, 1048)]:
            params = list(args)
            params[pos] = value
            erro('CriarPesquisa falha: '+nome, call, params, code)
            check('rollback de CriarPesquisa: '+nome,
                  scalar(c, 'SELECT COUNT(*) FROM Pesquisa') == total_p and
                  scalar(c, 'SELECT COUNT(*) FROM Participa') == total_a)
        erro('Último participante não pode sair', 'CALL RemoverParticipante(%s,%s)', (alunos[0], rid), 1644)
        check('Remoção do último sofre rollback', scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s', (rid,)) == 1)
        sql('INSERT INTO Participa VALUES (%s,%s,%s,%s)', (alunos[1], rid, 'Colaborador', '2026-02-13'))
        sql('CALL RemoverParticipante(%s,%s)', (alunos[0], rid))
        check('Remoção com dois participantes tem sucesso', scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s AND matricula=%s', (rid, alunos[1])) == 1)
        erro('Participante inexistente', 'CALL RemoverParticipante(%s,%s)', (alunos[0], rid), 1644)
        erro('Pesquisa inexistente', 'CALL RemoverParticipante(%s,%s)', (alunos[0], 4294967295), 1644)
        check('Falhas de remoção preservam contagem', scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s', (rid,)) == 1)

        # Concorrência: duas sessões tentam remover participantes diferentes.
        sql('INSERT INTO Participa VALUES (%s,%s,%s,%s)', (alunos[0], rid, 'Colaborador', '2026-02-13'))
        barrier = threading.Barrier(2)
        def remover(aluno):
            with pymysql.connect(**config) as other:
                barrier.wait(timeout=10)
                try:
                    query(other, 'CALL RemoverParticipante(%s,%s)', (aluno, rid))
                    return {'matricula': aluno, 'resultado': 'sucesso'}
                except pymysql.MySQLError as e:
                    return {'matricula': aluno, 'resultado': 'erro', 'codigo': e.args[0], 'mensagem': e.args[1]}
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = [pool.submit(remover, a) for a in alunos[:2]]
            concorrencia = [f.result(timeout=30) for f in futs]
        log['concorrencia'] = concorrencia
        check('Remoções concorrentes preservam totalidade',
              sum(x['resultado'] == 'sucesso' for x in concorrencia) == 1 and
              sum(x.get('codigo') == 1644 for x in concorrencia) == 1 and
              scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s', (rid,)) == 1)

        # Artigo cadastrado pelo terceiro aluno, sem Participa: isola o RESTRICT do cadastro.
        sql('INSERT INTO Artigo(titulo,veiculo,data_publicacao,tipo,matricula_aluno,data_cadastro) VALUES (%s,%s,%s,%s,%s,%s)',
            (tag, 'Veículo Teste', '2025-12-20', 'Conferência', alunos[2], '2026-02-13'))
        aid = ids['artigo'] = scalar(c, 'SELECT LAST_INSERT_ID()')
        sql('INSERT INTO Leitura VALUES (%s,%s,%s,%s,%s)', (alunos[0], aid, '2026-02-14', 8.5, 'Teste de integridade'))
        sql('INSERT INTO Citacao VALUES (%s,%s,%s,%s)', (rid, aid, 'Fundamentação', 9))
        sql('INSERT INTO PalavraChave VALUES (%s,%s)', (aid, 'integridade'))
        # Cada uma das onze FKs é exercitada isoladamente com UPDATE inválido.
        fks = [
            ('Aluno', 'siape_professor', 'NAO_EXISTE', 'matricula=%s', (alunos[0],)),
            ('Projeto', 'siape_professor', 'NAO_EXISTE', 'id_projeto=%s', (ids['projeto'],)),
            ('Pesquisa', 'id_projeto', 4294967295, 'id_pesquisa=%s', (rid,)),
            ('Artigo', 'matricula_aluno', 'NAO_EXISTE', 'id_artigo=%s', (aid,)),
            ('Participa', 'matricula', 'NAO_EXISTE', 'id_pesquisa=%s', (rid,)),
            ('Participa', 'id_pesquisa', 4294967295, 'id_pesquisa=%s', (rid,)),
            ('Leitura', 'matricula', 'NAO_EXISTE', 'id_artigo=%s', (aid,)),
            ('Leitura', 'id_artigo', 4294967295, 'id_artigo=%s', (aid,)),
            ('Citacao', 'id_pesquisa', 4294967295, 'id_artigo=%s', (aid,)),
            ('Citacao', 'id_artigo', 4294967295, 'id_artigo=%s', (aid,)),
            ('PalavraChave', 'id_artigo', 4294967295, 'id_artigo=%s', (aid,))]
        for tabela, col, value, where, params in fks:
            tentativa(f'FK {tabela}.{col}', f'UPDATE `{tabela}` SET `{col}`=%s WHERE {where}', (value,)+params, 1452)
        tentativa('PK duplicada', 'INSERT INTO PalavraChave VALUES (%s,%s)', (aid, 'integridade'), 1062)
        tentativa('Totalidade Orienta: NOT NULL', 'UPDATE Aluno SET siape_professor=NULL WHERE matricula=%s', (alunos[0],), 1048)
        tentativa('Totalidade Coordena: NOT NULL', 'UPDATE Projeto SET siape_professor=NULL WHERE id_projeto=%s', (ids['projeto'],), 1048)
        tentativa('Totalidade Cadastra: NOT NULL', 'UPDATE Artigo SET matricula_aluno=NULL WHERE id_artigo=%s', (aid,), 1048)
        tentativa('Professor referenciado: RESTRICT', 'DELETE FROM Professor WHERE siape=%s', (tag,), 1451)
        participante = scalar(c, 'SELECT matricula FROM Participa WHERE id_pesquisa=%s', (rid,))
        tentativa('Aluno participante: RESTRICT', 'DELETE FROM Aluno WHERE matricula=%s', (participante,), 1451)
        tentativa('Aluno cadastrante: RESTRICT', 'DELETE FROM Aluno WHERE matricula=%s', (alunos[2],), 1451)
        tentativa('Artigo citado: RESTRICT', 'DELETE FROM Artigo WHERE id_artigo=%s', (aid,), 1451)

        c.begin()
        try:
            sql('DELETE FROM Projeto WHERE id_projeto=%s', (ids['projeto'],))
            check('Projeto SET NULL', scalar(c, 'SELECT id_projeto IS NULL FROM Pesquisa WHERE id_pesquisa=%s', (rid,)) == 1)
        finally:
            c.rollback()
        c.begin()
        try:
            sql('DELETE FROM Pesquisa WHERE id_pesquisa=%s', (rid,))
            check('Pesquisa CASCADE Participa e Citacao',
                  scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s', (rid,)) == 0 and
                  scalar(c, 'SELECT COUNT(*) FROM Citacao WHERE id_pesquisa=%s', (rid,)) == 0)
            sql('DELETE FROM Artigo WHERE id_artigo=%s', (aid,))
            check('Artigo CASCADE Leitura e PalavraChave',
                  scalar(c, 'SELECT COUNT(*) FROM Leitura WHERE id_artigo=%s', (aid,)) == 0 and
                  scalar(c, 'SELECT COUNT(*) FROM PalavraChave WHERE id_artigo=%s', (aid,)) == 0)
        finally:
            c.rollback()
        c.begin()
        try:
            sql('DELETE FROM Participa WHERE matricula=%s', (alunos[0],))
            sql('DELETE FROM Aluno WHERE matricula=%s', (alunos[0],))
            check('Aluno CASCADE Leitura', scalar(c, 'SELECT COUNT(*) FROM Leitura WHERE matricula=%s', (alunos[0],)) == 0)
        finally:
            c.rollback()

        # Comprovar a brecha sem deixá-la persistida.
        c.begin()
        try:
            sql('DELETE FROM Participa WHERE id_pesquisa=%s', (rid,))
            check('Conta atual permite violação direta de totalidade (brecha)', scalar(c, 'SELECT COUNT(*) FROM Participa WHERE id_pesquisa=%s', (rid,)) == 0)
        finally:
            c.rollback()
        c.begin()
        try:
            sql('INSERT INTO Pesquisa(titulo,area,sub_area,data_inicio,status) VALUES (%s,%s,%s,%s,%s)', (tag+'direta', 'Computação', 'BD', '2026-02-13', 'Planejada'))
            check('INSERT direto permite pesquisa sem participante (brecha)', scalar(c, 'SELECT COUNT(*) FROM Pesquisa p WHERE titulo=%s AND NOT EXISTS (SELECT 1 FROM Participa a WHERE a.id_pesquisa=p.id_pesquisa)', (tag+'direta',)) == 1)
        finally:
            c.rollback()
        rows = sql("SELECT matricula,data_ingresso,CAST(data_ingresso AS CHAR),DATE_FORMAT(data_ingresso,'%%d/%%m/%%Y'),YEAR(data_ingresso),MONTH(data_ingresso),DAYOFMONTH(data_ingresso) FROM Aluno WHERE matricula=%s", (alunos[0],))
        check('Data DATE preserva ano mês e dia', rows[0][2:] == ('2026-04-07', '07/04/2026', 2026, 4, 7))
        log['status'] = 'aprovado_com_brecha_de_permissoes_identificada'
    except BaseException as e:
        log['status'] = 'falhou'
        log['falha'] = str(e)
        raise
    finally:
        c.rollback()
        # Limpeza apenas das fixtures exclusivas deste teste.
        query(c, 'DELETE FROM Pesquisa WHERE titulo IN (%s,%s)', (tag, tag+'direta'))
        if 'artigo' in ids:
            query(c, 'DELETE FROM Artigo WHERE id_artigo=%s AND titulo=%s', (ids['artigo'], tag))
        if 'projeto' in ids:
            query(c, 'DELETE FROM Projeto WHERE id_projeto=%s AND titulo=%s', (ids['projeto'], tag))
        for aluno in alunos:
            query(c, 'DELETE FROM Aluno WHERE matricula=%s', (aluno,))
        query(c, 'DELETE FROM Professor WHERE siape=%s', (tag,))
        log['depois'] = contagens(c)
        log['limpeza_confere'] = log['depois'] == antes
        destino = destino or ROOT/'resultados/finalizacao'/datetime.datetime.now(
            datetime.timezone.utc).strftime('integridade_%Y%m%dT%H%M%S%fZ.json')
        json_save(destino, log)
        print('Testes:', log['status'], '| Limpeza confere:', log['limpeza_confere'])
    assert log['limpeza_confere']
    return log


if __name__ == '__main__':
    raise SystemExit('Use finalizar_tecnico.py para executar os testes na base isolada, após autorização administrativa.')
