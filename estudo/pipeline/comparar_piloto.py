"""Confere se o pipeline reproduz estudo/out/ (só leitura) e grava out_completo/reproducao_piloto.csv."""
import io

import numpy as np
import pandas as pd

import descritivas
from comum import ESTUDO, OUT, adocao_de, chave

REF = ESTUDO / 'out'
DEST = OUT / 'reproducao_piloto'
res = []


def registrar(item, igual, detalhe=''):
    res.append(dict(item=item, igual=bool(igual), detalhe=detalhe))


def comparar(item, a, b):
    try:
        pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True), check_like=True,
                                      check_dtype=False, check_exact=False, rtol=1e-9, atol=1e-9)
        registrar(item, True, f'{len(a)} linhas')
    except AssertionError as e:
        registrar(item, False, ' '.join(str(e).split())[:300])


def texto(item, a, b):
    registrar(item, a.read_bytes() == b.read_bytes(), 'bytes')


nomes = list(pd.read_csv(REF / 'piloto.csv').full_name)
curto = descritivas.curto
for n in nomes:
    r, p = REF / chave(n), OUT / 'projetos' / chave(n)
    for arq in ['log.txt', 'commits_atribuidos.csv', 'alteracoes.csv', 'avisos_introduzidos.csv']:
        texto(f'{curto(n)}/{arq}', r / arq, p / arq)
    a = pd.read_parquet(p / 'arquivos_mensais.parquet')
    comparar(f'{curto(n)}/arquivos_mensais', pd.read_parquet(r / 'arquivos_mensais.parquet'), a)
    comparar(f'{curto(n)}/avisos_por_blob', pd.read_parquet(r / 'avisos_por_blob.parquet'),
             pd.read_parquet(p / 'avisos_por_blob.parquet'))

# critério "só regra" contra o 04b
ref = pd.read_csv(REF / 'sens_avisos_introduzidos_regra.csv')
novo = pd.concat([pd.read_csv(OUT / 'projetos' / chave(n) / 'sens_avisos_regra.csv') for n in nomes])
comparar('sens_avisos_introduzidos_regra', ref, pd.read_csv(io.StringIO(novo.to_csv(index=False))))

# os notebooks 05 e 06 contam a adoção à meia-noite: só esta conferência usa essa convenção
descritivas.gerar(nomes, DEST, adocao_fn=lambda n: adocao_de(n).normalize())
descritivas.gerar(nomes, DEST / 'instante')
com = DEST / 'com_testes'
q1 = pd.read_csv(com / 'qp1_por_projeto.csv')
fmt = lambda v: '-' if pd.isna(v) else f'{v:+.0f}%'
for arq, metricas in [('qp1_faixas', ['Avisos por KLOC', 'Complexidade média por função', 'SATD por KLOC']),
                      ('artigo_qp1_complexidade_kloc', ['Avisos de complexidade por KLOC'])]:
    ref = pd.read_csv(REF / f'{arq}.csv')
    difs = []
    for m in metricas:
        for n in nomes:
            linha = ref[(ref.projeto == curto(n)) & ((ref['métrica'] == m) if 'métrica' in ref else True)].iloc[0]
            for t in q1[(q1.metrica == m) & (q1.projeto == n)].itertuples():
                if str(linha[t.faixa]) != fmt(t.var_pct):
                    difs.append(f'{curto(n)} {m} {t.faixa}: {linha[t.faixa]} x {fmt(t.var_pct)}')
    registrar(arq, not difs, '; '.join(difs)[:300] or 'todas as células')

comparar('qp2_taxas', pd.read_csv(REF / 'qp2_taxas.csv'), pd.read_csv(com / 'qp2_agregado.csv'))
ref = pd.read_csv(REF / 'qp2_por_projeto.csv', index_col=0)
pp = pd.read_csv(com / 'qp2_por_projeto.csv').pivot(index='grupo', columns='projeto', values='avisos_por_kloc')
pp.columns = [curto(c) for c in pp.columns]
comparar('qp2_por_projeto', ref.sort_index(), pp.loc[ref.sort_index().index, ref.columns])

ref = pd.read_csv(REF / 'qp3_intensidade.csv', index_col=0)
q = pd.read_csv(com / 'qp3_intensidade.csv')
q.index = [curto(p) for p in q.projeto]
cols = [c for c in ref.columns if c in q.columns]
comparar('qp3_intensidade', ref[cols], q.loc[ref.index, cols])
comparar('qp3_por_agente', pd.read_csv(REF / 'qp3_por_agente.csv'), pd.read_csv(com / 'qp3_agregado.csv'))

ref = pd.read_csv(REF / 'qp4_resumo.csv')
q = pd.read_csv(com / 'qp4_agregado.csv').set_index('grupo')
meu = pd.DataFrame([{'grupo': rot, 'avisos': q.avisos[g], 'projetos': q.projetos[g], 'removidos': q.removidos[g],
                     'ainda presentes': f'{q.pct_presentes[g]:.0f}%', 'S(90 dias)': round(q.s90[g], 2),
                     'S(365 dias)': round(q.s365[g], 2),
                     'mediana de dias (removidos)': np.round(q.mediana_dias_removidos[g], 0),
                     '% corrigidos (resto: arquivo apagado)': f'{q.pct_corrigidos[g]:.0f}%',
                     '% removidos por agente': f'{q.pct_removidos_por_agente[g]:.0f}%'}
                    for rot, g in [('Introduzidos por agentes', 'agente'), ('Introduzidos por humanos', 'humano')]])
comparar('qp4_resumo', ref, meu)

t = pd.DataFrame(res)
t.to_csv(OUT / 'reproducao_piloto.csv', index=False)
print(f'{t.igual.sum()} de {len(t)} itens iguais')
print(t[~t.igual].to_string(index=False) if (~t.igual).any() else 'nenhuma diferença')

# quanto a convenção do estudo (instante do commit) altera os números do piloto
linhas = []
for tabela, chaves in [('qp2_agregado', ['grupo']), ('qp2_por_projeto', ['grupo', 'projeto']), ('qp3_intensidade', ['projeto'])]:
    a = pd.read_csv(com / f'{tabela}.csv').set_index(chaves)
    b = pd.read_csv(DEST / 'instante' / 'com_testes' / f'{tabela}.csv').set_index(chaves)
    for col in a.select_dtypes('number').columns:
        for k in a.index:
            x, y = a.at[k, col], b.at[k, col]
            if not (x == y or (pd.isna(x) and pd.isna(y))):
                linhas.append(dict(tabela=tabela, linha=' | '.join(k) if isinstance(k, tuple) else k, coluna=col,
                                   meia_noite_piloto=x, instante_estudo=y))
pd.DataFrame(linhas).to_csv(OUT / 'conferencia_adocao_piloto.csv', index=False)
print(len(linhas), 'valores do piloto mudam com a adoção no instante do commit')
