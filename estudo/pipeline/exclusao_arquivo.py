"""Sensibilidade da QP4: exclusão de arquivo como remoção (principal) ou como censura.

Principal (artigo, 3.2): o aviso é removido quando a contagem do par cai ou o arquivo é apagado.
Censura: a exclusão do arquivo encerra a observação na data dela, sem evento; só a correção é evento.

Grava em out_completo/analises/inferencia/:
  qp4_exclusoes.csv   eventos que são exclusões, por grupo, e os 3 projetos que mais contribuem
  qp4_censura.csv     razão de riscos, S(90) e S(365), evento contra censura
  qp4_autoria.csv     fração removida por agente, com e sem as exclusões
  casos_citados.csv   números dos dois casos citados no relatório (AutoGPT e dropseed/plain)
IC95% percentil, reamostrando repositórios (1.000, semente 42).
"""
import numpy as np
import pandas as pd

import inferencia as I
from comum import OUT, SEMENTE, ler_commits, pasta
from efeitos import cox_boot

INF = OUT / 'analises' / 'inferencia'
GRUPOS = [(1, 'agente'), (0, 'humano')]
COMMIT_PLAIN = '369353f9'


def exclusoes(N, testes, identidade):
    linhas = []
    for g, grupo in GRUPOS:
        x = N[N.agente_ == g]
        eventos = x[x.removido == 1]
        ex = eventos[eventos.como == 'arquivo removido']
        base = dict(testes=testes, identidade=identidade, grupo=grupo)
        linhas.append(dict(base, recorte='total', projeto='', avisos=len(x), eventos=len(eventos), exclusoes=len(ex),
                           pct_dos_eventos=100 * len(ex) / len(eventos), pct_das_exclusoes=100.0,
                           projetos_com_exclusao=ex.repo.nunique()))
        for i, (projeto, n) in enumerate(ex.repo.value_counts().head(3).items(), 1):
            ev = int((eventos.repo == projeto).sum())
            linhas.append(dict(base, recorte=f'{i}º projeto', projeto=projeto, avisos=int((x.repo == projeto).sum()),
                               eventos=ev, exclusoes=n, pct_dos_eventos=100 * n / ev, pct_das_exclusoes=100 * n / len(ex)))
    return linhas


def censura(N, testes, identidade):
    linhas = []
    for versao, x in [('evento', N), ('censura', N.assign(removido=(N.como == 'aviso corrigido').astype(int)))]:
        hr, lo, hi = cox_boot(x)
        r = dict(testes=testes, identidade=identidade, versao=versao, razao_de_riscos=hr, rr_inf=lo, rr_sup=hi)
        a, h = x[x.agente_ == 1], x[x.agente_ == 0]
        for t in [90, 365]:
            d_lo, d_hi = I.boot_s(x, t)
            r.update({f's{t}_agente': I.s_km(a, t), f's{t}_humano': I.s_km(h, t),
                      f'dif_s{t}': I.s_km(a, t) - I.s_km(h, t), f'dif_s{t}_inf': d_lo, f'dif_s{t}_sup': d_hi})
        linhas.append(r)
    return linhas


def autoria(N, testes, identidade):
    """Fração das remoções feitas por commit de agente, por grupo de quem introduziu; diferença agente − humano."""
    linhas = []
    for versao, ev in [('com exclusões', N[N.removido == 1]), ('só correções', N[N.como == 'aviso corrigido'])]:
        ev = ev.assign(por=(ev.removido_por_agente.astype(str) == 'True').astype(int))
        t = ev.groupby(['repo', 'agente_']).por.agg(['sum', 'size']).unstack(fill_value=0)
        num = np.array([t['sum'].get(g, 0 * t['size'].iloc[:, 0]) for g, _ in GRUPOS], dtype=float)
        den = np.array([t['size'].get(g, 0 * t['size'].iloc[:, 0]) for g, _ in GRUPOS], dtype=float)
        idx = np.random.default_rng(SEMENTE).integers(0, len(t), (I.B, len(t)))
        with np.errstate(invalid='ignore', divide='ignore'):
            boot = 100 * num[:, idx].sum(2) / den[:, idx].sum(2)          # 2 grupos x B
        est = 100 * num.sum(1) / den.sum(1)
        r = dict(testes=testes, identidade=identidade, versao=versao)
        for k, (_, grupo) in enumerate(GRUPOS):
            lo, hi = np.nanquantile(boot[k], [.025, .975])
            r.update({grupo: est[k], f'{grupo}_inf': lo, f'{grupo}_sup': hi, f'remocoes_{grupo}': int(den[k].sum())})
        lo, hi = np.nanquantile(boot[0] - boot[1], [.025, .975])
        r.update(diferenca=est[0] - est[1], dif_inf=lo, dif_sup=hi, projetos=len(t))
        # unidade principal do estudo: o projeto (só entram na diferença os que têm remoção nos dois grupos)
        por = (100 * ev.groupby(['repo', 'agente_']).por.mean()).unstack()
        par = por.dropna()
        dif = par[1] - par[0]
        lo, hi = I.ic_boot(dif)
        r.update(mediana_proj_agente=por[1].median(), mediana_proj_humano=por[0].median(), projetos_pareados=len(par),
                 mediana_dif_pareada=dif.median(), par_inf=lo, par_sup=hi,
                 media_dif_pareada=dif.mean(), projetos_agente_acima=int((dif > 0).sum()),
                 projetos_humano_acima=int((dif < 0).sum()))
        linhas.append(r)
    return linhas


def casos():
    """Números dos casos descritos em texto no relatório."""
    linhas = []
    nome = 'Significant-Gravitas/AutoGPT'
    h = ler_commits(nome)
    for c in h[(h.fonte == 'aidev') & h.assinatura.notna() & (h.assinatura != h.agente)].itertuples():
        pr = c.titulo.rsplit('(#', 1)[1].rstrip(')')
        linhas.append(dict(caso='discordancia', projeto=nome, sha=c.sha, pr=int(pr), aidev=c.agente,
                           assinatura=c.assinatura))
    nome = 'dropseed/plain'
    r = dict(caso='identidade', projeto=nome)
    for ident in ['texto', 'regra', 'ast']:
        N = I.avisos([nome], 'com', ident)
        humanos = N[N.agente_ == 0]
        do_commit = humanos[humanos.sha.str.startswith(COMMIT_PLAIN)]
        r.update({'sha': do_commit.sha.iloc[0] if len(do_commit) else r.get('sha'),
                  f'commit_{ident}': len(do_commit), f'humanos_{ident}': len(humanos)})
    linhas.append(r)
    pd.DataFrame(linhas).to_csv(INF / 'casos_citados.csv', index=False)


def main():
    nomes = I.incluidos()
    ex, ce, au = [], [], []
    for testes in ['com', 'sem']:
        for identidade in ['texto', 'regra', 'ast']:
            N = I.avisos(nomes, testes, identidade)
            ex += exclusoes(N, testes, identidade)
            ce += censura(N, testes, identidade)
            au += autoria(N, testes, identidade)
            print(testes, identidade, 'ok', flush=True)
    pd.DataFrame(ex).to_csv(INF / 'qp4_exclusoes.csv', index=False)
    pd.DataFrame(ce).to_csv(INF / 'qp4_censura.csv', index=False)
    pd.DataFrame(au).to_csv(INF / 'qp4_autoria.csv', index=False)
    casos()


if __name__ == '__main__':
    main()
