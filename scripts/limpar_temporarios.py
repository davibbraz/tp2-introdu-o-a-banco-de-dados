"""Remove somente os dois registros TESTE001 efetivamente identificados na auditoria."""
from banco import ROOT, query, contagens, json_save


def run(c):
    antes = contagens(c)
    c.begin()
    try:
        prof = query(c, 'SELECT * FROM Professor WHERE siape=%s FOR UPDATE', ('TESTE001',))[1]
        aluno = query(c, 'SELECT * FROM Aluno WHERE matricula=%s FOR UPDATE', ('TESTE001',))[1]
        assert prof == [('TESTE001', 'Professor Teste', 'professor@teste.com', 'Computacao')]
        assert len(aluno) == 1 and aluno[0][:5] == ('TESTE001', 'Aluno Teste', 'aluno@teste.com', 'Graduacao', 'Engenharia de Computacao')
        assert str(aluno[0][5]) == '2026-01-01' and aluno[0][6] == 'TESTE001'
        query(c, 'DELETE FROM Aluno WHERE matricula=%s', ('TESTE001',))
        query(c, 'DELETE FROM Professor WHERE siape=%s', ('TESTE001',))
        c.commit()
    except BaseException:
        c.rollback()
        raise
    dados = {'antes': antes, 'removidos': {'Professor': prof, 'Aluno': aluno}, 'depois': contagens(c)}
    json_save(ROOT/'resultados/integridade/limpeza_temporarios.json', dados)
    print('Temporários removidos:', dados['depois'])


if __name__ == '__main__':
    from banco import conectar
    with conectar() as c:
        run(c)
