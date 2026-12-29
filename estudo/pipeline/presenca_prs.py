"""Para os PRs das classes (c) e (d): o Python que eles adicionaram chegou à principal? Em commit de quem?

Diagnóstico, não muda a atribuição. Linha = linha adicionada pelo PR (sem espaços nas pontas, com pelo menos
20 caracteres, sem repetição por arquivo), procurada no mesmo arquivo em duas fotos do first-parent: a de 30 dias
depois do merge e, se não estiver nela, a do corte. git blame --first-parent diz qual commit a trouxe; só conta
se esse commit for posterior à criação do PR. Renomeações não são seguidas, então é um piso.
Usa a lista de arquivos da API que investigar_prs.py deixou em cache.
"""
import pandas as pd

from comum import OUT, eh_py, git, head, ler_commits, repo_completo
from investigar_prs import DIA, SAIDA, api, paginas

MIN = 20


def blame(repo, sha, caminho):
    """{linha: commit mais antigo do first-parent que a explica} ou {} se o arquivo não existe."""
    try:
        bruto = git(repo, 'blame', '--first-parent', '--porcelain', sha, '--', caminho).decode('utf-8', 'replace')
    except RuntimeError:
        return {}
    mapa, atual = {}, None
    for l in bruto.split('\n'):
        if l.startswith('\t'):
            mapa.setdefault(l[1:].strip(), atual)
        elif len(l) >= 40 and l[:40].isalnum() and l[40:41] == ' ':
            atual = l[:40]
    return mapa


def adicionadas(patch):
    return {l[1:].strip() for l in patch.split('\n') if l.startswith('+') and len(l[1:].strip()) >= MIN}


def main():
    r = pd.read_csv(SAIDA)
    linhas, commits = [], []
    for nome, g in r[r.classe.isin(['c', 'd'])].groupby('projeto', sort=False):
        repo, h = repo_completo(nome), ler_commits(nome).set_index('sha')
        for p in g.itertuples():
            base = f'repos/{nome}/pulls/{p.pr}'
            ck = f'{nome.replace("/", "__")}_{p.pr}'
            criado = pd.Timestamp(api(base, ck)['corpo']['created_at'])
            fotos = [s for s in [h[h.data <= pd.Timestamp(p.data_merge) + 30 * DIA].sort_values('data').index[-1], head(nome)]]
            n = dict(agente=0, humano=0, ausente=0)
            arqs = [f for f in paginas(f'{base}/files', f'{ck}_files') if eh_py(f['filename']) and f.get('patch')]
            por_commit = {}
            for f in arqs:
                resto = adicionadas(f['patch'])
                for foto in fotos:
                    mapa = blame(repo, foto, f['filename'])
                    for linha in [x for x in resto if x in mapa]:
                        sha = mapa[linha]
                        if sha in h.index and h.data[sha] >= criado - DIA:
                            n['agente' if h.is_agente[sha] else 'humano'] += 1
                            por_commit[sha] = por_commit.get(sha, 0) + 1
                            resto = resto - {linha}
                n['ausente'] += len(resto)
            linhas.append(dict(projeto=nome, pr=p.pr, classe=p.classe, arquivos_py=len(arqs),
                               linhas_py=sum(n.values()), em_commit_de_agente=n['agente'],
                               em_commit_humano=n['humano'], nao_encontradas=n['ausente']))
            commits += [dict(projeto=nome, pr=p.pr, sha=s, linhas=q, is_agente=bool(h.is_agente[s]),
                             titulo=h.titulo[s]) for s, q in por_commit.items()]
        print(f'{nome}: {len(g)} PRs', flush=True)
    pd.DataFrame(linhas).to_csv(OUT / 'prs_presenca_principal.csv', index=False)
    pd.DataFrame(commits).to_csv(OUT / 'prs_presenca_commits.csv', index=False)


if __name__ == '__main__':
    main()
