"""Medição de blobs .py com cache por hash, compartilhado pelo estudo inteiro.

Cada blob é medido uma vez: Ruff (regra, linha, texto, identidade AST), Radon e SATD, como nos
notebooks 03 e 04. O nome do banco carrega as versões das ferramentas.
"""
import ast
import io
import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import tokenize
import zlib
from importlib.metadata import version

from radon.complexity import cc_visit
from radon.raw import analyze

from comum import CACHE, RUFF_IGNORE, RUFF_SELECT, SATD, ler_blobs

VERSAO = f'ruff{version("ruff")}_radon{version("radon")}_py{sys.version_info[0]}{sys.version_info[1]}_v1'
LOTE = 1000
LIMITE_BLOB_S = 60
REGRAS_DE_FUNCAO = ('C901', 'PLR09')
novos_medidos = 0


def _banco():
    CACHE.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(CACHE / f'blobs_{VERSAO}.sqlite', timeout=600)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('CREATE TABLE IF NOT EXISTS blobs(sha TEXT PRIMARY KEY, dados BLOB)')
    return con


class _Estouro(Exception):
    pass


def _alarme(*_):
    raise _Estouro()


def _sloc_fallback(src):   # notebook 04
    try:
        return analyze(src).sloc
    except Exception:
        return sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith('#'))


def _metricas(src):        # notebook 03
    m = {}
    try:
        blocos = cc_visit(src)
        cc = [x.complexity for x in blocos]
        m['sloc'] = analyze(src).sloc
        m['n_funcoes'] = len(cc)
        m['cc_media'] = sum(cc) / len(cc) if cc else 0.0
        m['cc_max'] = max(cc, default=0)
        m['cc_total'] = sum(cc)
    except _Estouro:
        raise
    except Exception:
        m['erro_sintaxe'] = True
    satd = 0
    try:
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type == tokenize.COMMENT and SATD.search(t.string):
                satd += 1
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    m['satd'] = satd
    return m


class _Indice:
    """Para cada linha, o menor comando que a contém e o nome qualificado do escopo."""

    def __init__(self, src):
        self.comandos = []
        try:
            self._visitar(ast.parse(src), '')
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            self.comandos = []

    def _visitar(self, no, escopo):
        for filho in ast.iter_child_nodes(no):
            nome = escopo
            if isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                nome = f'{escopo}.{filho.name}' if escopo else filho.name
            if isinstance(filho, (ast.stmt, ast.excepthandler)):
                ini = min([filho.lineno] + [d.lineno for d in getattr(filho, 'decorator_list', [])])
                self.comandos.append((ini, filho.end_lineno, filho, nome))
            self._visitar(filho, nome)

    def identidade(self, regra, linha, texto):
        if regra.startswith('ERA') or texto.startswith('#') or not self.comandos:
            return 'T:' + ''.join(texto.split())
        cont = [c for c in self.comandos if c[0] <= linha <= c[1]]
        if not cont:
            return 'T:' + ''.join(texto.split())
        ini, fim, no, escopo = min(cont, key=lambda c: (c[1] - c[0], -c[0]))
        if regra.startswith(REGRAS_DE_FUNCAO):
            return 'F:' + escopo
        # comando composto: só o cabeçalho, para que editar o corpo não troque a identidade
        corpo = {k: getattr(no, k) for k in ('body', 'orelse', 'handlers', 'finalbody', 'cases') if getattr(no, k, None)}
        for k in corpo:
            setattr(no, k, [])
        try:
            dump = ast.dump(no, annotate_fields=False, include_attributes=False)
        finally:
            for k, v in corpo.items():
                setattr(no, k, v)
        return f'A:{escopo}:{zlib.crc32(dump.encode()):08x}:{len(dump)}'


def _medir(conteudo):
    with tempfile.TemporaryDirectory() as tmp:
        for b, src in conteudo.items():
            with open(os.path.join(tmp, b + '.py'), 'w', encoding='utf-8') as f:
                f.write(src)
        r = subprocess.run([sys.executable, '-m', 'ruff', 'check', '--isolated', '--no-cache', '--exit-zero',
                            '--output-format', 'json', '--select', RUFF_SELECT, '--ignore', RUFF_IGNORE, tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError('Ruff falhou: ' + r.stderr[:300])
        achados = json.loads(r.stdout or '[]')
    sintaxe, brutos = set(), {b: [] for b in conteudo}
    for a in achados:
        b = os.path.basename(a['filename'])[:-3]
        if a['code'] is None:
            sintaxe.add(b)
            continue
        brutos[b].append((a['code'], a['location']['row']))
    signal.signal(signal.SIGALRM, _alarme)
    res = {}
    for b, src in conteudo.items():
        linhas = src.splitlines()
        av = [[c, row, linhas[row - 1].strip() if 0 < row <= len(linhas) else ''] for c, row in brutos[b]]
        rec = {'erro_ruff': b in sintaxe}
        signal.alarm(LIMITE_BLOB_S)
        try:
            rec['m'] = _metricas(src)
            rec['sloc04'] = _sloc_fallback(src)
            ind = _Indice(src) if av else None
            for a in av:
                a.append(ind.identidade(*a))
        except _Estouro:
            rec['m'], rec['sloc04'], rec['estouro'] = {'erro_sintaxe': True, 'satd': 0}, 0, True
            for a in av:
                if len(a) == 3:
                    a.append('T:' + ''.join(a[2].split()))
        finally:
            signal.alarm(0)
        rec['av'] = av        # [regra, linha, texto, identidade AST]
        res[b] = rec
    return res


def obter(repo, blobs):
    """dict blob -> registro, medindo só o que ainda não está no cache."""
    global novos_medidos
    blobs = sorted(set(blobs))
    con = _banco()
    res = {}

    def carregar(lista):
        for i in range(0, len(lista), 900):
            parte = lista[i:i + 900]
            q = f'SELECT sha, dados FROM blobs WHERE sha IN ({",".join("?" * len(parte))})'
            for sha, d in con.execute(q, parte):
                res[sha] = json.loads(zlib.decompress(d))

    carregar(blobs)
    faltam = [b for b in blobs if b not in res]
    for i in range(0, len(faltam), LOTE):
        medidos = _medir(ler_blobs(repo, faltam[i:i + LOTE]))
        with con:
            con.executemany('INSERT OR IGNORE INTO blobs VALUES (?,?)',
                            [(b, zlib.compress(json.dumps(r).encode())) for b, r in medidos.items()])
        res.update(medidos)
        novos_medidos += len(medidos)
    con.close()
    return res
