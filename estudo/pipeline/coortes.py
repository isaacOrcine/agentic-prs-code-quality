"""Coortes de adoção e horizonte possível para Callaway e Sant'Anna com controles ainda não tratados.

ATT(g, t) exige, no mês t, algum projeto que ainda não adotou. Logo t é anterior à última coorte, e o
efeito e = t - g só existe para coortes com g + e < última coorte.
"""
import pandas as pd

from comum import OUT


def executar():
    s = pd.read_csv(OUT / 'situacao.csv')
    t = pd.read_csv(OUT / 'triagem.csv')
    nomes = s[s.situacao != 'excluído'].projeto
    g = pd.to_datetime(t[t.projeto.isin(nomes)].adocao).dt.to_period('M')
    coortes = g.value_counts().sort_index()
    coortes.rename_axis('mes_adocao').rename('projetos').reset_index().to_csv(OUT / 'coortes_adocao.csv', index=False)
    mes = coortes.index.map(lambda p: p.ordinal)
    ultima = mes.max()
    linhas = []
    for e in range(0, ultima - mes.min()):
        tratadas = coortes[(mes + e) < ultima]
        if not len(tratadas):
            break
        # controles no mês g + e: projetos com adoção posterior; o pior caso é o da coorte mais tardia
        controles = [int(coortes[mes > m + e].sum()) for m in mes if m + e < ultima]
        linhas.append(dict(meses_apos_adocao=e, coortes=len(tratadas), projetos_tratados=int(tratadas.sum()),
                           controles_min=min(controles), controles_max=max(controles)))
    pd.DataFrame(linhas).to_csv(OUT / 'horizonte_cs.csv', index=False)


if __name__ == '__main__':
    executar()
