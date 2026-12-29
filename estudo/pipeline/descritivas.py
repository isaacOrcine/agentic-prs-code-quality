"""QP1 a QP4 descritivas (notebooks 05 e 06), com e sem testes.

Unidade principal: o projeto (arquivos *_mediana.csv, mediana entre projetos).
O agregado de todas as alterações (*_agregado.csv) é secundário.

    python descritivas.py                      # projetos incluídos em out_completo/situacao.csv
    python descritivas.py --projetos a/b c/d --saida ../out_completo/reproducao_piloto
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter

from comum import COLETA, OUT, TESTE, adocao_de, alteracoes_por_commit, candidatos, eh_py, head, ler_commits, pasta, repo_completo

AGI = 'MontrealAI/AGI-Alpha-Agent-v0'
MIN_PROJETOS_POR_AGENTE = 5      # QP3: abaixo disso o agente é só descritivo (ver README)
POUCO_PYTHON_SLOC = 1000
FAIXAS = [(-6, -2, '-6 a -2'), (0, 5, '0 a 5'), (6, 11, '6 a 11'), (12, 15, '12 a 15')]
METRICAS = {'avisos_kloc': 'Avisos por KLOC', 'cc_func': 'Complexidade média por função',
            'satd_kloc': 'SATD por KLOC', 'compl_kloc': 'Avisos de complexidade por KLOC',
            'dup_pct': '% de linhas duplicadas'}
curto = lambda n: n.split('/')[1]


def eh_teste(serie):
    return serie.str.contains(TESTE.pattern, regex=True)


def carregar(nomes, testes):
    F, D = [], []
    for n in nomes:
        a = adocao_de(n)
        f = pd.read_parquet(pasta(n) / 'arquivos_mensais.parquet')
        d = pd.read_csv(pasta(n) / 'duplicacao.csv')
        for t in (f, d):
            t['repo'] = n
            t['rel'] = (t.mes.str[:4].astype(int) * 12 + t.mes.str[5:].astype(int)) - (a.year * 12 + a.month)
        F.append(f[f.rel >= -12])
        D.append(d[(d.rel >= -12) & (d.testes == testes)])
    F, D = pd.concat(F, ignore_index=True), pd.concat(D, ignore_index=True)
    if testes == 'sem':
        F = F[~eh_teste(F.arquivo)]
    return F, D


def painel(F, D):
    P = F.groupby(['repo', 'rel']).agg(sloc=('sloc', 'sum'), avisos=('avisos', 'sum'),
                                       compl=('avisos_complexidade', 'sum'), satd=('satd', 'sum'),
                                       cc=('cc_total', 'sum'), nf=('n_funcoes', 'sum')).reset_index()
    P['avisos_kloc'] = P.avisos / P.sloc * 1000
    P['compl_kloc'] = P.compl / P.sloc * 1000
    P['satd_kloc'] = P.satd / P.sloc * 1000
    P['cc_func'] = P.cc / P.nf.replace(0, np.nan)
    return P.merge(D[['repo', 'rel', 'pct_duplicado']].rename(columns={'pct_duplicado': 'dup_pct'}),
                   on=['repo', 'rel'], how='left')


def qp1(P, nomes):
    linhas = []
    for y, rotulo in METRICAS.items():
        for repo in nomes:
            d = P[P.repo == repo]
            base = d[d.rel == -1][y]
            base = base.iloc[0] if len(base) else np.nan
            for lo, hi, faixa in FAIXAS:
                m = d[(d.rel >= lo) & (d.rel <= hi)][y].mean()
                var = (m / base - 1) * 100 if pd.notna(m) and base > 0 else np.nan
                linhas.append(dict(metrica=rotulo, projeto=repo, base_mes_menos_1=base, faixa=faixa,
                                   media_faixa=m, var_pct=var))
    longo = pd.DataFrame(linhas)
    med = longo.groupby(['metrica', 'faixa'], sort=False).var_pct.agg(
        mediana='median', q1=lambda s: s.quantile(.25), q3=lambda s: s.quantile(.75), projetos='count').reset_index()
    return longo, med


def toques(nome, testes, adocao_fn):
    repo = repo_completo(nome)
    h = ler_commits(nome)
    adocao = adocao_fn(nome)
    antes = h[h.data < adocao]
    mud = alteracoes_por_commit(repo, antes.iloc[-1].sha if len(antes) else None, head(nome))
    valido = lambda p: eh_py(p) and (testes == 'com' or not TESTE.search(p))
    pos = h[h.data >= adocao]
    return [(c, [novo for st, _, novo, *_ in mud.get(c.sha, []) if st != 'D' and valido(novo)])
            for c in pos.itertuples()]


def taxa(df, col):
    d = df[df.d_sloc > 0]
    return round(d[col].sum() / d.d_sloc.sum() * 1000, 1) if d.d_sloc.sum() else np.nan


def qp2_e_intensidade(F, nomes, testes, adocao_fn=adocao_de):
    linhas, pre_l, intens = [], [], []
    for repo in nomes:
        ag_path, hu_path, n_py, n_ag = {}, {}, 0, 0
        for c, py in toques(repo, testes, adocao_fn):
            if not py:
                continue
            n_py += 1; n_ag += int(c.is_agente)
            for p in py:
                (ag_path if c.is_agente else hu_path).setdefault(p, c.data)
        intens.append(dict(projeto=repo, commits_py=n_py, commits_agente=n_ag,
                           intensidade=round(n_ag / n_py, 3) if n_py else np.nan))
        f = F[F.repo == repo]
        pre = f[f.rel == -1].set_index('arquivo')
        ult = f.sort_values('rel').groupby('arquivo').tail(1).set_index('arquivo')
        for caminho, l in ult.iterrows():
            ag, hu = caminho in ag_path, caminho in hu_path
            if caminho in pre.index:
                b = pre.loc[caminho]
                grupo, tipo = ('A' if ag else ('H' if hu else 'U')), 'pre-existente'
                d = dict(d_sloc=l.sloc - b.sloc, d_avisos=l.avisos - b.avisos, d_cc=l.cc_total - b.cc_total)
            elif l.rel >= 0:
                grupo = 'A' if (ag and (not hu or ag_path[caminho] <= hu_path[caminho])) else 'H'
                tipo = 'novo'
                d = dict(d_sloc=l.sloc, d_avisos=l.avisos, d_cc=l.cc_total)
            else:
                continue
            linhas.append(dict(repo=repo, arquivo=caminho, tipo=tipo, grupo=grupo, **d))
        if len(f):
            ini = f[f.rel == f.rel.min()].set_index('arquivo'); fim = f[f.rel == -1].set_index('arquivo')
            comum = ini.index.intersection(fim.index)
            mud_ = comum[(fim.loc[comum, 'blob'] != ini.loc[comum, 'blob']).values]
            d = fim.loc[mud_, ['sloc', 'avisos', 'cc_total']] - ini.loc[mud_, ['sloc', 'avisos', 'cc_total']]
            d.columns = ['d_sloc', 'd_avisos', 'd_cc']; d['repo'] = repo
            pre_l.append(d)
    Q2 = pd.DataFrame(linhas, columns=['repo', 'arquivo', 'tipo', 'grupo', 'd_sloc', 'd_avisos', 'd_cc'])
    PRE = pd.concat(pre_l)
    sel = lambda t, g: Q2[(Q2.tipo == t) & (Q2.grupo == g)]
    grupos = [('Pré-adoção: alterados', PRE), ('Pós: existentes, só humanos (H)', sel('pre-existente', 'H')),
              ('Pós: existentes, tocados por agente (A)', sel('pre-existente', 'A')),
              ('Pós: novos, criados por humanos', sel('novo', 'H')), ('Pós: novos, criados por agente', sel('novo', 'A'))]
    agregado = pd.DataFrame([{'grupo': g, 'arquivos': len(d), 'KLOC adicionada': round(d[d.d_sloc > 0].d_sloc.sum() / 1000, 2),
                              'avisos novos por KLOC': taxa(d, 'd_avisos'), 'complexidade nova por KLOC': taxa(d, 'd_cc')}
                             for g, d in grupos])
    por_proj = pd.DataFrame([dict(projeto=r, grupo=g, arquivos=int((d.repo == r).sum()),
                                  kloc_adicionada=d[(d.repo == r) & (d.d_sloc > 0)].d_sloc.sum() / 1000,
                                  avisos_por_kloc=taxa(d[d.repo == r], 'd_avisos'),
                                  complexidade_por_kloc=taxa(d[d.repo == r], 'd_cc'))
                             for r in nomes for g, d in grupos])
    med = por_proj.groupby('grupo', sort=False)[['avisos_por_kloc', 'complexidade_por_kloc']].agg(['median', 'count'])
    med.columns = ['_'.join(c) for c in med.columns]
    sanidade = int(Q2[Q2.grupo == 'U'].d_avisos.sum())
    qp2_e_intensidade.Q2 = Q2          # tabela por arquivo, para a regressão de inferencia.py
    return agregado, por_proj, med.reset_index(), pd.DataFrame(intens), sanidade


def qp3(P, intens, nomes, testes):
    I = intens.set_index('projeto')
    base = P[P.rel == -1].set_index('repo')
    for y in METRICAS:
        fim = P[(P.rel >= 9) & (P.rel <= 12)].groupby('repo')[y].mean()
        I[f'var % {y}'] = ((fim / base[y].where(base[y] > 0) - 1) * 100).round(0)

    A = pd.concat([pd.read_csv(pasta(n) / 'alteracoes.csv') for n in nomes], ignore_index=True)
    N = pd.concat([pd.read_csv(pasta(n) / 'avisos_introduzidos.csv') for n in nomes], ignore_index=True)
    if testes == 'sem':
        A, N = A[~eh_teste(A.caminho)], N[~eh_teste(N.caminho)]
    novos = N.groupby(['repo', 'sha', 'caminho']).size().rename('novos').reset_index()
    A = A.merge(novos, on=['repo', 'sha', 'caminho'], how='left').fillna({'novos': 0})
    A['ator'] = np.where(A.autor_agente, A.agente, 'Humano')
    A['autor'] = np.where(A.autor_agente, 'agente', 'humano')
    A['d_sloc'] = (A.sloc_depois - A.sloc_antes).clip(lower=0)

    def taxas(por):
        t = A.groupby(por).agg(alteracoes=('novos', 'size'), avisos_novos=('novos', 'sum'),
                               kloc_adicionada=('d_sloc', lambda s: s.sum() / 1000))
        t['avisos novos por KLOC'] = (t.avisos_novos / t.kloc_adicionada.replace(0, np.nan)).round(1)
        return t

    agregado, por_proj = taxas('ator'), taxas(['repo', 'ator'])
    med = []
    for por in ['ator', 'autor']:
        t = taxas(['repo', por])
        m = t.groupby(level=por)['avisos novos por KLOC'].agg(mediana='median', projetos='count')
        med.append(m.rename_axis('ator_ou_autor'))
    return I.reset_index(), agregado, por_proj, pd.concat(med).reset_index()


def resumo_km(g):
    if not len(g):
        return dict(avisos=0, removidos=0)
    km = KaplanMeierFitter().fit(g.dias, g.removido)
    rem = g[g.removido == 1]
    return dict(avisos=len(g), removidos=len(rem), pct_presentes=100 * (1 - g.removido.mean()),
                s90=float(km.predict(90)), s365=float(km.predict(365)),
                mediana_dias_removidos=rem.dias.median() if len(rem) else np.nan,
                pct_corrigidos=100 * (rem.como == 'aviso corrigido').mean() if len(rem) else np.nan,
                pct_removidos_por_agente=100 * (rem.removido_por_agente.astype(str) == 'True').mean() if len(rem) else np.nan)


def qp4(nomes, testes):
    N = pd.concat([pd.read_csv(pasta(n) / 'avisos_introduzidos.csv') for n in nomes], ignore_index=True)
    if testes == 'sem':
        N = N[~eh_teste(N.caminho)]
    N['data'] = pd.to_datetime(N.data, utc=True, format='ISO8601')
    N['data_remocao'] = pd.to_datetime(N.data_remocao, utc=True, format='ISO8601')
    N['dias'] = ((N.data_remocao.fillna(COLETA) - N.data).dt.total_seconds() / 86400).clip(lower=0)
    N['removido'] = N.data_remocao.notna().astype(int)
    N['grupo'] = np.where(N.autor_agente, 'agente', 'humano')
    N['familia'] = N.regra.str.extract(r'^([A-Z]+)', expand=False)
    agregado = pd.DataFrame([dict(grupo=g, projetos=N[N.grupo == g].repo.nunique(), **resumo_km(N[N.grupo == g]))
                             for g in ['agente', 'humano']])
    por_proj = pd.DataFrame([dict(projeto=r, grupo=g, **resumo_km(N[(N.repo == r) & (N.grupo == g)]))
                             for r in nomes for g in ['agente', 'humano']])
    med = por_proj[por_proj.avisos > 0].drop(columns='projeto').groupby('grupo').median(numeric_only=True)
    med['projetos'] = por_proj[por_proj.avisos > 0].groupby('grupo').size()
    familias = N.groupby(['familia', 'grupo']).agg(avisos=('regra', 'size'), removidos=('removido', 'sum')).reset_index()
    return agregado, por_proj, med.reset_index(), familias


def agentes_comparaveis(nomes):
    """Projetos incluídos por agente principal no AIDev (coluna `agente` de candidatos.csv)."""
    c = candidatos()
    n = c[c.full_name.isin(nomes)].agente.value_counts()
    return pd.DataFrame(dict(agente=n.index, projetos=n.values, comparavel=n.values >= MIN_PROJETOS_POR_AGENTE))


def pouco_python(nomes):
    """SLOC de Python (com testes) no mês −1 de cada projeto."""
    linhas = []
    for n in nomes:
        a = adocao_de(n)
        f = pd.read_parquet(pasta(n) / 'arquivos_mensais.parquet', columns=['mes', 'sloc'])
        mes = (a - pd.DateOffset(months=1)).strftime('%Y-%m')
        sloc = int(f[f.mes == mes].sloc.sum())
        linhas.append(dict(projeto=n, sloc_mes_menos_1=sloc, sai_na_sensibilidade=sloc < POUCO_PYTHON_SLOC))
    return pd.DataFrame(linhas)


def gerar(nomes, saida, adocao_fn=adocao_de):
    for testes in ['com', 'sem']:
        d = Path(saida) / f'{testes}_testes'
        d.mkdir(parents=True, exist_ok=True)
        F, D = carregar(nomes, testes)
        P = painel(F, D)
        longo, med1 = qp1(P, nomes)
        agg2, proj2, med2, intens, sanidade = qp2_e_intensidade(F, nomes, testes, adocao_fn)
        I, agg3, proj3, med3 = qp3(P, intens, nomes, testes)
        agg4, proj4, med4, fam = qp4(nomes, testes)
        comp = agentes_comparaveis(nomes)
        med3['comparavel'] = med3.ator_ou_autor.isin([*comp[comp.comparavel].agente, 'Humano', 'agente', 'humano'])
        comp.to_csv(d / 'qp3_agentes_comparaveis.csv', index=False)
        P.to_csv(d / 'painel_mensal.csv', index=False)
        for nome, t, idx in [('qp1_por_projeto', longo, False), ('qp1_mediana', med1, False),
                             ('qp2_agregado', agg2, False), ('qp2_por_projeto', proj2, False), ('qp2_mediana', med2, False),
                             ('qp3_intensidade', I, False), ('qp3_agregado', agg3, True), ('qp3_por_projeto', proj3, True),
                             ('qp3_mediana', med3, False), ('qp4_agregado', agg4, False), ('qp4_por_projeto', proj4, False),
                             ('qp4_mediana', med4, False), ('qp4_familias', fam, False)]:
            t.to_csv(d / f'{nome}.csv', index=idx)
        pd.DataFrame([dict(soma_delta_avisos_u=sanidade)]).to_csv(d / 'qp2_sanidade.csv', index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--projetos', nargs='*')
    ap.add_argument('--saida', default=str(OUT / 'analises'))
    a = ap.parse_args()
    if a.projetos:
        nomes = a.projetos
    else:
        s = pd.read_csv(OUT / 'situacao.csv')
        nomes = list(s[s.situacao == 'incluído'].projeto)
    gerar(nomes, a.saida)
    p = pouco_python(nomes)
    p.to_csv(Path(a.saida) / 'pouco_python.csv', index=False)
    if p.sai_na_sensibilidade.any():
        gerar(list(p[~p.sai_na_sensibilidade].projeto), str(Path(a.saida) / 'sem_pouco_python'))
    sem = OUT / 'prs_nao_localizados_resumo.csv'
    if sem.exists():
        sem = pd.read_csv(sem)
        fora = set(sem[sem.sai_na_sensibilidade].projeto)
        if fora & set(nomes):
            gerar([n for n in nomes if n not in fora], str(Path(a.saida) / 'sem_prs_sem_explicacao'))
    if AGI in nomes:
        gerar([n for n in nomes if n != AGI], str(Path(a.saida) / 'sem_agi'))


if __name__ == '__main__':
    main()
