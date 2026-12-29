"""Gera out_completo/candidatos.csv com a mesma regra do notebook 01."""
import pandas as pd

from comum import DATA, OUT


def executar():
    repo = pd.read_parquet(DATA / 'repository.parquet')
    pr = pd.read_parquet(DATA / 'pull_request.parquet')
    aceitos = pr[pr.merged_at.notna()]
    py = repo[repo.language == 'Python']
    cont = aceitos[aceitos.repo_id.isin(py.id)].groupby('repo_id').agg(
        n_prs=('id', 'size'), primeiro=('merged_at', 'min'),
        agente=('agent', lambda s: s.value_counts().idxmax()))
    cand = cont[cont.n_prs >= 5].join(py.set_index('id')[['full_name', 'stars']])
    OUT.mkdir(parents=True, exist_ok=True)
    cand.to_csv(OUT / 'candidatos.csv')


if __name__ == '__main__':
    executar()
