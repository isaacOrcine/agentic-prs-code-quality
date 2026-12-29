"""Marca commits humanos de limpeza, com cada critério em coluna separada.

mensagem: lint, ruff, flake8, black, format ou style na mensagem (título e corpo marcados à parte).
config:   mudou a configuração de um linter ou formatador.
queda:    ao menos 20 avisos e 10% do projeto a menos, com SLOC mudando menos de 5%.
"""
import re
import tomllib
from configparser import ConfigParser

import pandas as pd

from acumulado import serie
from comum import git, ler_commits, pasta, repo_completo
from atribuir import ler_historico

PALAVRAS = re.compile(r'\b(lint\w*|ruff|flake8|black|format(?:ting|ted|ter)?|style)\b', re.I)
ARQ_LINTER = {'ruff.toml', '.ruff.toml', '.flake8', '.pylintrc', 'pylintrc'}
ARQ_MISTO = {'pyproject.toml', 'setup.cfg', 'tox.ini', '.pre-commit-config.yaml'}
FERRAMENTAS = ('ruff', 'black', 'flake8', 'pylint', 'isort')
ROBO_DEPENDENCIA = re.compile(r'dependabot|renovate|pyup|pre-commit-ci', re.I)
TITULO_DEPENDENCIA = re.compile(
    r'\((?:deps|deps-dev)\)|\bbump(?:s|ed)?\b.*\bfrom\b.*\bto\b|pre-commit (?:hooks? )?auto-?update'
    r'|\b(?:update|upgrade|bump)(?:s|d|ed)?\b.*\bdependenc', re.I)


def eh_atualizacao_de_dependencia(autor, email, titulo):
    return bool(ROBO_DEPENDENCIA.search(f'{autor} {email}') or TITULO_DEPENDENCIA.search(titulo))


def secoes_linter(arquivo, texto):
    """Só a parte do arquivo que configura linters, para não marcar mudanças de dependências."""
    try:
        if arquivo == 'pyproject.toml':
            tool = tomllib.loads(texto).get('tool', {})
            return repr({k: tool[k] for k in FERRAMENTAS if k in tool})
        if arquivo == '.pre-commit-config.yaml':
            blocos = re.split(r'(?m)^\s*- repo:', texto)
            return '\n'.join(l for b in blocos if any(f in b for f in FERRAMENTAS)
                             for l in b.splitlines() if not l.strip().startswith('rev:'))
        cp = ConfigParser(interpolation=None, strict=False)
        cp.read_string(texto)
        return repr({s: dict(cp[s]) for s in cp.sections() if any(f in s for f in FERRAMENTAS)})
    except Exception:
        return texto


def mudou_config(repo, lista):
    for st, velho, novo, antes, depois in lista:
        arq = novo.rsplit('/', 1)[-1]
        if arq in ARQ_LINTER and antes != depois:
            return True
        if arq in ARQ_MISTO:
            textos = [git(repo, 'cat-file', 'blob', b).decode('utf-8', 'replace') if b else '' for b in (antes, depois)]
            if secoes_linter(arq, textos[0]) != secoes_linter(arq, textos[1]):
                return True
    return False


def executar(nome):
    repo = repo_completo(nome)
    s = serie(nome)          # deltas por commit desde o início da janela
    h = ler_commits(nome)
    msg = ler_historico(nome).set_index('sha').msg.to_dict()
    humano = dict(zip(h.sha, ~h.is_agente))
    quem = dict(zip(h.sha, zip(h.autor, h.email)))
    linhas = []
    for t in s.commits.itertuples():
        if not humano.get(t.sha, False):
            continue
        titulo, _, corpo = msg[t.sha].partition('\n')
        r = dict(repo=nome, sha=t.sha, data=t.data, mes=t.data.strftime('%Y-%m'), titulo=titulo[:120],
                 msg_titulo=bool(PALAVRAS.search(titulo)), msg_corpo=bool(PALAVRAS.search(corpo)),
                 config=mudou_config(repo, s.mudancas[t.sha]),
                 queda=bool(t.d_avisos <= -20 and t.d_avisos <= -0.10 * t.avisos_antes
                            and abs(t.d_sloc) < 0.05 * t.sloc_antes),
                 d_avisos=t.d_avisos, d_complexidade=t.d_compl, d_sloc=t.d_sloc, d_satd=t.d_satd, d_cc=t.d_cc,
                 d_funcoes=t.d_nf, avisos_antes=t.avisos_antes)
        r['mensagem'] = r['msg_titulo'] or r['msg_corpo']
        r['dependencia'] = eh_atualizacao_de_dependencia(*quem[t.sha], titulo)
        if r['mensagem'] or r['config'] or r['queda']:
            linhas.append(r)
    pd.DataFrame(linhas, columns=['repo', 'sha', 'data', 'mes', 'titulo', 'msg_titulo', 'msg_corpo', 'mensagem',
                                  'config', 'queda', 'dependencia', 'd_avisos', 'd_complexidade', 'd_sloc', 'd_satd', 'd_cc',
                                  'd_funcoes', 'avisos_antes']).to_csv(pasta(nome) / 'limpezas.csv', index=False)
    return dict(commits=len(s.commits), limpezas=len(linhas), fecha_com_head=s.fecha)
