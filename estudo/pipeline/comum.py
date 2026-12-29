"""Configuração, constantes (copiadas dos notebooks) e utilidades comuns do pipeline."""
import json
import os
import re
import subprocess
import time
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings('ignore', category=SyntaxWarning)
warnings.filterwarnings('ignore', category=DeprecationWarning)

ESTUDO = Path(__file__).resolve().parents[1]
PIPELINE = ESTUDO / 'pipeline'
DATA = ESTUDO / 'data'
OUT = Path(os.environ.get('ESTUDO_SAIDA', ESTUDO / 'out_completo')).resolve()
PROJ = OUT / 'projetos'
CACHE = OUT / 'cache'
LOGS = OUT / 'logs'
REPOS_PILOTO = ESTUDO / 'repos'              # só leitura
REPOS = Path(os.environ.get('ESTUDO_REPOS', ESTUDO / 'repos_completo')).resolve()
if os.environ.get('ESTUDO_SEM_PILOTO'):      # ignora os clones antigos e clona de novo
    REPOS_PILOTO = REPOS / '_sem_piloto'

# parâmetros (rodar.py repassa aos processos filhos por variável de ambiente)
COLETA = pd.Timestamp(os.environ.get('ESTUDO_COLETA', '2026-10-27T09:16:51Z'))   # corte do histórico
FIM = pd.Timestamp(os.environ.get('ESTUDO_FIM', '2026-10-01T00:00:00Z'))         # observa até setembro de 2026
LIMITE_DOWNLOAD_GB = float(os.environ.get('ESTUDO_LIMITE_GB', '30'))

RUFF_SELECT = 'F,E,B,SIM,C90,PLE,PLW,PLR,PLC,ERA'
RUFF_IGNORE = 'E501,PLR2004,PLC0415'
EXCL = re.compile(r'(^|/)(\.venv|venv|env|site-packages|node_modules|vendor|third_party|build|dist|\.tox)/')
TESTE = re.compile(r'(?:^|/)(?:tests?|testing)/|(?:^|/)test_[^/]*\.py$|_test\.py$|(?:^|/)conftest\.py$')
SATD = re.compile(r'\b(TODO|FIXME|HACK|XXX)\b')
SEMENTE = 42
LIMITE_ARQUIVOS = 5000

# critérios de inclusão (artigo, 3.2) e as duas definições aprovadas
MIN_MESES_ANTES = 12
MIN_COMMITS_ANTES = 30
ADOCAO_MAXIMA = pd.Timestamp('2025-08-31T23:59:59Z')
MIN_MESES_OBSERVADOS = 12


def chave(nome):
    return nome.replace('/', '__')


def pasta(nome):
    p = PROJ / chave(nome)
    p.mkdir(parents=True, exist_ok=True)
    return p


def repo_completo(nome):
    """Clone com o conteúdo dos arquivos: o do piloto, se existir, ou o do estudo completo."""
    piloto = REPOS_PILOTO / chave(nome)
    return piloto if piloto.exists() else REPOS / chave(nome)


def repo_para_historico(nome):
    """Para log e árvores basta o clone de triagem (sem conteúdo de arquivos)."""
    r = repo_completo(nome)
    return r if r.exists() else REPOS / f'{chave(nome)}__triagem'


def git(repo, *args, entrada=None):
    r = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, input=entrada,
                       env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
    if r.returncode != 0:
        raise RuntimeError(f'git {args[0]}: ' + r.stderr.decode('utf-8', 'replace')[:300])
    return r.stdout


def data_git(ts):
    return ts.strftime('%Y-%m-%dT%H:%M:%SZ')


def head(nome):
    """Último commit do first-parent até a data de coleta (gravado por extrair_log)."""
    return (pasta(nome) / 'head.txt').read_text().strip()


def ler_blobs(repo, blobs):
    saida = git(repo, 'cat-file', '--batch', entrada=('\n'.join(blobs) + '\n').encode())
    conteudo, i = {}, 0
    while i < len(saida):
        fim = saida.index(b'\n', i)
        partes = saida[i:fim].decode().split()
        if partes[1] == 'missing':
            raise RuntimeError('blob ausente no clone: ' + partes[0])
        tam = int(partes[2])
        conteudo[partes[0]] = saida[fim + 1: fim + 1 + tam].decode('utf-8', 'replace')
        i = fim + 1 + tam + 1
    return conteudo


def eh_py(p):
    return p.endswith('.py') and not EXCL.search(p)


def arvore_py(repo, sha):
    """(caminho, blob) dos .py da árvore de um commit."""
    linhas = []
    for l in git(repo, 'ls-tree', '-r', '-z', sha).decode('utf-8', 'replace').split('\0'):
        if not l:
            continue
        meta, caminho = l.split('\t', 1)
        tipo, blob = meta.split()[1:3]
        if tipo == 'blob' and eh_py(caminho):
            linhas.append((caminho, blob))
    return linhas


def meses_da_janela(adocao):
    """Fronteiras (1º dia de cada mês, UTC): de 12 meses antes da adoção até FIM."""
    a = adocao.tz_convert('UTC')
    ini = pd.Timestamp(a.year, a.month, 1, tz='UTC') - pd.DateOffset(months=12)
    return list(pd.date_range(ini + pd.DateOffset(months=1), FIM, freq='MS', tz='UTC'))


def alteracoes_por_commit(repo, desde, ate):
    """Para cada commit do first-parent em desde..ate (do mais novo ao mais antigo), os arquivos alterados."""
    bruto = git(repo, 'log', '--first-parent', '-M', '--raw', '--no-abbrev', '--format=%x1e%H',
                f'{desde}..{ate}' if desde else ate).decode('utf-8', 'replace')
    mud = {}
    for rec in bruto.split('\x1e')[1:]:
        linhas = rec.strip().splitlines()
        sha, lista = linhas[0].strip(), []
        for l in linhas[1:]:
            if not l.startswith(':'):
                continue
            meta, *caminhos = l.split('\t')
            f = meta.split()
            antes, depois, st = f[2], f[3], f[4]
            velho = caminhos[0]
            novo = caminhos[1] if len(caminhos) > 1 else caminhos[0]
            lista.append((st[0], velho, novo, None if set(antes) == {'0'} else antes,
                          None if set(depois) == {'0'} else depois))
        mud[sha] = lista
    return mud


def candidatos():
    return pd.read_csv(OUT / 'candidatos.csv')


def candidato(nome):
    c = candidatos()
    return c[c.full_name == nome].iloc[0]


def ler_json(caminho, padrao=None):
    return json.loads(Path(caminho).read_text()) if Path(caminho).exists() else padrao


def gravar_json(caminho, obj):
    tmp = Path(str(caminho) + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    tmp.replace(caminho)


def ler_commits(nome):
    h = pd.read_csv(pasta(nome) / 'commits_atribuidos.csv')
    h['data'] = pd.to_datetime(h.data, utc=True)
    return h.sort_values('data').reset_index(drop=True)


# Adoção = primeiro commit atribuído a agente. Há duas convenções, herdadas dos notebooks (ver README).
def adocao_de(nome):
    """Instante do commit (notebooks 02 e 04): critérios de inclusão, rastreamento e verificações."""
    return pd.Timestamp(ler_json(pasta(nome) / 'atribuicao.json')['adocao_ts'])


def adocao_dia(nome):
    """Meia-noite UTC do dia (notebook 05): QP2 e intensidade nas descritivas."""
    return adocao_de(nome).normalize()


def agora():
    return time.strftime('%Y-%m-%dT%H:%M:%S')
