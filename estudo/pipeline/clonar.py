"""Clonagem em duas fases, só do branch padrão e sem tags.

triagem:  clone sem conteúdo de arquivos (blob:none), suficiente para atribuir e aplicar os critérios.
completo: clone com todo o histórico, só dos projetos que passaram na triagem.
Os clones do piloto (estudo/repos) são reaproveitados e nunca alterados.
"""
import fcntl
import os
import shutil
import subprocess

import pandas as pd

from comum import LIMITE_DOWNLOAD_GB, OUT, REPOS, REPOS_PILOTO, agora, chave

REGISTRO = OUT / 'downloads.csv'


def baixado_gb():
    return pd.read_csv(REGISTRO).bytes.sum() / 1e9 if REGISTRO.exists() else 0.0


def _tamanho(p):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs)


def _clonar(nome, destino, extra, tipo):
    if destino.exists():
        return
    if baixado_gb() >= LIMITE_DOWNLOAD_GB:
        raise RuntimeError(f'limite de download de {LIMITE_DOWNLOAD_GB} GB atingido')
    REPOS.mkdir(exist_ok=True)
    tmp = destino.with_name(destino.name + '.parcial')
    shutil.rmtree(tmp, ignore_errors=True)
    r = subprocess.run(['git', 'clone', '--single-branch', '--no-tags', '--no-checkout', *extra,
                        f'https://github.com/{nome}', str(tmp)], capture_output=True, text=True,
                       env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError('clone falhou: ' + r.stderr.strip()[-300:])
    linha = pd.DataFrame([dict(projeto=nome, tipo=tipo, bytes=_tamanho(tmp), quando=agora())])
    with open(OUT / '.downloads.lock', 'w') as trava:
        fcntl.flock(trava, fcntl.LOCK_EX)
        linha.to_csv(REGISTRO, mode='a', header=not REGISTRO.exists(), index=False)
    tmp.rename(destino)


def triagem(nome):
    if (REPOS_PILOTO / chave(nome)).exists() or (REPOS / chave(nome)).exists():
        return
    _clonar(nome, REPOS / f'{chave(nome)}__triagem', ['--filter=blob:none'], 'triagem')


def completo(nome):
    if (REPOS_PILOTO / chave(nome)).exists():
        return
    _clonar(nome, REPOS / chave(nome), [], 'completo')
    shutil.rmtree(REPOS / f'{chave(nome)}__triagem', ignore_errors=True)
