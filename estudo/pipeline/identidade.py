"""Sensibilidade ao critério de identidade: só regra (04b) e AST.

reclassificacao.csv acompanha cada aviso corrigido pelo critério principal e pergunta, no commit da
remoção, se a contagem da mesma identidade AST (e da mesma regra) caiu no arquivo.
cruzamento_ast.csv segue cada um desses mesmos avisos pelos dois critérios (tabela 2x2 nos dois sentidos).
"""
from collections import Counter

import pandas as pd

from comum import pasta
from rastrear import Contexto


def executar(nome):
    ctx = Contexto(nome)
    p = pasta(nome)
    for criterio in ['regra', 'ast']:
        _, intro, _ = ctx.rodar(criterio)
        intro.to_csv(p / f'sens_avisos_{criterio}.csv', index=False)

    _, intro, det = ctx.rodar('texto')

    def contar_ast(b):
        return Counter((a[0], a[3]) for a in ctx.dados[b]['av'])

    vistos, cruz = Counter(), []
    for i, d in zip(intro.itertuples(), det.itertuples()):
        k = (i.regra, d.ast)
        j = vistos[(i.sha, i.caminho, k)]
        vistos[(i.sha, i.caminho, k)] += 1
        limiar = contar_ast(d.blob)[k] - j
        como_ast = None
        for _, b in ctx.seg.get((i.sha, i.caminho), []):
            if b is None:
                como_ast = 'arquivo removido'; break
            if contar_ast(b)[k] < limiar:
                como_ast = 'aviso corrigido'; break
        cruz.append(dict(repo=nome, sha=i.sha, caminho=i.caminho, regra=i.regra, autor_agente=i.autor_agente,
                         como_texto=i.como, como_ast=como_ast))
    pd.DataFrame(cruz, columns=['repo', 'sha', 'caminho', 'regra', 'autor_agente', 'como_texto', 'como_ast']).to_csv(
        p / 'cruzamento_ast.csv', index=False)
    linhas = []
    for i, d in zip(intro.itertuples(), det.itertuples()):
        if i.como != 'aviso corrigido':
            continue
        antes = ctx.dados[d.blob_antes_remocao]['av']
        depois = ctx.dados[d.blob_depois_remocao]['av']
        ca, cd = Counter((a[0], a[3]) for a in antes), Counter((a[0], a[3]) for a in depois)
        ra, rd = Counter(a[0] for a in antes), Counter(a[0] for a in depois)
        mesma_ast = cd[(i.regra, d.ast)] >= ca[(i.regra, d.ast)] > 0
        linhas.append(dict(repo=nome, sha=i.sha, caminho=i.caminho, regra=i.regra, autor_agente=i.autor_agente,
                           sha_remocao=d.sha_remocao, texto=d.texto,
                           mantido_por_ast=mesma_ast, mantido_por_regra=rd[i.regra] >= ra[i.regra]))
    pd.DataFrame(linhas, columns=['repo', 'sha', 'caminho', 'regra', 'autor_agente', 'sha_remocao', 'texto',
                                  'mantido_por_ast', 'mantido_por_regra']).to_csv(p / 'reclassificacao.csv', index=False)
