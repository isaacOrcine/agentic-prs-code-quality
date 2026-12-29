"""PRs do AIDev não localizados pelo número nem pelo SHA: consulta a API do GitHub e classifica cada um.

Regras no README, fixadas antes da consulta. A entrada é a lista original dos não localizados
(out_completo/prs_nao_localizados.csv depois da primeira execução). Respostas da API ficam em cache,
então rodar de novo não consulta nada.

A API é autenticada com a credencial que o git já usa para github.com; o token só vai no cabeçalho
das requisições a api.github.com e não é gravado.
"""
import bisect
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

import pandas as pd

import clonar
from comum import OUT, git, gravar_json, head, ler_json, pasta, repo_para_historico

SAIDA = OUT / 'prs_nao_localizados.csv'
SAIDA_EXCLUIDOS = OUT / 'prs_excluidos.csv'          # projetos excluídos só ou primeiro por este motivo
MOTIVO = 'PRs do AIDev não localizados'
CACHE = OUT / 'cache' / 'api'
DIA = pd.Timedelta('1D')
LIMITE_SEM_EXPLICACAO = 20      # % dos PRs do AIDev do projeto ainda em (e)
_token = None


class _SoApiGitHub(urllib.request.HTTPRedirectHandler):
    """Segue redirecionamentos (repositório renomeado) levando o token só para api.github.com."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://api.github.com/'):
            raise RuntimeError('redirecionamento para fora da API')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def token():
    global _token
    if _token is None:
        r = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                           capture_output=True, text=True, check=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
        _token = dict(l.split('=', 1) for l in r.stdout.splitlines() if '=' in l)['password']
    return _token


def api(rota, chave_cache, aceita='application/vnd.github+json'):
    """GET com cache em disco. Devolve dict(status, corpo)."""
    arq = CACHE / f'{chave_cache}.json'
    if arq.exists():
        return ler_json(arq)
    opener = urllib.request.build_opener(_SoApiGitHub)
    while True:
        req = urllib.request.Request(f'https://api.github.com/{rota}', headers={
            'Accept': aceita, 'User-Agent': 'estudo', 'X-GitHub-Api-Version': '2022-11-28',
            'Authorization': f'Bearer {token()}'})
        try:
            with opener.open(req, timeout=60) as r:
                status, dados = r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and e.headers.get('X-RateLimit-Remaining') == '0':
                time.sleep(max(int(e.headers['X-RateLimit-Reset']) - time.time(), 0) + 5)
                continue
            status, dados = e.code, None
        break
    if status not in (200, 404, 406, 422):
        raise RuntimeError(f'{rota}: HTTP {status}')
    corpo = None
    if status == 200:
        corpo = dados.decode('utf-8', 'replace') if 'diff' in aceita else json.loads(dados)
    res = dict(status=status, corpo=corpo)
    CACHE.mkdir(parents=True, exist_ok=True)
    gravar_json(arq, res)
    return res


def paginas(rota, chave_cache):
    itens, n = [], 1
    while True:
        r = api(f'{rota}?per_page=100&page={n}', f'{chave_cache}_{n}')
        itens += r['corpo'] or []
        if len(r['corpo'] or []) < 100:
            return itens
        n += 1


def patch_id(repo, diff):
    saida = git(repo, 'patch-id', '--stable', entrada=diff).decode().split()
    return saida[0] if saida else None


class Projeto:
    def __init__(self, nome):
        self.nome, self.repo = nome, repo_para_historico(nome)
        self.h = pd.read_csv(pasta(nome) / 'commits_atribuidos.csv', parse_dates=['data'])
        self.fp = git(self.repo, 'rev-list', '--first-parent', head(nome)).decode().split()[::-1]   # antigo → novo
        self.fp_set = set(self.fp)
        self.log = {}
        for rec in (pasta(nome) / 'log.txt').read_text(encoding='utf-8', errors='replace').split('\x1e')[1:]:
            sha, pais, _, _, _, msg = rec.split('\x1f', 5)
            self.log[sha] = (pais.split(), msg.strip())
        self._pid, self._arqs = {}, {}

    def ancestral(self, sha, de):
        return subprocess.run(['git', '-C', str(self.repo), 'merge-base', '--is-ancestor', sha, de],
                              capture_output=True).returncode == 0

    def integrador(self, sha):
        """Commit mais antigo do first-parent que já contém sha."""
        i = bisect.bisect_left(range(len(self.fp)), True, key=lambda i: self.ancestral(sha, self.fp[i]))
        return self.fp[i] if i < len(self.fp) else None

    def pid(self, sha):
        if sha not in self._pid:
            pais = self.log[sha][0]
            self._pid[sha] = patch_id(self.repo, git(self.repo, 'diff', '-M', pais[0], sha)) if pais else None
        return self._pid[sha]

    def arquivos(self, sha):
        if sha not in self._arqs:
            pais = self.log[sha][0]
            bruto = git(self.repo, 'diff', '-M', '--name-only', '-z', pais[0], sha) if pais else b''
            self._arqs[sha] = frozenset(x for x in bruto.decode('utf-8', 'replace').split('\0') if x)
        return self._arqs[sha]

    def reversao(self, numero, titulo, sha):
        for s, (_, msg) in self.log.items():
            linha = msg.split('\n', 1)[0]
            if not linha.lower().startswith('revert'):
                continue
            if ((sha and f'This reverts commit {sha[:12]}' in msg) or f'{self.nome}#{numero}'.lower() in msg.lower()
                    or f'(#{numero})' in linha or (titulo and f'"{titulo}' in linha)):
                return s
        return None


COLUNAS_ENTRADA = ['projeto', 'pr', 'agente', 'merged_at', 'commits_no_pr']


def classificar(p, numero):
    base = f'repos/{p.nome}/pulls/{numero}'
    ck = f'{p.nome.replace("/", "__")}_{numero}'
    r = api(base, ck)
    if r['status'] != 200:
        return dict(classe='e', criterio=f'API respondeu {r["status"]}'), []
    j = r['corpo']
    sha, destino, padrao = j['merge_commit_sha'], j['base']['ref'], j['base']['repo']['default_branch']
    criado, mesclado = pd.Timestamp(j['created_at']), pd.Timestamp(j['merged_at'])
    no_fp = sha in p.fp_set
    anc = bool(sha) and (no_fp or p.ancestral(sha, head(p.nome)))
    rev = p.reversao(numero, j['title'], sha)
    d = dict(branch_destino=destino, branch_padrao=padrao, merge_commit_sha=sha, data_merge=j['merged_at'],
             revertido=rev is not None, sha_reversao=rev, no_first_parent=no_fp, ancestral=anc)

    if no_fp:                                                                               # (a)
        shas = [sha]
        commits = paginas(f'{base}/commits', f'{ck}_commits')
        titulos = {c['commit']['message'].split('\n', 1)[0].strip() for c in commits}
        atual = sha
        while len(p.log[atual][0]) == 1 and len(shas) < len(commits):      # PR integrado por rebase
            atual = p.log[atual][0][0]
            if atual not in p.log or p.log[atual][1].split('\n', 1)[0].strip() not in titulos:
                break
            shas.append(atual)
        criterio = 'merge_commit_sha' if len(shas) == 1 else 'merge_commit_sha + títulos dos commits (rebase)'
        return dict(d, classe='a', criterio=criterio), shas

    janela = p.h[(p.h.data >= criado - DIA) & (p.h.data <= mesclado + 2 * DIA)].sha
    diff = api(base, f'{ck}_diff', 'application/vnd.github.diff')
    if diff['status'] == 200 and diff['corpo']:                                             # (b)
        alvo = patch_id(p.repo, diff['corpo'].encode())
        iguais = [s for s in janela if alvo and p.pid(s) == alvo]
        if iguais:
            return dict(d, classe='b', criterio='patch-id' + ('' if len(iguais) == 1 else f' ({len(iguais)} commits)')), iguais[:1]
    d['diff_disponivel'] = diff['status'] == 200

    # segunda tentativa: mesmos arquivos e data próxima (registra a correspondência, não atribui)
    arqs = frozenset(f['filename'] for f in paginas(f'{base}/files', f'{ck}_files'))
    perto = p.h[(p.h.data >= mesclado - 2 * DIA) & (p.h.data <= mesclado + 2 * DIA)].sha
    mesmos = [s for s in perto if arqs and p.arquivos(s) == arqs]
    if len(mesmos) == 1:
        d.update(correspondencia_arquivos=mesmos[0])

    if destino != padrao or (anc and not no_fp):                                            # (c)
        motivo = f'destino {destino}' if destino != padrao else 'ancestral fora do first-parent'
        if anc:
            d['commit_integrador'] = p.integrador(sha)
        return dict(d, classe='c', criterio=motivo), []
    if rev:                                                                                 # (d)
        return dict(d, classe='d', criterio='commit de reversão'), []
    if sha and not anc:
        return dict(d, classe='d', criterio='merge_commit_sha fora da história da principal'), []
    if len(mesmos) == 1:
        return dict(d, classe='d', criterio='mesmos arquivos e data, diff diferente'), []
    return dict(d, classe='e', criterio=''), []


def originais():
    if SAIDA.exists():
        return pd.read_csv(SAIDA)[COLUNAS_ENTRADA]
    s = pd.read_csv(OUT / 'situacao.csv')
    return pd.concat([pd.read_csv(pasta(n) / 'prs_nao_localizados.csv') for n in s[s.situacao == 'incluído'].projeto],
                     ignore_index=True)


def excluidos():
    """PRs dos projetos cujo motivo principal de exclusão era não localizar PRs. Refaz o clone de triagem."""
    if SAIDA_EXCLUIDOS.exists():
        return pd.read_csv(SAIDA_EXCLUIDOS)[COLUNAS_ENTRADA]
    x = pd.read_csv(OUT / 'exclusoes.csv')
    return pd.concat([pd.read_csv(pasta(n) / 'prs_nao_localizados.csv') for n in x[x.motivo == MOTIVO].projeto],
                     ignore_index=True)


def investigar(entrada, saida):
    linhas, extra = [], []
    for nome, g in entrada.groupby('projeto', sort=False):
        clonar.triagem(nome)                                 # não faz nada se o clone já existe
        p = Projeto(nome)
        # já era agente sem a API: pela assinatura, ou por outro PR do AIDev (os extras não contam)
        ant = OUT / 'prs_localizados_extra.csv'
        ant = set(pd.read_csv(ant).sha) if ant.exists() else set()
        agentes = set(p.h[p.h.assinatura.notna() | ((p.h.fonte == 'aidev') & ~p.h.sha.isin(ant))].sha)
        for l in g.itertuples(index=False):
            res, shas = classificar(p, l.pr)
            achados = shas or [res[k] for k in ['commit_integrador', 'correspondencia_arquivos']
                               if isinstance(res.get(k), str)][:1]
            res['sha_encontrado'] = ';'.join(shas) or res.get('correspondencia_arquivos')
            res['ja_era_agente'] = sum(s in agentes for s in achados)
            linhas.append(dict(l._asdict(), **res))
            extra += [dict(projeto=nome, pr=l.pr, agente=l.agente, sha=s, criterio=res['criterio']) for s in shas]
        print(f'{nome}: {len(g)} PRs', flush=True)

    r = pd.DataFrame(linhas)
    ordem = [*COLUNAS_ENTRADA, 'classe', 'criterio', 'branch_destino', 'branch_padrao', 'merge_commit_sha',
             'data_merge', 'no_first_parent', 'ancestral', 'revertido', 'sha_reversao', 'sha_encontrado',
             'commit_integrador', 'correspondencia_arquivos', 'diff_disponivel', 'ja_era_agente']
    r.reindex(columns=ordem).to_csv(saida, index=False)
    return r, extra


def main():
    r, extra = investigar(originais(), SAIDA)
    _, extra_excl = investigar(excluidos(), SAIDA_EXCLUIDOS)
    pd.DataFrame(extra + extra_excl, columns=['projeto', 'pr', 'agente', 'sha', 'criterio']).to_csv(
        OUT / 'prs_localizados_extra.csv', index=False)
    resumo(r)


def resumo(r):
    """Por projeto: classes (a) a (e) e a marca da sensibilidade (mais de 20% dos PRs do AIDev em (e))."""
    t = pd.crosstab(r.projeto, r.classe).reindex(columns=list('abcde'), fill_value=0)
    v = pd.read_csv(OUT / 'verificacoes.csv').set_index('projeto')
    t = t.reindex(v.index, fill_value=0)
    t.insert(0, 'nao_localizados', t.sum(axis=1))
    t.insert(0, 'prs_aidev', v.prs_aidev)
    t['pct_sem_explicacao'] = (100 * t.e / t.prs_aidev).round(1)
    t['sai_na_sensibilidade'] = t.pct_sem_explicacao > LIMITE_SEM_EXPLICACAO
    t.to_csv(OUT / 'prs_nao_localizados_resumo.csv')


if __name__ == '__main__':
    main()
