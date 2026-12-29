"""Tamanhos de efeito com IC95% (bootstrap por repositório) para as comparações de QP2, QP3 e QP4.

Complementa inferencia.py, do qual reaproveita as saídas. IC percentil, 1.000 reamostras, semente 42.
Grava out_completo/analises/inferencia/efeitos.csv.
"""
import numpy as np
import pandas as pd
from scipy import stats

import descritivas as D
import inferencia as I
from comum import OUT, SEMENTE

INF = OUT / 'analises' / 'inferencia'


def reamostras(n):
    return np.random.default_rng(SEMENTE).integers(0, n, (I.B, n))


def bisserial(x):
    x = x[x != 0]
    if not len(x):
        return np.nan
    p = stats.rankdata(np.abs(x))
    return (p[x > 0].sum() - p[x < 0].sum()) / p.sum()


def pareado(x, ref):
    """Diferença pareada por projeto: mediana e correlação bisserial, com IC, e a referência (grupo de comparação)."""
    x = np.asarray(x, dtype=float)
    lo, hi = I.ic_boot(x)
    r = [bisserial(x[i]) for i in reamostras(len(x))]
    rlo, rhi = np.nanquantile(r, [.025, .975])
    return dict(n=len(x), estimativa=np.median(x), ic_inf=lo, ic_sup=hi, r_bisserial=bisserial(x), r_inf=rlo,
                r_sup=rhi, referencia=ref)


def coef_boot(d, y):
    """Coeficiente de A em y ~ A + d_kloc + C(repo), reamostrando repositórios (estatísticas por repositório)."""
    xx, xy = [], []
    for _, g in d.groupby('repo'):
        X = g[['A', 'd_kloc']].to_numpy(float)
        X = X - X.mean(0)
        v = g[y].to_numpy(float)
        xx.append(X.T @ X)
        xy.append(X.T @ (v - v.mean()))
    xx, xy = np.array(xx), np.array(xy)
    est = np.linalg.solve(xx.sum(0), xy.sum(0))[0]
    r = [np.linalg.lstsq(xx[i].sum(0), xy[i].sum(0), rcond=None)[0][0] for i in reamostras(len(xx))]
    return est, *np.quantile(r, [.025, .975])


def cox_boot(N):
    """Razão de riscos (agente/humano) do Cox estratificado por repositório (empates de Efron) e IC por bootstrap.

    Com uma só variável binária, a verossimilhança de cada tempo de evento depende apenas de quantos há em risco e
    quantos saem em cada grupo, o que permite reamostrar repositórios sem reajustar tudo.
    """
    termos = []                                   # por repositório: (nº de eventos de agente, a, c)
    for _, g in N.groupby('repo'):
        t, e, x = g.dias.to_numpy(), g.removido.to_numpy(), g.agente_.to_numpy()
        a, c = [], []
        for tempo in np.unique(t[e == 1]):
            risco, saem = t >= tempo, (t == tempo) & (e == 1)
            n1, n0 = (risco & (x == 1)).sum(), (risco & (x == 0)).sum()
            d1, d0 = (saem & (x == 1)).sum(), (saem & (x == 0)).sum()
            f = np.arange(d1 + d0) / (d1 + d0)
            a.extend(n1 - f * d1)
            c.extend(n0 - f * d0)
        termos.append((float((x * e).sum()), np.array(a), np.array(c)))

    def ajustar(pesos):
        k = [i for i in np.nonzero(pesos)[0] if len(termos[i][1])]
        eventos = sum(pesos[i] * termos[i][0] for i in k)
        a = np.concatenate([termos[i][1] for i in k])
        c = np.concatenate([termos[i][2] for i in k])
        w = np.concatenate([np.full(len(termos[i][1]), pesos[i]) for i in k])
        b = 0.0
        for _ in range(50):
            p = a * np.exp(b) / (c + a * np.exp(b))
            info = (w * p * (1 - p)).sum()
            if info <= 0:
                return np.nan
            passo = (eventos - (w * p).sum()) / info
            b += np.clip(passo, -1, 1)
            if abs(passo) < 1e-9:
                break
        return np.exp(b)

    n = len(termos)
    est = ajustar(np.ones(n))
    r = [ajustar(np.bincount(i, minlength=n)) for i in reamostras(n)]
    return est, *np.nanquantile(r, [.025, .975])


def main():
    nomes = I.incluidos()
    linhas = []
    add = lambda qp, testes, comparacao, medida, **k: linhas.append(
        dict(qp=qp, testes=testes, comparacao=comparacao, medida=medida, **k))
    for testes in ['com', 'sem']:
        d = INF / f'base_{testes}_testes'

        F, P = I.painel(nomes, testes)
        _, por_proj, _, _, _ = D.qp2_e_intensidade(F, nomes, testes, D.adocao_de)
        t = por_proj.pivot(index='projeto', columns='grupo', values='avisos_por_kloc')
        for rotulo, a, b in [('arquivos existentes: agente − só humanos', 'Pós: existentes, tocados por agente (A)',
                              'Pós: existentes, só humanos (H)'),
                             ('arquivos novos: agente − humanos', 'Pós: novos, criados por agente',
                              'Pós: novos, criados por humanos')]:
            par = t[[a, b]].dropna()
            add('QP2', testes, rotulo, 'avisos por KLOC (mediana das diferenças)',
                **pareado(par[a] - par[b], par[b].median()))
        q = D.qp2_e_intensidade.Q2
        q = q[(q.tipo == 'pre-existente') & q.grupo.isin(['A', 'H'])].assign(A=lambda x: (x.grupo == 'A').astype(int),
                                                                          d_kloc=lambda x: x.d_sloc / 1000)
        q = q.dropna(subset=['d_avisos', 'd_kloc'])
        est, lo, hi = coef_boot(q, 'd_avisos')
        add('QP2', testes, 'arquivo existente tocado por agente', 'avisos por arquivo (regressão)', n=q.repo.nunique(),
            estimativa=est, ic_inf=lo, ic_sup=hi, referencia=q[q.A == 0].d_avisos.mean())

        for x in pd.read_csv(d / 'qp3_spearman.csv').itertuples():
            add('QP3', testes, f'intensidade × {x.metrica}', 'ρ de Spearman', n=x.projetos, estimativa=x.rho,
                ic_inf=x.ic_inf, ic_sup=x.ic_sup)
        a = pd.read_csv(d / 'qp3_por_agente.csv')
        ref = a[a.ator == 'Humano'].mediana.iloc[0]
        for x in a[a.comparavel & (a.ator != 'Humano')].itertuples():
            add('QP3', testes, f'{x.ator} − amostra humana', 'avisos novos por KLOC (mediana das diferenças)',
                n=x.pares_com_humano, estimativa=x.mediana_dif_humano, ic_inf=x.dif_ic_inf, ic_sup=x.dif_ic_sup,
                referencia=ref)

        for ident in ['texto', 'regra', 'ast']:
            N = I.avisos(nomes, testes, ident)
            est, lo, hi = cox_boot(N)
            add('QP4', testes, f'agente / humano ({ident})', 'razão de riscos de remoção', n=N.repo.nunique(),
                estimativa=est, ic_inf=lo, ic_sup=hi)
        c = pd.read_csv(d / 'qp4_comparacao.csv').set_index('identidade').loc['texto']
        ag = pd.read_csv(d / 'qp4_agregado.csv').query("identidade == 'texto'").set_index('grupo')
        for t_ in [90, 365]:
            add('QP4', testes, f'S({t_}): agente − humano (agregado)', 'fração ainda presente',
                n=N.repo.nunique(), estimativa=c[f'dif_s{t_}'], ic_inf=c[f'dif_s{t_}_inf'],
                ic_sup=c[f'dif_s{t_}_sup'], referencia=ag.loc['humano', f's{t_}'])
        N = I.avisos(nomes, testes, 'texto')
        pct = (1 - N.groupby(['repo', 'agente_']).removido.mean()).unstack().dropna() * 100
        add('QP4', testes, 'avisos ainda presentes: agente − humano', 'pontos percentuais (mediana das diferenças)',
            **pareado(pct[1] - pct[0], pct[0].median()))
        print(testes, 'ok', flush=True)
    pd.DataFrame(linhas).to_csv(INF / 'efeitos.csv', index=False)


if __name__ == '__main__':
    main()
