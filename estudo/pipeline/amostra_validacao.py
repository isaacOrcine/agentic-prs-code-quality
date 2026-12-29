"""Amostras para validação manual e, depois de preenchidas, a precisão com IC95%.

    python amostra_validacao.py              # sorteia (não sobrescreve planilha já preenchida)
    python amostra_validacao.py --calcular   # lê a coluna `correto` (sim / não / dúvida)

Sorteio sistemático, semente 42, sobre a lista ordenada por estrato (agente, projeto): cada item tem a mesma
chance de entrar e os estratos aparecem na proporção em que existem. 196 itens dão margem de cerca de
±7 pontos (95%) no pior caso.
"""
import argparse

import numpy as np
import pandas as pd

from atribuir import numero_pr
from comum import OUT, SEMENTE, adocao_de, ler_commits, pasta

SAIDA = OUT / 'validacao'
N_ATRIBUICOES = N_REMOCOES = 196
N_HUMANOS = 60


def url(repo, sha):
    return f'https://github.com/{repo}/commit/{sha}'


def sistematica(t, n, estratos):
    t = t.sample(frac=1, random_state=SEMENTE).sort_values(estratos, kind='stable').reset_index(drop=True)
    if len(t) <= n:
        return t
    passo = len(t) / n
    inicio = np.random.default_rng(SEMENTE).uniform(0, passo)
    return t.iloc[(inicio + passo * np.arange(n)).astype(int)]


def gravar(t, arquivo):
    destino = SAIDA / arquivo
    if destino.exists() and pd.read_csv(destino).correto.notna().any():
        print(f'{arquivo}: já preenchida, não mexi')
        return
    t.assign(correto='', observacao='').to_csv(destino, index=False)


def sortear():
    SAIDA.mkdir(exist_ok=True)
    s = pd.read_csv(OUT / 'situacao.csv')
    nomes = list(s[s.situacao == 'incluído'].projeto)
    agentes, humanos, remocoes = [], [], []
    for n in nomes:
        h = ler_commits(n)
        h['projeto'] = n
        agentes.append(h[h.is_agente])
        humanos.append(h[~h.is_agente & (h.data >= adocao_de(n))])
        a = pd.read_csv(pasta(n) / 'avisos_introduzidos.csv')
        d = pd.read_csv(pasta(n) / 'avisos_detalhe.csv')          # mesma ordem de avisos_introduzidos
        remocoes.append(pd.concat([a, d], axis=1)[a.como.notna()])

    def commits(t):
        t = t.assign(url=[url(r, x) for r, x in zip(t.projeto, t.sha)])
        pr = [numero_pr(str(x)) for x in t.titulo]
        t['url_pr'] = [f'https://github.com/{r}/pull/{p}' if p else '' for r, p in zip(t.projeto, pr)]
        return t

    A = commits(sistematica(pd.concat(agentes), N_ATRIBUICOES, ['agente', 'projeto']))
    gravar(A[['projeto', 'agente', 'fonte', 'data', 'titulo', 'sha', 'url', 'url_pr']], 'atribuicoes.csv')
    H = commits(sistematica(pd.concat(humanos), N_HUMANOS, ['projeto']))
    gravar(H[['projeto', 'data', 'titulo', 'sha', 'url', 'url_pr']], 'commits_humanos_opcional.csv')

    R = pd.concat(remocoes, ignore_index=True)
    R['grupo'] = np.where(R.autor_agente, 'agente', 'humano')
    R = sistematica(R, N_REMOCOES, ['grupo', 'repo'])
    R = R.assign(url_introducao=[url(r, x) for r, x in zip(R.repo, R.sha)],
                 url_remocao=[url(r, x) for r, x in zip(R.repo, R.sha_remocao)])
    gravar(R[['repo', 'grupo', 'agente', 'regra', 'como', 'caminho', 'linha', 'texto', 'url_introducao',
              'url_remocao', 'removido_por_agente']], 'remocoes.csv')

    pop = pd.DataFrame([dict(amostra='atribuicoes', populacao=len(pd.concat(agentes)), sorteados=len(A)),
                        dict(amostra='remocoes', populacao=sum(map(len, remocoes)), sorteados=len(R)),
                        dict(amostra='commits_humanos_opcional', populacao=len(pd.concat(humanos)), sorteados=len(H))])
    pop.to_csv(SAIDA / 'populacoes.csv', index=False)
    print(pop.to_string(index=False))


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - m, c + m


def calcular():
    linhas = []
    for arq in ['atribuicoes', 'remocoes', 'commits_humanos_opcional']:
        t = pd.read_csv(SAIDA / f'{arq}.csv')
        r = t.correto.astype(str).str.strip().str.lower()
        julgados = t[r.isin(['sim', 'não', 'nao'])]
        if not len(julgados):
            print(f'{arq}: nada preenchido')
            continue
        k, n = int((r[julgados.index] == 'sim').sum()), len(julgados)
        lo, hi = wilson(k, n)
        linhas.append(dict(amostra=arq, sorteados=len(t), julgados=n, duvida=int((r == 'dúvida').sum()),
                           corretos=k, precisao=k / n, ic_inf=lo, ic_sup=hi))
    if linhas:
        pd.DataFrame(linhas).to_csv(SAIDA / 'precisao.csv', index=False)
        print(pd.DataFrame(linhas).to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--calcular', action='store_true')
    calcular() if ap.parse_args().calcular else sortear()
