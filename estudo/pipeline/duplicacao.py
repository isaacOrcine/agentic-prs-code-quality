"""Duplicação por mês com jscpd (versão fixada em package.json), com e sem arquivos de teste.

Métrica: linhas duplicadas / linhas de todos os arquivos .py. Parâmetros: 50 tokens e 5 linhas mínimas, modo mild;
os limites de tamanho do jscpd são elevados para nenhum arquivo ser pulado.
"""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from comum import PIPELINE, TESTE, gravar_json, ler_blobs, ler_json, pasta, repo_completo

JSCPD = PIPELINE / 'node_modules' / '.bin' / 'jscpd'
MIN_TOKENS, MIN_LINHAS = 50, 5


def rodar_jscpd(conteudo, arquivos):
    with tempfile.TemporaryDirectory() as tmp:
        fonte, saida = Path(tmp) / 'src', Path(tmp) / 'out'
        for caminho, blob in arquivos:
            destino = fonte / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(conteudo[blob], encoding='utf-8')
        r = subprocess.run([str(JSCPD), '--min-tokens', str(MIN_TOKENS), '--min-lines', str(MIN_LINHAS),
                            '--max-lines', '1000000', '--max-size', '100mb', '--mode', 'mild', '--format', 'python',
                            '--no-gitignore', '--reporters', 'json', '--output', str(saida), '--silent', '.'],
                           cwd=fonte, capture_output=True, text=True)
        relatorio = saida / 'jscpd-report.json'
        if not relatorio.exists():
            raise RuntimeError('jscpd falhou: ' + (r.stderr or r.stdout)[-300:])
        t = json.loads(relatorio.read_text())['statistics']['total']
    # o jscpd não conta arquivos abaixo do mínimo de tokens; o denominador usa todos os arquivos
    return dict(linhas=sum(len(conteudo[b].splitlines()) for _, b in arquivos), linhas_jscpd=t['lines'],
                linhas_duplicadas=t['duplicatedLines'], clones=t['clones'], arquivos_analisados=t['sources'])


def executar(nome):
    repo = repo_completo(nome)
    p = pasta(nome)
    f = pd.read_parquet(p / 'arquivos_mensais.parquet', columns=['mes', 'arquivo', 'blob'])
    feitos = ler_json(p / 'duplicacao_cache.json', {})
    linhas = []
    for mes, g in f.groupby('mes'):
        for testes in ['com', 'sem']:
            arquivos = sorted((a, b) for a, b in zip(g.arquivo, g.blob) if testes == 'com' or not TESTE.search(a))
            k = hashlib.sha1(repr((MIN_TOKENS, MIN_LINHAS, arquivos)).encode()).hexdigest()
            if k not in feitos:
                feitos[k] = (rodar_jscpd(ler_blobs(repo, sorted({b for _, b in arquivos})), arquivos) if arquivos
                             else dict(linhas=0, linhas_jscpd=0, linhas_duplicadas=0, clones=0, arquivos_analisados=0))
                gravar_json(p / 'duplicacao_cache.json', feitos)
            r = feitos[k]
            linhas.append(dict(repo=nome, mes=mes, testes=testes, arquivos=len(arquivos), **r,
                               pct_duplicado=100 * r['linhas_duplicadas'] / r['linhas'] if r['linhas'] else None))
    pd.DataFrame(linhas).to_csv(p / 'duplicacao.csv', index=False)
    return dict(execucoes=len(feitos))
