"""Compara um projeto refeito a partir de um clone novo com os números dos clones antigos.

    python comparar_reclone.py NewFuture/DDNS <saida_do_reclone>
"""
import io
import sys
from pathlib import Path

import pandas as pd

from comum import ESTUDO, OUT, chave

nome, novo = sys.argv[1], Path(sys.argv[2]) / 'projetos' / chave(sys.argv[1])
antigo, lote = ESTUDO / 'out' / chave(nome), OUT / 'projetos' / chave(nome)
res = []


def registrar(item, ref, igual):
    res.append(dict(projeto=nome, item=item, referencia=ref, igual=bool(igual)))


for arq in ['log.txt', 'commits_atribuidos.csv', 'alteracoes.csv', 'avisos_introduzidos.csv']:
    registrar(arq, 'estudo/out', (antigo / arq).read_bytes() == (novo / arq).read_bytes())
for arq in ['arquivos_mensais.parquet', 'avisos_por_blob.parquet']:
    registrar(arq, 'estudo/out', pd.read_parquet(antigo / arq).equals(pd.read_parquet(novo / arq)[pd.read_parquet(antigo / arq).columns]))
regra = pd.read_csv(ESTUDO / 'out' / 'sens_avisos_introduzidos_regra.csv')
meu = pd.read_csv(io.StringIO(pd.read_csv(novo / 'sens_avisos_regra.csv').to_csv(index=False)))
registrar('sens_avisos_regra.csv', 'estudo/out (04b)', regra[regra.repo == nome].reset_index(drop=True).equals(meu))
# etapas que os notebooks não têm: comparar com o lote anterior (clone antigo)
for arq in ['sens_avisos_ast.csv', 'cruzamento_ast.csv']:
    registrar(arq, 'lote 1', (lote / arq).read_bytes() == (novo / arq).read_bytes())
for arq, cols in [('duplicacao.csv', ['mes', 'testes', 'arquivos', 'linhas', 'linhas_duplicadas', 'clones']),
                  ('limpezas.csv', ['sha', 'mensagem', 'config', 'queda', 'd_avisos'])]:
    registrar(arq, 'lote 1', pd.read_csv(lote / arq)[cols].equals(pd.read_csv(novo / arq)[cols]))
t = pd.DataFrame(res)
t.to_csv(OUT / 'reclone.csv', index=False)
print(t.to_string(index=False))
