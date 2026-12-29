"""Amostras para validação manual e, depois de preenchidas, a precisão com IC95% e o kappa de Cohen.

    python amostra_validacao.py              # sorteia (não sobrescreve planilha já preenchida)
    python amostra_validacao.py --calcular   # lê as colunas de resposta (sim / não / dúvida)

As definições de cada resposta estão em out_completo/validacao/LEIA-ME.md. Atribuições e commits humanos usam a
coluna `correto`; remoções usam `aviso_corrigido` e `autoria_correta`.

Sorteio sistemático, semente 42, sobre a lista ordenada por estrato (agente, projeto): cada item tem a mesma
chance de entrar e os estratos aparecem na proporção em que existem. 196 itens dão margem de cerca de
±7 pontos (95%) no pior caso. segundo_avaliador.csv traz 25 atribuições e 25 remoções sorteadas (semente 42) das
duas amostras principais, sem as respostas do primeiro.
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
# planilha -> colunas de resposta
PERGUNTAS = {'atribuicoes': ['correto'], 'remocoes': ['aviso_corrigido', 'autoria_correta'],
             'commits_humanos_opcional': ['correto'],
             'segundo_avaliador': ['correto', 'aviso_corrigido', 'autoria_correta']}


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


def respostas(serie):
    return serie.astype(str).str.strip().str.lower().map(RESPOSTAS)


def com_id(t, prefixo):
    t = t.copy()
    t.insert(0, 'id', [f'{prefixo}{i:03d}' for i in range(1, len(t) + 1)])
    return t


def gravar(t, nome):
    destino = SAIDA / f'{nome}.csv'
    if destino.exists():
        antigo = ler(destino)
        cols = [c for c in ['correto', 'aviso_corrigido', 'autoria_correta', 'observacao'] if c in antigo]
        if antigo[cols].notna().any().any():
            print(f'{nome}.csv: já preenchida, não mexi')
            return
    t.assign(**{c: '' for c in [*PERGUNTAS[nome], 'observacao']}).to_csv(destino, index=False)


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
    gravar(A, 'atribuicoes')
    H = commits(sistematica(pd.concat(humanos), N_HUMANOS, ['projeto']))
    gravar(H[['projeto', 'data', 'titulo', 'sha', 'url', 'url_pr']], 'commits_humanos_opcional')

    R = pd.concat(remocoes, ignore_index=True)
    R['grupo'] = np.where(R.autor_agente, 'agente', 'humano')
    R = sistematica(R, N_REMOCOES, ['grupo', 'repo'])
    R = R.assign(url_introducao=[url(r, x) for r, x in zip(R.repo, R.sha)],
                 url_remocao=[url(r, x) for r, x in zip(R.repo, R.sha_remocao)])
    # quem fez o commit da remoção, segundo o pipeline: é o que `autoria_correta` julga
    R['remocao_atribuida_a'] = np.where(R.removido_por_agente.astype(str) == 'True', 'agente', 'humano')
    R = com_id(R[['repo', 'grupo', 'agente', 'regra', 'como', 'caminho', 'linha', 'texto', 'url_introducao',
                  'url_remocao', 'remocao_atribuida_a']], 'R')
    gravar(R, 'remocoes')

    segundo = pd.concat([t.sample(N_SEGUNDO, random_state=SEMENTE).sort_values('id').assign(amostra=nome)
                         for t, nome in [(A, 'atribuicoes'), (R, 'remocoes')]], ignore_index=True)
    colunas = ['amostra', 'id', *[c for c in segundo.columns if c not in ('amostra', 'id')]]
    gravar(segundo[colunas], 'segundo_avaliador')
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
    linhas, dadas = [], {}              # dadas[(avaliador, amostra, pergunta)] = respostas por id
    for planilha, perguntas in PERGUNTAS.items():
        t = ler(SAIDA / f'{planilha}.csv')
        avaliador = 2 if planilha == 'segundo_avaliador' else 1
        grupos = t.groupby('amostra') if avaliador == 2 else [(planilha, t)]
        for amostra, g in grupos:
            for pergunta in (PERGUNTAS[amostra] if avaliador == 2 else perguntas):
                r = respostas(g[pergunta])
                if 'id' in g:
                    dadas[avaliador, amostra, pergunta] = pd.Series(r.values, index=g.id)
                recortes = [('todos', r)]
                if pergunta == 'aviso_corrigido':       # exclusão de arquivo é "não" por definição
                    recortes.append(("só como = 'aviso corrigido'", r[g.como == 'aviso corrigido']))
                for recorte, x in recortes:
                    julgados = x[x.isin(['sim', 'não'])]                 # dúvida fica fora da precisão
                    if not len(julgados):
                        continue
                    k, n = int((julgados == 'sim').sum()), len(julgados)
                    lo, hi = wilson(k, n)
                    linhas.append(dict(avaliador=avaliador, amostra=amostra, pergunta=pergunta, recorte=recorte,
                                       itens=len(x), julgados=n, duvida=int((x == 'dúvida').sum()), corretos=k,
                                       precisao=k / n, ic_inf=lo, ic_sup=hi))
    if linhas:
        pd.DataFrame(linhas).to_csv(SAIDA / 'precisao.csv', index=False)
        print(pd.DataFrame(linhas).to_string(index=False))
    else:
        print('nada preenchido')

    res = []
    for (avaliador, amostra, pergunta), b in dadas.items():
        if avaliador != 2:
            continue
        par = pd.DataFrame(dict(a=dadas[1, amostra, pergunta].reindex(b.index), b=b)).dropna()
        if len(par):
            po, k = kappa(par.a, par.b)
            res.append(dict(amostra=amostra, pergunta=pergunta, itens_dos_dois=len(par), concordancia=po, kappa=k))
    if res:
        pd.DataFrame(res).to_csv(SAIDA / 'kappa.csv', index=False)
        print(pd.DataFrame(res).to_string(index=False))
    else:
        print('kappa: ainda não há item julgado pelos dois')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--calcular', action='store_true')
    calcular() if ap.parse_args().calcular else sortear()
