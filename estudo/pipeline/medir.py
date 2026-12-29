"""Medição mensal (notebook 03)."""
import pandas as pd

import cache
from comum import (adocao_de, arvore_py, candidato, data_git, git, gravar_json, head, ler_json, meses_da_janela,
                   pasta, repo_completo)


def snapshots(repo, sha_head, fronteiras):
    linhas = []
    for f in fronteiras:
        sha = git(repo, 'rev-list', '-1', '--first-parent', f'--before={data_git(f)}', sha_head).decode().strip()
        if not sha:
            continue
        mes = (f - pd.DateOffset(months=1)).strftime('%Y-%m')
        linhas += [(mes, sha, caminho, blob) for caminho, blob in arvore_py(repo, sha)]
    return pd.DataFrame(linhas, columns=['mes', 'sha', 'arquivo', 'blob'])


def tabela_de_blobs(dados, blobs):
    med, avisos = {}, []
    for b in blobs:
        rec = dados[b]
        m = med.setdefault(b, {})
        if rec['erro_ruff']:
            m['erro_sintaxe'] = True
        m.update(rec['m'])
        avisos += [(b, c, row, texto) for c, row, texto, _ in rec['av']]
    df = pd.DataFrame.from_dict(med, orient='index').rename_axis('blob').reset_index()
    for col in ['sloc', 'n_funcoes', 'cc_media', 'cc_max', 'cc_total']:
        if col not in df:
            df[col] = float('nan')
    av = pd.DataFrame(sorted(avisos, key=lambda a: a[0]), columns=['blob', 'regra', 'linha', 'texto'])
    df['avisos'] = df.blob.map(av.blob.value_counts()).fillna(0).astype(int)
    compl = av[av.regra.str.match(r'C901|PLR09')]
    df['avisos_complexidade'] = df.blob.map(compl.blob.value_counts()).fillna(0).astype(int)
    return df, av


def executar(nome):
    repo = repo_completo(nome)
    adocao = adocao_de(nome)
    # a janela cobre também a sensibilidade em que a adoção é o primeiro PR do AIDev
    inicio = min(adocao, pd.Timestamp(candidato(nome).primeiro))
    snap = snapshots(repo, head(nome), meses_da_janela(inicio))
    dados = cache.obter(repo, snap.blob.unique())
    med, avisos = tabela_de_blobs(dados, list(snap.blob.unique()))
    tab = snap.merge(med, on='blob')
    tab.to_parquet(pasta(nome) / 'arquivos_mensais.parquet')
    avisos.to_parquet(pasta(nome) / 'avisos_por_blob.parquet')

    res = ler_json(pasta(nome) / 'atribuicao.json')
    mes_base = (adocao - pd.DateOffset(months=1)).strftime('%Y-%m')
    if tab[tab.mes == mes_base].sloc.sum() == 0 and 'sem Python suficiente' not in res['motivos']:
        res['motivos'].append('sem Python suficiente')
        gravar_json(pasta(nome) / 'atribuicao.json', res)
    return dict(meses=int(snap.mes.nunique()), linhas=len(snap), blobs=int(snap.blob.nunique()))
