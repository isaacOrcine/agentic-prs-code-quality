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
from comum import COLETA, ESTUDO, FIM, LOGS, OUT, REPOS, agora, chave, gravar_json, ler_json, pasta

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


def projeto(nome, ate=None):
    (pasta(nome) / 'falha.json').unlink(missing_ok=True)      # falhas anteriores são tentadas de novo
    for etapa, _, _, limite in ETAPAS:
        if excluido(nome):
            break
        marca = pasta(nome) / f'.ok_{etapa}'
        if marca.exists():
            m = ler_json(marca)
            if (m['coleta'], m['fim']) != (str(COLETA), str(FIM)):
                sys.exit(f'{nome}: {etapa} foi feita com outra coleta/fim; apague a pasta do projeto para refazer')
            if etapa == ate:
                break
            continue
        log = LOGS / f'{chave(nome)}__{etapa}.log'
        try:
            with open(log, 'w') as saida:
                r = subprocess.run([sys.executable, __file__, '--worker', etapa, nome], stdout=saida,
                                   stderr=subprocess.STDOUT, timeout=limite)
            erro = None if r.returncode == 0 else (log.read_text().strip().splitlines() or ['?'])[-1]
        except subprocess.TimeoutExpired:
            erro = f'timeout de {limite} s'
        erro = erro and erro.replace(str(ESTUDO.parent) + '/', '')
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
        if etapa == ate:
            break
    if excluido(nome):
        shutil.rmtree(REPOS / f'{chave(nome)}__triagem', ignore_errors=True)
        (pasta(nome) / '.ok_triagem').unlink(missing_ok=True)      # o clone saiu; refazer se preciso
        print(f'{nome}: excluído ({"; ".join(excluido(nome))})', flush=True)


CRITERIOS = ['adocao', 'commits_12m_antes', 'meses_historico_antes', 'prs_aidev', 'prs_localizados',
             'max_arquivos_py', 'meses_observados']


def valores_dos_criterios(nome):
    """Valor real de cada critério; vazio quando não há como calcular (sem clone ou sem commit de agente)."""
    p = OUT / 'projetos' / chave(nome)
    a = ler_json(p / 'atribuicao.json') or {}
    v = {k: a.get(k) for k in CRITERIOS}
    if a.get('adocao_ts'):
        datas = pd.to_datetime(pd.read_csv(p / 'commits_atribuidos.csv', usecols=['data']).data, utc=True)
        v['meses_historico_antes'] = round((pd.Timestamp(a['adocao_ts']) - datas.min()).days / 30.4375, 1)
    return v


def perto_do_limite(excluidos):
    """Excluídos cujos critérios não cumpridos ficaram todos perto do limite. Só informa; nada muda."""
    perto = {
        'menos de 12 meses de histórico antes da adoção': lambda e: e['meses_historico_antes'] >= 10,
        'menos de 30 commits nos 12 meses antes da adoção': lambda e: e['commits_12m_antes'] >= 20,
        'mais de 5.000 arquivos .py num mês': lambda e: e['max_arquivos_py'] <= 7000,
    }
    linhas = [e for e in excluidos
              if all(m in perto and perto[m](e) for m in e['todos_os_motivos'].split('; '))]
    return pd.DataFrame(linhas, columns=['projeto', 'todos_os_motivos', 'commits_12m_antes', 'meses_historico_antes',
                                         'max_arquivos_py'])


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
        situ.append(dict(projeto=nome, situacao='excluído' if m else 'incluído' if concluido
                         else 'aprovado na triagem' if (p / '.ok_atribuicao').exists() else 'pendente'))
        if m:
            excl.append(dict(projeto=nome, motivo=m[0], todos_os_motivos='; '.join(m), **valores_dos_criterios(nome),
                             detalhe=falha.get('erro', '')))
        if (p / 'verificacoes.json').exists():
            ver.append(ler_json(p / 'verificacoes.json'))
        for etapa, *_ in ETAPAS:
            x = ler_json(p / f'.ok_{etapa}')
            if x:
                tempos.append(dict(projeto=nome, etapa=etapa, **{k: v for k, v in x.items()
                                                                if k not in ('coleta', 'fim')}))
    pd.DataFrame(situ, columns=['projeto', 'situacao']).to_csv(OUT / 'situacao.csv', index=False)
    colunas = ['projeto', 'motivo', 'todos_os_motivos', *CRITERIOS, 'detalhe']
    pd.DataFrame(excl, columns=colunas).astype({c: 'Int64' for c in CRITERIOS if c != 'meses_historico_antes' and c != 'adocao'}
                                               ).to_csv(OUT / 'exclusoes.csv', index=False)
    pd.DataFrame([dict(projeto=s['projeto'], situacao=s['situacao'], **valores_dos_criterios(s['projeto']),
                       **{k: (ler_json(OUT / 'projetos' / chave(s['projeto']) / 'atribuicao.json') or {}).get(k)
                          for k in ['blobs_mensais', 'blobs_janela', 'commits']}) for s in situ]).to_csv(OUT / 'triagem.csv', index=False)
    perto_do_limite(excl).to_csv(OUT / 'perto_do_limite.csv', index=False)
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
        # três versões do critério de mensagem; config e queda ficam separados
        limp.append(dict(projeto=nome, commits_marcados=len(x),
                         a_mensagem=int(x.mensagem.sum()),
                         b_mensagem_sem_dependencia=int((x.mensagem & ~x.dependencia).sum()),
                         c_mensagem_e_muda_avisos=int((x.mensagem & (x.d_avisos != 0)).sum()),
                         config=int(x.config.sum()), queda=int(x.queda.sum())))
    pd.DataFrame(ast_).to_csv(OUT / 'sensibilidade_ast.csv', index=False)
    pd.DataFrame(limp).to_csv(OUT / 'limpezas_resumo.csv', index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--projetos', nargs='*')
    ap.add_argument('--lista')
    ap.add_argument('--todos', action='store_true')
    ap.add_argument('--paralelo', type=int, default=1)
    ap.add_argument('--max-falhas', type=int, default=5)
    ap.add_argument('--coleta')
    ap.add_argument('--fim')
    ap.add_argument('--ate', choices=[e[0] for e in ETAPAS], help='para depois desta etapa')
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
        falhas = []

        def um(n):
            if len(falhas) > a.max_falhas:
                print(f'{n}: não iniciado (mais de {a.max_falhas} falhas)', flush=True)
                return
            projeto(n, a.ate)
            if (pasta(n) / 'falha.json').exists():
                falhas.append(n)
                print(f'{n}: FALHA {len(falhas)}', flush=True)

        list(ex.map(um, nomes))
    tabelas(todos)


if __name__ == '__main__':
    main()
