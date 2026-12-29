"""Orquestra as etapas por projeto: retomável, com marcas, timeouts, log de erros e tempos.

    python rodar.py --projetos a/b c/d           # ou --lista arquivo.txt, ou --todos
    python rodar.py --todos --paralelo 4

Uma etapa concluída (marca .ok_<etapa>) nunca é refeita. Projetos excluídos param na etapa que os excluiu.
"""
import argparse
import importlib
import json
import os
import resource
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import pandas as pd

import candidatos as mod_candidatos
from comum import COLETA, FIM, LOGS, OUT, REPOS, agora, chave, gravar_json, ler_json, pasta

# (etapa, módulo, função, timeout em segundos)
ETAPAS = [
    ('triagem', 'clonar', 'triagem', 3600),
    ('log', 'extrair_log', 'executar', 900),
    ('atribuicao', 'atribuir', 'executar', 3600),
    ('clone', 'clonar', 'completo', 7200),
    ('medicao', 'medir', 'executar', 6 * 3600),
    ('rastreamento', 'rastrear', 'executar', 6 * 3600),
    ('identidade', 'identidade', 'executar', 6 * 3600),
    ('limpezas', 'limpezas', 'executar', 6 * 3600),
    ('duplicacao', 'duplicacao', 'executar', 8 * 3600),
    ('verificacoes', 'verificacoes', 'executar', 1800),
]
TRAVA = Lock()


def worker(etapa, nome):
    _, modulo, funcao, _ = next(e for e in ETAPAS if e[0] == etapa)
    t = time.time()
    extra = getattr(importlib.import_module(modulo), funcao)(nome) or {}
    pico = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6      # macOS informa em bytes
    import cache
    gravar_json(pasta(nome) / f'.ok_{etapa}', dict(segundos=round(time.time() - t, 2), pico_mb=round(pico),
                blobs_medidos=cache.novos_medidos, coleta=str(COLETA), fim=str(FIM), quando=agora(), **extra))


def excluido(nome):
    a = ler_json(pasta(nome) / 'atribuicao.json')
    if a and a['motivos']:
        return a['motivos']
    falha = ler_json(pasta(nome) / 'falha.json')
    return [falha['motivo']] if falha else []


def projeto(nome):
    (pasta(nome) / 'falha.json').unlink(missing_ok=True)      # falhas anteriores são tentadas de novo
    for etapa, _, _, limite in ETAPAS:
        if excluido(nome):
            break
        marca = pasta(nome) / f'.ok_{etapa}'
        if marca.exists():
            m = ler_json(marca)
            if (m['coleta'], m['fim']) != (str(COLETA), str(FIM)):
                sys.exit(f'{nome}: {etapa} foi feita com outra coleta/fim; apague a pasta do projeto para refazer')
            continue
        log = LOGS / f'{chave(nome)}__{etapa}.log'
        try:
            with open(log, 'w') as saida:
                r = subprocess.run([sys.executable, __file__, '--worker', etapa, nome], stdout=saida,
                                   stderr=subprocess.STDOUT, timeout=limite)
            erro = None if r.returncode == 0 else (log.read_text().strip().splitlines() or ['?'])[-1]
        except subprocess.TimeoutExpired:
            erro = f'timeout de {limite} s'
        if erro:
            if 'clone falhou' in erro and ('not found' in erro or 'could not read Username' in erro):
                motivo = 'repositório indisponível'
            elif 'clone falhou' in erro:
                motivo = 'clone falhou'
            else:
                motivo = f'erro na etapa {etapa}'
            gravar_json(pasta(nome) / 'falha.json', dict(motivo=motivo, etapa=etapa, erro=erro))
            with TRAVA, open(OUT / 'erros.log', 'a') as f:
                f.write(f'{agora()}\t{nome}\t{etapa}\t{erro}\n')
            break
        print(f'{nome}: {etapa} ok ({ler_json(marca)["segundos"]} s)', flush=True)
    if excluido(nome):
        shutil.rmtree(REPOS / f'{chave(nome)}__triagem', ignore_errors=True)
        print(f'{nome}: excluído ({"; ".join(excluido(nome))})', flush=True)


def tabelas(nomes_todos):
    """Funil, exclusões, verificações e tempos de tudo o que já rodou."""
    excl, ver, tempos, situ = [], [], [], []
    for nome in nomes_todos:
        p = OUT / 'projetos' / chave(nome)
        if not p.exists():
            continue
        m = excluido(nome)
        falha = ler_json(p / 'falha.json') or {}
        concluido = (p / '.ok_verificacoes').exists() and not m
        situ.append(dict(projeto=nome, situacao='excluído' if m else 'incluído' if concluido else 'pendente'))
        if m:
            excl.append(dict(projeto=nome, motivo=m[0], todos_os_motivos='; '.join(m), detalhe=falha.get('erro', '')))
        if (p / 'verificacoes.json').exists():
            ver.append(ler_json(p / 'verificacoes.json'))
        for etapa, *_ in ETAPAS:
            x = ler_json(p / f'.ok_{etapa}')
            if x:
                tempos.append(dict(projeto=nome, etapa=etapa, **{k: v for k, v in x.items()
                                                                if k not in ('coleta', 'fim')}))
    pd.DataFrame(situ, columns=['projeto', 'situacao']).to_csv(OUT / 'situacao.csv', index=False)
    pd.DataFrame(excl, columns=['projeto', 'motivo', 'todos_os_motivos', 'detalhe']).to_csv(OUT / 'exclusoes.csv', index=False)
    pd.DataFrame(ver).to_csv(OUT / 'verificacoes.csv', index=False)
    pd.DataFrame(tempos).to_csv(OUT / 'tempos.csv', index=False)
    resumos_sensibilidade([r['projeto'] for r in situ if r['situacao'] == 'incluído'])


def resumos_sensibilidade(incluidos):
    """AST x texto (aviso a aviso) e limpezas por critério, por projeto."""
    ast_, limp = [], []
    for nome in incluidos:
        p = OUT / 'projetos' / chave(nome)
        c = pd.read_csv(p / 'cruzamento_ast.csv')
        r = pd.read_csv(p / 'reclassificacao.csv')
        texto, por_ast = c.como_texto.notna(), c.como_ast.notna()
        funcao = r.regra.str.match(r'C901|PLR09')
        ast_.append(dict(projeto=nome, avisos=len(c), removido_nos_dois=int((texto & por_ast).sum()),
                         so_texto=int((texto & ~por_ast).sum()), so_ast=int((~texto & por_ast).sum()),
                         presente_nos_dois=int((~texto & ~por_ast).sum()),
                         corrigidos_texto=len(r), mantidos_pela_ast=int(r.mantido_por_ast.sum()),
                         mantidos_comando_identico=int((r.mantido_por_ast & ~funcao).sum()),
                         mantidos_regra_de_funcao=int((r.mantido_por_ast & funcao).sum()),
                         mantidos_por_so_regra=int(r.mantido_por_regra.sum())))
        x = pd.read_csv(p / 'limpezas.csv')
        limp.append(dict(projeto=nome, commits_marcados=len(x), mensagem=int(x.mensagem.sum()),
                         mensagem_titulo=int(x.msg_titulo.sum()),
                         mensagem_sem_mudar_avisos=int((x.mensagem & (x.d_avisos == 0)).sum()),
                         mensagem_bump_de_dependencia=int((x.mensagem & x.titulo.str.contains(r'bump|\(deps', case=False)).sum()),
                         config=int(x.config.sum()), queda=int(x.queda.sum())))
    pd.DataFrame(ast_).to_csv(OUT / 'sensibilidade_ast.csv', index=False)
    pd.DataFrame(limp).to_csv(OUT / 'limpezas_resumo.csv', index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--projetos', nargs='*')
    ap.add_argument('--lista')
    ap.add_argument('--todos', action='store_true')
    ap.add_argument('--paralelo', type=int, default=1)
    ap.add_argument('--coleta')
    ap.add_argument('--fim')
    ap.add_argument('--worker', nargs=2)
    a = ap.parse_args()
    if a.worker:
        try:
            worker(*a.worker)
        except Exception as e:
            traceback.print_exc()
            print(f'{type(e).__name__}: {e}'.replace('\n', ' '))
            sys.exit(1)
        return
    if (a.coleta and 'ESTUDO_COLETA' not in os.environ) or (a.fim and 'ESTUDO_FIM' not in os.environ):
        env = dict(os.environ, **{k: v for k, v in [('ESTUDO_COLETA', a.coleta), ('ESTUDO_FIM', a.fim)] if v})
        os.execve(sys.executable, [sys.executable, *sys.argv], env)
    LOGS.mkdir(parents=True, exist_ok=True)
    if not (OUT / 'candidatos.csv').exists():
        mod_candidatos.executar()
    todos = list(pd.read_csv(OUT / 'candidatos.csv').full_name)
    nomes = todos if a.todos else (a.projetos or open(a.lista).read().split() if (a.projetos or a.lista) else [])
    faltam = [n for n in nomes if n not in todos]
    if faltam:
        sys.exit(f'fora dos candidatos: {faltam}')
    with ThreadPoolExecutor(a.paralelo) as ex:
        list(ex.map(projeto, nomes))
    tabelas(todos)


if __name__ == '__main__':
    main()
