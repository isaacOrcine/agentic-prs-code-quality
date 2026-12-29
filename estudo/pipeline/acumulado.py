"""Deltas de avisos, SLOC, SATD e complexidade por commit do first-parent, desde o início da janela."""
from dataclasses import dataclass

import pandas as pd

import cache
from comum import (adocao_de, alteracoes_por_commit, arvore_py, data_git, eh_py, git, head, ler_commits,
                   meses_da_janela, repo_completo)

CAMPOS = ['avisos', 'compl', 'sloc', 'satd', 'cc', 'nf']


@dataclass
class Serie:
    commits: pd.DataFrame
    mudancas: dict
    fecha: bool     # total inicial + deltas = total medido na árvore final


def _vetor(rec):
    m = rec['m']
    return (len(rec['av']), sum(1 for a in rec['av'] if a[0].startswith(('C901', 'PLR09'))),
            m.get('sloc', 0), m.get('satd', 0), m.get('cc_total', 0), m.get('n_funcoes', 0))


def _somar(dados, blobs):
    tot = [0] * len(CAMPOS)
    for b in blobs:
        tot = [a + c for a, c in zip(tot, _vetor(dados[b]))]
    return tot


def serie(nome):
    repo = repo_completo(nome)
    fim = head(nome)
    inicio = meses_da_janela(adocao_de(nome))[0] - pd.DateOffset(months=1)
    base = git(repo, 'rev-list', '-1', '--first-parent', f'--before={data_git(inicio)}', fim).decode().strip() or None
    mud = alteracoes_por_commit(repo, base, fim)
    pares = {}
    for sha, lista in mud.items():
        pares[sha] = [(antes if antes and eh_py(velho) else None, depois if depois and eh_py(novo) else None)
                      for _, velho, novo, antes, depois in lista]
    arvore_base = [b for _, b in arvore_py(repo, base)] if base else []
    arvore_fim = [b for _, b in arvore_py(repo, fim)]
    todos = {b for l in pares.values() for par in l for b in par if b} | set(arvore_base) | set(arvore_fim)
    dados = cache.obter(repo, todos)
    data_de = dict(zip(*[ler_commits(nome)[c] for c in ['sha', 'data']]))
    total = _somar(dados, arvore_base)
    linhas = []
    for sha in reversed(list(mud)):          # do mais antigo ao mais novo
        d = [dep - ant for dep, ant in zip(_somar(dados, [p[1] for p in pares[sha] if p[1]]),
                                           _somar(dados, [p[0] for p in pares[sha] if p[0]]))]
        r = dict(sha=sha, data=data_de[sha])
        for c, v, t in zip(CAMPOS, d, total):
            r[f'd_{c}'], r[f'{c}_antes'] = v, t
        linhas.append(r)
        total = [a + b for a, b in zip(total, d)]
    colunas = ['sha', 'data'] + [f'd_{c}' for c in CAMPOS] + [f'{c}_antes' for c in CAMPOS]
    return Serie(pd.DataFrame(linhas, columns=colunas), mud, total == _somar(dados, arvore_fim))
