"""Inferência de QP1 a QP4 (secoes_3_4.md e Etapa 6 do roteiro), com as sensibilidades.

Unidade de reamostragem e de agrupamento: o repositório. Bootstrap com 1.000 reamostras e semente 42.

    python inferencia.py                 # todas as variantes (chama a si mesmo para os integradores)
    python inferencia.py --so integradores --saida <pasta>

Variantes: base (com e sem testes), sem_pouco_python, integradores (limite superior), adocao_primeiro,
sem_meses_limpeza e subtracao_limpeza_{a,b,c}. As de limpeza mudam só as séries mensais (QP1 e QP3).
Grava em out_completo/analises/inferencia/<variante>_<testes>/.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test
from scipy import stats

import descritivas as D
from comum import COLETA, OUT, PIPELINE, SEMENTE, candidato, ler_json, pasta

B = 1000
RSCRIPT = os.environ.get('ESTUDO_RSCRIPT', '/opt/anaconda3/envs/did/bin/Rscript')
DESFECHOS = list(D.METRICAS)
QUEDA_SERIE = dict(avisos='d_avisos', compl='d_complexidade', sloc='d_sloc', satd='d_satd', cc='d_cc', nf='d_funcoes')
CRITERIO_LIMPEZA = dict(a=lambda x: x.mensagem, b=lambda x: x.mensagem & ~x.dependencia,
                        c=lambda x: x.mensagem & (x.d_avisos != 0))
adocao_agente = D.adocao_de


def mes_int(ts):
    return ts.year * 12 + ts.month - 1


def adocao_primeiro(nome):
    """Sensibilidade: data do primeiro PR do AIDev no lugar do primeiro commit de agente."""
    return pd.Timestamp(candidato(nome).primeiro).tz_convert('UTC')


def ic_boot(valores, estat=np.median):
    """IC95% percentil reamostrando projetos (um valor por projeto)."""
    v = np.asarray(pd.Series(valores).dropna(), dtype=float)
    if len(v) < 2:
        return np.nan, np.nan
    rng = np.random.default_rng(SEMENTE)
    r = estat(v[rng.integers(0, len(v), (B, len(v)))], axis=1)
    return tuple(np.quantile(r, [.025, .975]))


def wilcoxon(x):
    """Postos com sinal contra zero; efeito = correlação bisserial de postos."""
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    x = x[x != 0]
    if len(x) < 6:
        return dict(p=np.nan, r_bisserial=np.nan)
    postos = stats.rankdata(np.abs(x))
    return dict(p=float(stats.wilcoxon(x).pvalue),
                r_bisserial=float((postos[x > 0].sum() - postos[x < 0].sum()) / postos.sum()))


def holm(p):
    p = pd.Series(p, dtype=float)
    v = p.dropna().sort_values()
    adj = np.maximum.accumulate(v.values * (len(v) - np.arange(len(v)))) if len(v) else v.values
    return pd.Series(np.minimum(adj, 1), index=v.index).reindex(p.index)


# ---------------------------------------------------------------- painel mensal

def painel(nomes, testes, limpeza=None):
    F, Dp = D.carregar(nomes, testes)
    P = D.painel(F, Dp)
    g = {n: mes_int(D.adocao_de(n)) for n in nomes}
    P['g'] = P.repo.map(g)
    P['t'] = P.g + P.rel
    if limpeza:
        P = ajustar_limpeza(P, limpeza)
    return F, P


def ajustar_limpeza(P, modo):
    """sem_meses: tira os meses com commit de limpeza (critério c ou queda), menos o mês −1.
    a, b, c: subtrai da série o efeito acumulado dos commits de limpeza em relação ao mês −1."""
    partes = []
    for nome, d in P.groupby('repo', sort=False):
        x = pd.read_csv(pasta(nome) / 'limpezas.csv')
        d = d.copy()
        mes = pd.to_datetime(x.data, utc=True, format='ISO8601')
        x['t'] = mes.dt.year * 12 + mes.dt.month - 1
        if modo == 'sem_meses':
            com = set(x[CRITERIO_LIMPEZA['c'](x) | x.queda].t)
            partes.append(d[~d.t.isin(com) | (d.rel == -1)])
            continue
        x = x[CRITERIO_LIMPEZA[modo](x)]
        base = int(d.g.iloc[0]) - 1
        for col, delta in QUEDA_SERIE.items():
            acum = np.array([x[x.t <= t][delta].sum() - x[x.t <= base][delta].sum() for t in d.t])
            d[col] = d[col] - acum
        d['avisos_kloc'] = d.avisos / d.sloc * 1000
        d['compl_kloc'] = d.compl / d.sloc * 1000
        d['satd_kloc'] = d.satd / d.sloc * 1000
        d['cc_func'] = d.cc / d.nf.replace(0, np.nan)
        partes.append(d)
    return pd.concat(partes, ignore_index=True)


def qp1_testes(P, nomes, saida):
    longo, _ = D.qp1(P, nomes)
    linhas = []
    for (metrica, faixa), g in longo.groupby(['metrica', 'faixa'], sort=False):
        v = g.var_pct.replace([np.inf, -np.inf], np.nan).dropna()
        lo, hi = ic_boot(v)
        linhas.append(dict(metrica=metrica, faixa=faixa, projetos=len(v), mediana_var_pct=v.median(),
                           ic_inf=lo, ic_sup=hi, **wilcoxon(v)))
    t = pd.DataFrame(linhas)
    t['p_holm'] = holm(t.p)
    longo.to_csv(saida / 'qp1_por_projeto.csv', index=False)
    t.to_csv(saida / 'qp1_wilcoxon.csv', index=False)


def segmentada(P, saida):
    linhas = []
    modelos = [(y, D.METRICAS[y], '') for y in DESFECHOS] + [('log_cc', 'log(complexidade total)', ' + np.log(sloc)')]
    for y, rotulo, extra in modelos:
        d = P[P.rel >= -12].copy()
        d['post'] = (d.rel >= 0).astype(int)
        d['t_post'] = d.rel.clip(lower=0)
        if y == 'log_cc':
            d = d[(d.cc > 0) & (d.sloc > 0)]
            d['log_cc'] = np.log(d.cc)
        d = d.replace([np.inf, -np.inf], np.nan).dropna(subset=[y])
        m = smf.ols(f'{y} ~ C(repo) + rel + post + t_post{extra}', data=d).fit(
            cov_type='cluster', cov_kwds={'groups': pd.factorize(d.repo)[0]})
        ic = m.conf_int()
        termos = ['rel', 'post', 't_post'] + (['np.log(sloc)'] if extra else [])
        for termo in termos:
            linhas.append(dict(metrica=rotulo, termo=termo, coef=m.params[termo], ic_inf=ic.loc[termo, 0],
                               ic_sup=ic.loc[termo, 1], p=m.pvalues[termo], projetos=d.repo.nunique(), meses=len(d),
                               media_mes_menos_1=d[d.rel == -1][y].mean()))
    pd.DataFrame(linhas).to_csv(saida / 'qp1_segmentada.csv', index=False)


def callaway_variavel(saida):
    """Sensibilidade com período de referência variável, sobre o cs_painel.csv já gravado."""
    r = subprocess.run([RSCRIPT, str(PIPELINE / 'callaway.R'), str(saida / 'cs_painel.csv'), str(saida), 'variavel'],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError('callaway.R falhou: ' + r.stderr[-1500:])


def callaway(P, saida, influencia=False):
    """Painel balanceado em meses de calendário; a conta é do R (callaway.R)."""
    lim = P.groupby('repo').t.agg(['min', 'max'])
    lo, hi = lim['min'].max(), lim['max'].min()
    d = P[(P.t >= lo) & (P.t <= hi)].replace([np.inf, -np.inf], np.nan).copy()
    d['id'] = pd.factorize(d.repo)[0] + 1
    d[['id', 'repo', 'g', 't', *DESFECHOS]].to_csv(saida / 'cs_painel.csv', index=False)
    r = subprocess.run([RSCRIPT, str(PIPELINE / 'callaway.R'), str(saida / 'cs_painel.csv'), str(saida),
                        *(['influencia'] if influencia else [])],
                       capture_output=True, text=True)
    (saida / 'cs_log.txt').write_text(r.stdout + r.stderr)
    if r.returncode:
        raise RuntimeError('callaway.R falhou: ' + r.stderr[-1500:])


# ---------------------------------------------------------------- QP2 e QP3

def qp2(F, nomes, testes, saida):
    _, por_proj, _, intens, _ = D.qp2_e_intensidade(F, nomes, testes, D.adocao_de)
    Q2 = D.qp2_e_intensidade.Q2
    med = []
    for grupo, g in por_proj.groupby('grupo', sort=False):
        for col in ['avisos_por_kloc', 'complexidade_por_kloc']:
            lo, hi = ic_boot(g[col])
            med.append(dict(grupo=grupo, metrica=col, projetos=int(g[col].notna().sum()), mediana=g[col].median(),
                            ic_inf=lo, ic_sup=hi))
    pd.DataFrame(med).to_csv(saida / 'qp2_mediana_ic.csv', index=False)

    pares = [('existentes: A − H', 'Pós: existentes, tocados por agente (A)', 'Pós: existentes, só humanos (H)'),
             ('novos: agente − humano', 'Pós: novos, criados por agente', 'Pós: novos, criados por humanos'),
             ('A − pré-adoção', 'Pós: existentes, tocados por agente (A)', 'Pré-adoção: alterados')]
    dif = []
    for col in ['avisos_por_kloc', 'complexidade_por_kloc']:
        t = por_proj.pivot(index='projeto', columns='grupo', values=col)
        for rotulo, a, b in pares:
            x = (t[a] - t[b]).dropna()
            lo, hi = ic_boot(x)
            dif.append(dict(comparacao=rotulo, metrica=col, projetos=len(x), mediana_diferenca=x.median(),
                            ic_inf=lo, ic_sup=hi, **wilcoxon(x)))
    pd.DataFrame(dif).to_csv(saida / 'qp2_pareado.csv', index=False)

    d = Q2[(Q2.tipo == 'pre-existente') & Q2.grupo.isin(['A', 'H'])].copy()
    d['A'] = (d.grupo == 'A').astype(int)
    d['d_kloc'] = d.d_sloc / 1000
    d = d.dropna(subset=['d_avisos', 'd_cc', 'd_kloc'])      # arquivo que o Radon/Ruff não mediu
    reg = []
    for y in ['d_avisos', 'd_cc']:
        m = smf.ols(f'{y} ~ A + d_kloc + C(repo)', data=d).fit(cov_type='cluster',
                                                            cov_kwds={'groups': pd.factorize(d.repo)[0]})
        ic = m.conf_int()
        reg.append(dict(desfecho=y, coef_A=m.params['A'], ic_inf=ic.loc['A', 0], ic_sup=ic.loc['A', 1],
                        p=m.pvalues['A'], arquivos=len(d), projetos=d.repo.nunique()))
    pd.DataFrame(reg).to_csv(saida / 'qp2_regressao_arquivo.csv', index=False)
    return intens


def spearman(P, intens, nomes, saida):
    I = intens.set_index('projeto')
    base = P[P.rel == -1].set_index('repo')
    fim = P[(P.rel >= 9) & (P.rel <= 12)].groupby('repo')[DESFECHOS].mean()
    linhas = []
    for y in DESFECHOS:
        v = ((fim[y] / base[y].where(base[y] > 0) - 1) * 100).replace([np.inf, -np.inf], np.nan)
        d = pd.DataFrame(dict(x=I.intensidade, y=v)).dropna()
        if len(d) < 6:
            continue
        rho, p = stats.spearmanr(d.x, d.y)
        rng = np.random.default_rng(SEMENTE)
        r = [stats.spearmanr(d.x.values[i], d.y.values[i])[0] for i in rng.integers(0, len(d), (B, len(d)))]
        lo, hi = np.nanquantile(r, [.025, .975])
        linhas.append(dict(metrica=D.METRICAS[y], projetos=len(d), rho=rho, ic_inf=lo, ic_sup=hi, p=p))
    t = pd.DataFrame(linhas)
    t['p_holm'] = holm(t.p)
    t.to_csv(saida / 'qp3_spearman.csv', index=False)
    I.reset_index().to_csv(saida / 'qp3_intensidade.csv', index=False)


def qp3_agentes(P, intens, nomes, testes, saida):
    _, _, por_proj, _ = D.qp3(P, intens, nomes, testes)
    comp = D.agentes_comparaveis(nomes)
    ok = set(comp[comp.comparavel].agente)
    t = por_proj['avisos novos por KLOC'].unstack('ator')
    linhas = []
    for ator in t.columns:
        v = t[ator].dropna()
        lo, hi = ic_boot(v)
        dif = (t[ator] - t['Humano']).dropna() if ator != 'Humano' else pd.Series(dtype=float)
        dlo, dhi = ic_boot(dif)
        linhas.append(dict(ator=ator, comparavel=ator in ok or ator == 'Humano', projetos=len(v), mediana=v.median(),
                           ic_inf=lo, ic_sup=hi, pares_com_humano=len(dif), mediana_dif_humano=dif.median(),
                           dif_ic_inf=dlo, dif_ic_sup=dhi, p=wilcoxon(dif)['p']))
    pd.DataFrame(linhas).to_csv(saida / 'qp3_por_agente.csv', index=False)


# ---------------------------------------------------------------- QP4

def avisos(nomes, testes, identidade):
    arq = dict(texto='avisos_introduzidos.csv', regra='sens_avisos_regra.csv', ast='sens_avisos_ast.csv')[identidade]
    N = pd.concat([pd.read_csv(pasta(n) / arq) for n in nomes], ignore_index=True)
    if testes == 'sem':
        N = N[~D.eh_teste(N.caminho)]
    N = N.copy()
    data = pd.to_datetime(N.data, utc=True, format='ISO8601')
    fim = pd.to_datetime(N.data_remocao, utc=True, format='ISO8601')
    N['dias'] = ((fim.fillna(COLETA) - data).dt.total_seconds() / 86400).clip(lower=0)
    N['removido'] = fim.notna().astype(int)
    N['agente_'] = N.autor_agente.astype(int)
    N['familia'] = N.regra.str.extract(r'^([A-Z]+)', expand=False)
    return N


def comparar_curvas(N):
    """Cox estratificado por repositório com erro agrupado; log-rank agregado só como referência."""
    a, h = N[N.agente_ == 1], N[N.agente_ == 0]
    if min(len(a), len(h)) < 10 or N.removido.sum() < 10:
        return {}
    r = dict(p_logrank_ignora_repo=logrank_test(a.dias, h.dias, a.removido, h.removido).p_value)
    try:
        x = N[['dias', 'removido', 'agente_', 'repo']].assign(grupo_erro=lambda t: t.repo)
        m = CoxPHFitter().fit(x, 'dias', 'removido', strata=['repo'], cluster_col='grupo_erro')
        s = m.summary.loc['agente_']
        r.update(razao_de_riscos=s['exp(coef)'], ic_inf=s['exp(coef) lower 95%'], ic_sup=s['exp(coef) upper 95%'],
                 p_cox=s['p'])
    except Exception as e:
        r['erro_cox'] = type(e).__name__
    return r


def s_km(g, t):
    return float(KaplanMeierFitter().fit(g.dias, g.removido).predict(t))


def boot_s(N, t):
    """IC da diferença S(t) agente − humano reamostrando repositórios."""
    por = {r: g for r, g in N.groupby('repo')}
    nomes = list(por)
    rng = np.random.default_rng(SEMENTE)
    difs = []
    for _ in range(B):
        x = pd.concat([por[nomes[i]] for i in rng.integers(0, len(nomes), len(nomes))])
        a, h = x[x.agente_ == 1], x[x.agente_ == 0]
        if len(a) and len(h):
            difs.append(s_km(a, t) - s_km(h, t))
    return np.quantile(difs, [.025, .975])


def qp4(nomes, testes, saida):
    resumo, comp, fam, mediana = [], [], [], []
    for ident in ['texto', 'regra', 'ast']:
        N = avisos(nomes, testes, ident)
        for agente, rotulo in [(1, 'agente'), (0, 'humano')]:
            g = N[N.agente_ == agente]
            resumo.append(dict(identidade=ident, grupo=rotulo, projetos=g.repo.nunique(), **D.resumo_km(g)))
        por = pd.DataFrame([dict(projeto=r, grupo=gr, **D.resumo_km(N[(N.repo == r) & (N.agente_ == a)]))
                            for r in nomes for a, gr in [(1, 'agente'), (0, 'humano')]])
        por = por[por.avisos > 0]
        for gr, x in por.groupby('grupo'):
            for col in ['pct_presentes', 's90', 's365']:
                lo, hi = ic_boot(x[col])
                mediana.append(dict(identidade=ident, grupo=gr, metrica=col, projetos=len(x), mediana=x[col].median(),
                                    ic_inf=lo, ic_sup=hi))
        linha = dict(identidade=ident, **comparar_curvas(N))
        for t in [90, 365]:
            a, h = N[N.agente_ == 1], N[N.agente_ == 0]
            lo, hi = boot_s(N, t)
            linha.update({f'dif_s{t}': s_km(a, t) - s_km(h, t), f'dif_s{t}_inf': lo, f'dif_s{t}_sup': hi})
        comp.append(linha)
        for f, x in N.groupby('familia'):
            fam.append(dict(identidade=ident, familia=f, avisos_agente=int(x.agente_.sum()),
                            avisos_humano=int((1 - x.agente_).sum()), **comparar_curvas(x)))
    pd.DataFrame(resumo).to_csv(saida / 'qp4_agregado.csv', index=False)
    pd.DataFrame(mediana).to_csv(saida / 'qp4_mediana_ic.csv', index=False)
    pd.DataFrame(comp).to_csv(saida / 'qp4_comparacao.csv', index=False)
    f = pd.DataFrame(fam)
    if 'p_cox' in f:
        f['p_cox_holm'] = f.groupby('identidade', group_keys=False).p_cox.apply(holm)
    f.to_csv(saida / 'qp4_familias.csv', index=False)


# ---------------------------------------------------------------- variantes

def incluidos():
    s = pd.read_csv(OUT / 'situacao.csv')
    return list(s[s.situacao == 'incluído'].projeto)


def rodar_variante(variante, nomes, saida_raiz):
    D.adocao_de = adocao_primeiro if variante == 'adocao_primeiro' else adocao_agente
    limpeza = dict(sem_meses_limpeza='sem_meses', subtracao_limpeza_a='a', subtracao_limpeza_b='b',
                   subtracao_limpeza_c='c').get(variante)
    # os deltas por commit não separam testes, então a subtração só existe com testes
    lados = ['com'] if variante.startswith('subtracao') else ['com', 'sem']
    for testes in lados:
        saida = Path(saida_raiz) / f'{variante}_{testes}_testes'
        saida.mkdir(parents=True, exist_ok=True)
        F, P = painel(nomes, testes, limpeza)
        P.to_csv(saida / 'painel.csv', index=False)
        qp1_testes(P, nomes, saida)
        segmentada(P, saida)
        if limpeza != 'sem_meses':                      # sem os meses o painel deixa de ser balanceado
            callaway(P, saida, influencia=variante == 'base')
            if variante == 'base':
                callaway_variavel(saida)
        if limpeza:
            intens = D.qp2_e_intensidade(F, nomes, testes, D.adocao_de)[3]
            spearman(P, intens, nomes, saida)
        else:
            intens = qp2(F, nomes, testes, saida)
            spearman(P, intens, nomes, saida)
            if variante != 'adocao_primeiro':           # alterações e avisos não dependem da data
                qp3_agentes(P, intens, nomes, testes, saida)
                qp4(nomes, testes, saida)
        print(f'{variante} {testes} testes: ok', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--so', nargs='*')
    ap.add_argument('--saida', default=str(OUT / 'analises' / 'inferencia'))
    ap.add_argument('--projetos', help='arquivo com a lista (uso interno)')
    a = ap.parse_args()
    nomes = open(a.projetos).read().split() if a.projetos else incluidos()
    todas = ['base', 'sem_pouco_python', 'integradores', 'adocao_primeiro', 'sem_meses_limpeza',
             'subtracao_limpeza_a', 'subtracao_limpeza_b', 'subtracao_limpeza_c']
    for v in a.so or todas:
        if v == 'integradores' and not a.projetos:
            alt = OUT / 'sens_integradores'
            lista = alt / 'incluidos.txt'
            lista.write_text('\n'.join(nomes))
            subprocess.run([sys.executable, __file__, '--so', v, '--saida', a.saida, '--projetos', str(lista)],
                           env=dict(os.environ, ESTUDO_SAIDA=str(alt), ESTUDO_CACHE=str(OUT / 'cache')), check=True)
            continue
        lista = nomes
        if v == 'sem_pouco_python':
            p = D.pouco_python(nomes)
            lista = list(p[~p.sai_na_sensibilidade].projeto)
        rodar_variante(v, lista, a.saida)


if __name__ == '__main__':
    main()
