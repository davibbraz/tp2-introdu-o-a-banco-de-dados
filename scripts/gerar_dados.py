"""Carga sintética determinística. Recusa banco não vazio; nunca recria tabelas."""
import datetime as dt
import hashlib
import random
import time
from banco import ROOT, TABELAS, conectar, query, scalar, contagens, json_save

SEMENTE = 202620
HOJE = dt.date(2026, 11, 29)
AREAS = {
    'Computação': ['bancos de dados', 'aprendizado de máquina', 'sistemas distribuídos', 'segurança da informação'],
    'Engenharia': ['energia renovável', 'controle de processos', 'materiais', 'robótica'],
    'Biologia': ['biodiversidade', 'genômica', 'ecologia', 'microbiologia'],
    'Matemática': ['otimização', 'estatística', 'modelagem matemática', 'análise numérica'],
    'Física': ['óptica', 'nanotecnologia', 'física computacional', 'materiais quânticos']}
NOMES = ['Ana', 'Bruno', 'Camila', 'Daniel', 'Elisa', 'Felipe', 'Gabriela', 'Henrique', 'Isabela', 'João', 'Larissa', 'Marcos', 'Natália', 'Otávio', 'Paula', 'Rafael', 'Sofia', 'Tiago', 'Vitória', 'Yuri']
SOBRENOMES = ['Almeida', 'Barbosa', 'Carvalho', 'Dias', 'Ferreira', 'Gomes', 'Lima', 'Martins', 'Nascimento', 'Oliveira', 'Pereira', 'Ribeiro', 'Silva', 'Teixeira', 'Vieira']
METODOS = ['Avaliação experimental', 'Modelagem', 'Análise comparativa', 'Métodos computacionais', 'Estudo longitudinal']


def run(c, escala=1):
    assert isinstance(escala, int) and escala >= 1
    antes = contagens(c)
    if any(antes.values()):
        raise RuntimeError('Carga recusada: há dados no banco. Nenhum registro foi apagado.')
    assert scalar(c, 'SELECT @@foreign_key_checks') == 1
    rng = random.Random(SEMENTE)
    digest = hashlib.sha256()
    inicio = time.perf_counter()
    manifest = {'semente': SEMENTE, 'data_referencia': str(HOJE), 'escala': escala,
                'status': 'em_andamento', 'quantidades_planejadas': {
                    'Professor': 200*escala, 'Aluno': 4000*escala,
                    'Projeto': 600*escala, 'Pesquisa': 2000*escala,
                    'Artigo': 30000*escala, 'Leitura': 180000*escala}}
    destino = ROOT/'resultados/carga/manifesto.json'
    json_save(destino, manifest)
    def nome():
        return f'{rng.choice(NOMES)} {rng.choice(SOBRENOMES)} {rng.choice(SOBRENOMES)}'
    def data(a, b=HOJE):
        return a + dt.timedelta(days=rng.randint(0, (b-a).days))
    def gravar(sql, rows):
        digest.update(repr(rows).encode('utf-8'))
        with c.cursor() as cur:
            for start in range(0, len(rows), 1000):
                cur.executemany(sql, rows[start:start+1000])
    def etapa(texto):
        manifest['ultima_etapa'] = texto
        json_save(destino, manifest)
        print(texto, flush=True)
    try:
        professores = []
        for i in range(200*escala):
            area = rng.choices(list(AREAS), weights=[40, 20, 15, 15, 10])[0]
            professores.append((f'S{i+1:06}', nome(), f'docente{i+1}@example.invalid', area))
        alunos = []
        orientadores = []
        for i in range(4000*escala):
            pi = rng.randrange(len(professores))
            orientadores.append(pi)
            nivel = rng.choices(['Iniciação científica', 'TCC', 'Mestrado', 'Doutorado', 'Pós-doutorado'], [20, 20, 30, 25, 5])[0]
            alunos.append((f'A{i+1:07}', nome(), f'discente{i+1}@example.invalid', nivel,
                           professores[pi][3], data(dt.date(2018, 1, 1), dt.date(2025, 12, 31)), professores[pi][0]))
        c.begin()
        gravar('INSERT INTO Professor VALUES (%s,%s,%s,%s)', professores)
        gravar('INSERT INTO Aluno VALUES (%s,%s,%s,%s,%s,%s,%s)', alunos)
        c.commit()
        etapa('Professores e alunos inseridos')
        projetos = []
        por_area = {a: [] for a in AREAS}
        c.begin()
        for i in range(600*escala):
            pi = rng.randrange(len(professores))
            area = professores[pi][3]
            start = data(dt.date(2019, 1, 1), dt.date(2023, 12, 31))
            row = (f'{rng.choice(METODOS)} em {rng.choice(AREAS[area])} — projeto {i+1}',
                   rng.choices(['CNPq', 'CAPES', 'FAPEMIG', None], [40, 20, 30, 10])[0], start,
                   None, professores[pi][0])
            query(c, 'INSERT INTO Projeto(titulo,agencia_fomento,data_inicio,data_fim,siape_professor) VALUES (%s,%s,%s,%s,%s)', row)
            pid = scalar(c, 'SELECT LAST_INSERT_ID()')
            projetos.append((pid, start, area))
            por_area[area].append(projetos[-1])
            digest.update(repr((i, row)).encode())
        c.commit()
        pesquisas = []
        participacoes = []
        alunos_area = {a: [i for i, al in enumerate(alunos) if al[4] == a] for a in AREAS}
        for i in range(2000*escala):
            area = rng.choices(list(AREAS), [40, 20, 15, 15, 10])[0]
            tema = rng.choice(AREAS[area])
            projeto = rng.choice(por_area[area]) if rng.random() < .85 else None
            start = data(projeto[1] if projeto else dt.date(2020, 1, 1), dt.date(2025, 12, 31))
            membros = rng.sample(alunos_area[area], rng.randint(1, 5))
            entradas = [data(max(start, alunos[a][5])) for a in membros]
            titulo = f'{rng.choice(METODOS)} em {tema} — pesquisa {i+1}'
            status = rng.choices(['Planejada', 'Em andamento', 'Concluída'], [10, 60, 30])[0]
            params = (titulo, area, tema, start, status, projeto[0] if projeto else None,
                      alunos[membros[0]][0], 'Responsável discente', entradas[0])
            # Cada pesquisa nasce com participante pela rotina já validada.
            query(c, 'CALL CriarPesquisa(%s,%s,%s,%s,%s,%s,%s,%s,%s)', params)
            rid = scalar(c, 'SELECT LAST_INSERT_ID()')
            pesquisas.append((rid, area, start))
            digest.update(repr((i, params)).encode())
            for ai, ent in zip(membros[1:], entradas[1:]):
                participacoes.append((alunos[ai][0], rid, rng.choice(['Colaborador', 'Bolsista', 'Voluntário']), ent))
        c.begin()
        gravar('INSERT INTO Participa VALUES (%s,%s,%s,%s)', participacoes)
        c.commit()
        etapa('Projetos, pesquisas e participantes inseridos')
        artigos = []
        palavras = []
        artigos_area = {a: [] for a in AREAS}
        c.begin()
        for i in range(30000*escala):
            ai = rng.randrange(len(alunos))
            area = alunos[ai][4]
            tema = rng.choice(AREAS[area])
            pub = data(dt.date(2010, 1, 1), dt.date(2026, 6, 30))
            cadastro = data(max(pub, alunos[ai][5]))
            row = (f'{rng.choice(METODOS)} de {tema}: estudo {i+1}',
                   rng.choice(['Anais do Simpósio Acadêmico Sintético', 'Revista Sintética de Pesquisa', 'Cadernos Sintéticos de Ciência']),
                   pub, None, rng.choice(['Conferência', 'Periódico', 'Preprint']), alunos[ai][0], cadastro)
            query(c, 'INSERT INTO Artigo(titulo,veiculo,data_publicacao,doi,tipo,matricula_aluno,data_cadastro) VALUES (%s,%s,%s,%s,%s,%s,%s)', row)
            aid = scalar(c, 'SELECT LAST_INSERT_ID()')
            artigos.append((aid, cadastro, area))
            artigos_area[area].append(aid)
            digest.update(repr((i, row)).encode())
            for palavra in [tema, area.lower(), rng.choice(['avaliação experimental', 'revisão bibliográfica', 'modelo computacional'])]:
                palavras.append((aid, palavra))
        gravar('INSERT INTO PalavraChave VALUES (%s,%s)', palavras)
        c.commit()
        etapa('Artigos e palavras-chave inseridos')
        leituras = []
        # Exatamente 45 artigos distintos por aluno; evita duplicatas da PK.
        for aluno in alunos:
            for ix in rng.sample(range(len(artigos)), 45):
                aid, cadastro, area = artigos[ix]
                nota = None if rng.random() < .12 else round(min(10, max(0, rng.gauss(7.5, 1.5))), 2)
                comentario = None if rng.random() < .35 else rng.choice(['Método útil para comparação dos experimentos.', 'Referência para fundamentação teórica.', 'Resultados relevantes; avaliar limitações da amostra.'])
                leituras.append((aluno[0], aid, data(max(cadastro, aluno[5])), nota, comentario))
        citacoes = []
        for rid, area, start in pesquisas:
            for aid in rng.sample(artigos_area[area], rng.randint(8, 30)):
                citacoes.append((rid, aid, rng.choice(['Introdução', 'Fundamentação', 'Trabalhos relacionados', 'Metodologia', 'Discussão']),
                                 round(rng.uniform(4, 10), 2)))
        c.begin()
        gravar('INSERT INTO Leitura VALUES (%s,%s,%s,%s,%s)', leituras)
        gravar('INSERT INTO Citacao VALUES (%s,%s,%s,%s)', citacoes)
        c.commit()
        assert scalar(c, 'SELECT COUNT(*) FROM Pesquisa p WHERE NOT EXISTS (SELECT 1 FROM Participa a WHERE a.id_pesquisa=p.id_pesquisa)') == 0
        assert scalar(c, 'SELECT @@foreign_key_checks') == 1
        manifest.update(status='concluido', contagens=contagens(c),
                        sha256_fluxo_gerado=digest.hexdigest(), segundos_carga=time.perf_counter()-inicio,
                        instante_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        json_save(destino, manifest)
        print('Carga concluída:', manifest['contagens'])
    except BaseException as e:
        c.rollback()
        manifest.update(status='falhou_carga_parcial_preservada', erro=str(e), contagens=contagens(c))
        json_save(destino, manifest)
        # Não apagar automaticamente: registrar o ponto exato para diagnóstico.
        raise
    return manifest


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--escala', type=int, default=1)
    args = parser.parse_args()
    with conectar() as c:
        run(c, args.escala)
