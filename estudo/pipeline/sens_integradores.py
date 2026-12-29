"""Sensibilidade (limite superior): os commits contados como humanos que levaram à principal linhas dos PRs
(c) e (d) passam a ser de agente, todos, sem corte.

Monta out_completo/sens_integradores/ com uma árvore própria: os projetos afetados são copiados e
reatribuídos e rastreados de novo; os demais são atalhos para os originais. O cache de blobs é o mesmo.
"""
import os
import shutil
import subprocess
import sys

import pandas as pd

from comum import CACHE, OUT, PIPELINE, chave, ler_commits, ler_json

ALT = OUT / 'sens_integradores'


def commits_integradores():
    c = pd.read_csv(OUT / 'prs_presenca_commits.csv')
    c = c[~c.is_agente]
    pr = pd.read_csv(OUT / 'prs_nao_localizados.csv')[['projeto', 'pr', 'agente']]
    c = c.merge(pr, on=['projeto', 'pr'])
    # quando o commit traz PRs de agentes diferentes, fica o que trouxe mais linhas
    t = c.groupby(['projeto', 'sha', 'agente'], as_index=False).agg(linhas=('linhas', 'sum'), pr=('pr', 'first'))
    return t.sort_values(['linhas', 'agente'], ascending=[False, True]).drop_duplicates(['projeto', 'sha'])


def main():
    novos = commits_integradores()
    afetados = sorted(novos.projeto.unique())
    s = pd.read_csv(OUT / 'situacao.csv')
    incluidos = list(s[s.situacao == 'incluído'].projeto)

    shutil.rmtree(ALT, ignore_errors=True)
    (ALT / 'projetos').mkdir(parents=True)
    shutil.copy(OUT / 'candidatos.csv', ALT)
    base = pd.read_csv(OUT / 'prs_localizados_extra.csv')
    pd.concat([base, novos.assign(criterio='integrador')[base.columns]]).to_csv(ALT / 'prs_localizados_extra.csv', index=False)
    for n in incluidos:
        origem, destino = OUT / 'projetos' / chave(n), ALT / 'projetos' / chave(n)
        if n not in afetados:
            destino.symlink_to(origem)
            continue
        shutil.copytree(origem, destino)
        for e in ['atribuicao', 'rastreamento', 'identidade', 'limpezas', 'verificacoes']:
            (destino / f'.ok_{e}').unlink()

    env = dict(os.environ, ESTUDO_SAIDA=str(ALT), ESTUDO_CACHE=str(CACHE))
    r = subprocess.run([sys.executable, str(PIPELINE / 'rodar.py'), '--projetos', *afetados, '--paralelo', '3'],
                       env=env, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-2000:])

    linhas = []
    for n in afetados:
        a, d = (ler_json(x / 'projetos' / chave(n) / 'atribuicao.json') for x in (OUT, ALT))
        ca, cd = (pd.read_csv(x / 'projetos' / chave(n) / 'commits_atribuidos.csv') for x in (OUT, ALT))
        ia, idp = (pd.read_csv(x / 'projetos' / chave(n) / 'avisos_introduzidos.csv') for x in (OUT, ALT))
        linhas.append(dict(projeto=n, commits_reatribuidos=int((novos.projeto == n).sum()),
                           commits_agente=int(ca.is_agente.sum()), commits_agente_sens=int(cd.is_agente.sum()),
                           avisos_agente=int(ia.autor_agente.sum()), avisos_agente_sens=int(idp.autor_agente.sum()),
                           adocao=a['adocao'], adocao_sens=d['adocao'], motivos_sens='; '.join(d['motivos'])))
    pd.DataFrame(linhas).to_csv(OUT / 'sens_integradores_contagens.csv', index=False)
    print(pd.DataFrame(linhas).to_string(index=False))


if __name__ == '__main__':
    main()
