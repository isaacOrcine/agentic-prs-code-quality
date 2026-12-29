"""Amostras para validação manual e, depois de preenchidas, a precisão com IC95%.

    python amostra_validacao.py              # sorteia (não sobrescreve planilha já preenchida)
    python amostra_validacao.py --calcular   # lê a coluna `correto` (sim / não / dúvida)

segundo_avaliador.csv traz 25 atribuições e 25 remoções sorteadas (semente 42) das duas amostras principais, sem
as respostas do primeiro. Nos itens julgados pelos dois, --calcular informa a concordância e o kappa de Cohen.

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
N_SEGUNDO = 25          # por amostra
RESPOSTAS = {'sim': 'sim', 'não': 'não', 'nao': 'não', 'dúvida': 'dúvida', 'duvida': 'dúvida'}


def url(repo, sha):
    return f'https://github.com/{repo}/commit/{sha}'


def sistematica(t, n, estratos):
    t = t.sample(frac=1, random_state=SEMENTE).sort_values(estratos, kind='stable').reset_index(drop=True)
    if len(t) <= n:
        return t
    passo = len(t) / n
    inicio = np.random.default_rng(SEMENTE).uniform(0, passo)
    return t.iloc[(inicio + passo * np.arange(n)).astype(int)]


def ler(caminho):
    return pd.read_csv(caminho, sep=None, engine='python')      # aceita a planilha salva com ; pelo Excel


def respostas(t):
    return t.correto.astype(str).str.strip().str.lower().map(RESPOSTAS)


def com_id(t, prefixo):
    t = t.copy()
    t.insert(0, 'id', [f'{prefixo}{i:03d}' for i in range(1, len(t) + 1)])
    return t


def gravar(t, arquivo):
    destino = SAIDA / arquivo
    if destino.exists() and ler(destino).correto.notna().any():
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
    A = com_id(A[['projeto', 'agente', 'fonte', 'data', 'titulo', 'sha', 'url', 'url_pr']], 'A')
    gravar(A, 'atribuicoes.csv')
    H = commits(sistematica(pd.concat(humanos), N_HUMANOS, ['projeto']))
    gravar(H[['projeto', 'data', 'titulo', 'sha', 'url', 'url_pr']], 'commits_humanos_opcional.csv')

    R = pd.concat(remocoes, ignore_index=True)
    R['grupo'] = np.where(R.autor_agente, 'agente', 'humano')
    R = sistematica(R, N_REMOCOES, ['grupo', 'repo'])
    R = R.assign(url_introducao=[url(r, x) for r, x in zip(R.repo, R.sha)],
                 url_remocao=[url(r, x) for r, x in zip(R.repo, R.sha_remocao)])
    R = com_id(R[['repo', 'grupo', 'agente', 'regra', 'como', 'caminho', 'linha', 'texto', 'url_introducao',
                  'url_remocao', 'removido_por_agente']], 'R')
    gravar(R, 'remocoes.csv')

    segundo = pd.concat([t.sample(N_SEGUNDO, random_state=SEMENTE).sort_values('id').assign(amostra=nome)
                         for t, nome in [(A, 'atribuicoes'), (R, 'remocoes')]], ignore_index=True)
    colunas = ['amostra', 'id', *[c for c in segundo.columns if c not in ('amostra', 'id')]]
    gravar(segundo[colunas], 'segundo_avaliador.csv')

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


def kappa(a, b):
    """Kappa de Cohen sobre as categorias sim / não / dúvida. Indefinido se os dois usam uma única categoria."""
    po = float((a == b).mean())
    pe = float(sum((a == c).mean() * (b == c).mean() for c in set(RESPOSTAS.values())))
    return po, (po - pe) / (1 - pe) if pe < 1 else np.nan


def calcular():
    linhas, um = [], {}
    for arq in ['atribuicoes', 'remocoes', 'commits_humanos_opcional', 'segundo_avaliador']:
        t = ler(SAIDA / f'{arq}.csv')
        r = respostas(t)
        if 'id' in t:
            um[arq] = pd.Series(r.values, index=t.id)
        grupos = t.amostra if arq == 'segundo_avaliador' else pd.Series(arq, index=t.index)
        for amostra, g in r.groupby(grupos):
            julgados = g[g.isin(['sim', 'não'])]                # dúvida fica fora da precisão
            if not len(julgados):
                print(f'{arq} ({amostra}): nada preenchido')
                continue
            k, n = int((julgados == 'sim').sum()), len(julgados)
            lo, hi = wilson(k, n)
            linhas.append(dict(avaliador=2 if arq == 'segundo_avaliador' else 1, amostra=amostra, sorteados=len(g),
                               julgados=n, duvida=int((g == 'dúvida').sum()), corretos=k, precisao=k / n, ic_inf=lo,
                               ic_sup=hi))
    if linhas:
        pd.DataFrame(linhas).to_csv(SAIDA / 'precisao.csv', index=False)
        print(pd.DataFrame(linhas).to_string(index=False))

    if 'segundo_avaliador' not in um:
        return
    primeiro = pd.concat([um[k] for k in ['atribuicoes', 'remocoes'] if k in um])
    par = pd.DataFrame(dict(a=primeiro.reindex(um['segundo_avaliador'].index), b=um['segundo_avaliador']))
    par['amostra'] = np.where(par.index.str.startswith('A'), 'atribuicoes', 'remocoes')
    par = par.dropna()
    if not len(par):
        print('kappa: ainda não há item julgado pelos dois')
        return
    res = []
    for amostra, g in [*par.groupby('amostra'), ('total', par)]:
        po, k = kappa(g.a, g.b)
        res.append(dict(amostra=amostra, itens_dos_dois=len(g), concordancia=po, kappa=k))
    pd.DataFrame(res).to_csv(SAIDA / 'kappa.csv', index=False)
    print(pd.DataFrame(res).to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--calcular', action='store_true')
    calcular() if ap.parse_args().calcular else sortear()
