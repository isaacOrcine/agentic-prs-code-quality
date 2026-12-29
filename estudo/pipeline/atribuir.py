"""Atribuição de commits (notebook 02) e critérios de inclusão que não exigem medir o código."""
import re

import pandas as pd

from comum import (ADOCAO_MAXIMA, DATA, LIMITE_ARQUIVOS, MIN_COMMITS_ANTES, MIN_MESES_ANTES,
                   MIN_MESES_OBSERVADOS, OUT, arvore_py, candidato, data_git, eh_py, git, gravar_json, head, meses_da_janela,
                   pasta, repo_para_historico)

ERA_AGENTES = pd.Timestamp('2024-03-01', tz='UTC')
ASSINATURAS = [
    ('Copilot', re.compile(r'copilot-swe-agent|198982749\+Copilot@users\.noreply|\bfrom [^\s]+/copilot/', re.I)),
    ('Devin', re.compile(r'devin-ai-integration|\bfrom [^\s]+/devin/', re.I)),
    ('OpenAI_Codex', re.compile(r'chatgpt-codex-connector|\bfrom [^\s]+/codex[/-]', re.I)),
    ('Cursor', re.compile(r'cursoragent@cursor\.com|Co-authored-by: Cursor Agent|\bfrom [^\s]+/cursor/', re.I)),
    ('Claude_Code', re.compile(r'Generated with \[Claude Code\]|Claude <noreply@anthropic\.com>|\bfrom [^\s]+/claude/', re.I)),
    ('Jules', re.compile(r'google-labs-jules', re.I)),
]


def ler_historico(nome):
    texto = open(pasta(nome) / 'log.txt', encoding='utf-8', errors='replace').read()
    linhas = []
    for rec in texto.split('\x1e')[1:]:
        sha, pais, autor, email, data, msg = rec.split('\x1f', 5)
        linhas.append(dict(sha=sha, autor=autor, email=email, msg=msg,
                           data=pd.Timestamp(data).tz_convert('UTC')))
    return pd.DataFrame(linhas).sort_values('data').reset_index(drop=True)


def assinatura(c):
    if c.data < ERA_AGENTES:
        return None
    blob = f'{c.autor} <{c.email}>\n{c.msg}'
    for agente, rx in ASSINATURAS:
        if rx.search(blob):
            return agente
    return None


def numero_pr(titulo):
    m = re.search(r'Merge pull request #(\d+)', titulo) or re.search(r'\(#(\d+)\)\s*$', titulo)
    return int(m.group(1)) if m else None


def atribuir(nome):
    h = ler_historico(nome)
    pr = pd.read_parquet(DATA / 'pull_request.parquet',
                         columns=['id', 'number', 'agent', 'repo_url', 'created_at', 'merged_at'])
    prs = pr[(pr.repo_url.str.lower() == f'https://api.github.com/repos/{nome}'.lower()) & pr.merged_at.notna()]
    pc = pd.read_parquet(DATA / 'pr_commits.parquet', columns=['sha', 'pr_id'])
    pc = pc[pc.pr_id.isin(prs.id)]
    num2agente = dict(zip(prs.number, prs.agent))
    criado = pd.to_datetime(prs.created_at, utc=True) - pd.Timedelta('1D')
    aceito = pd.to_datetime(prs.merged_at, utc=True) + pd.Timedelta('2D')
    janela = dict(zip(prs.number, zip(criado, aceito)))
    shas_pr = pc.merge(prs[['id', 'agent']], left_on='pr_id', right_on='id')
    sha2agente = dict(zip(shas_pr.sha, shas_pr.agent))

    # PRs localizados pela API (merge_commit_sha ou patch-id), gravados por investigar_prs.py
    extra = OUT / 'prs_localizados_extra.csv'
    extra = pd.read_csv(extra) if extra.exists() else pd.DataFrame(columns=['projeto', 'pr', 'agente', 'sha'])
    extra = extra[extra.projeto == nome]
    sha2extra = dict(zip(extra.sha, extra.agente))

    agente, fonte, assin = [], [], []
    for c in h.itertuples():
        a_sig = assinatura(c)
        assin.append(a_sig)
        n = numero_pr(c.msg.split('\n', 1)[0])
        if n in num2agente and janela[n][0] <= c.data <= janela[n][1]:
            agente.append(num2agente[n]); fonte.append('aidev')
        elif c.sha in sha2agente:
            agente.append(sha2agente[c.sha]); fonte.append('aidev')
        elif c.sha in sha2extra:
            agente.append(sha2extra[c.sha]); fonte.append('aidev')
        elif a_sig:
            agente.append(a_sig); fonte.append('assinatura')
        else:
            agente.append(None); fonte.append(None)
    h['agente'], h['fonte'], h['assinatura'] = agente, fonte, assin
    h['is_agente'] = h.agente.notna()
    h['titulo'] = h.msg.str.split('\n').str[0]
    h.drop(columns='msg').to_csv(pasta(nome) / 'commits_atribuidos.csv', index=False)

    # PRs do AIDev não localizados no histórico (verificação do notebook 06)
    achados = {numero_pr(t) for t in h[(h.fonte == 'aidev') & ~h.sha.isin(sha2extra)].titulo} | set(extra.pr)
    shas_hist, faltam = set(h.sha), []
    for p in prs.itertuples():
        shas = pc[pc.pr_id == p.id].sha
        if p.number not in achados and not shas.isin(shas_hist).any():
            faltam.append(dict(projeto=nome, pr=p.number, agente=p.agent, merged_at=p.merged_at[:10],
                               commits_no_pr=len(shas)))
    pd.DataFrame(faltam, columns=['projeto', 'pr', 'agente', 'merged_at', 'commits_no_pr']).to_csv(
        pasta(nome) / 'prs_nao_localizados.csv', index=False)
    return h, len(prs), len(prs) - len(faltam)


def blobs_da_janela(nome, repo, adocao, blobs_mensais):
    """Blobs .py distintos das árvores mensais e de todos os commits desde o início da janela.
    --no-renames compara só árvores, então não baixa conteúdo no clone de triagem."""
    inicio = meses_da_janela(adocao)[0] - pd.DateOffset(months=1)
    bruto = git(repo, 'log', '--first-parent', '--no-renames', '--raw', '--no-abbrev', '--format=%x1e%cI',
                f'--since={data_git(inicio)}', head(nome)).decode('utf-8', 'replace')
    todos = set(blobs_mensais)
    for l in bruto.splitlines():
        if l.startswith(':'):
            meta, caminho = l.split('\t', 1)
            if eh_py(caminho):
                todos |= {b for b in meta.split()[2:4] if set(b) != {'0'}}
    return len(blobs_mensais), len(todos)


def arquivos_por_mes(nome, repo, adocao):
    """Número de .py no último commit de cada mês da janela (só precisa das árvores) e os blobs vistos."""
    cont, blobs = {}, set()
    for f in meses_da_janela(adocao):
        sha = git(repo, 'rev-list', '-1', '--first-parent', f'--before={data_git(f)}', head(nome)).decode().strip()
        if sha:
            arvore = arvore_py(repo, sha)
            cont[(f - pd.DateOffset(months=1)).strftime('%Y-%m')] = len(arvore)
            blobs |= {b for _, b in arvore}
    return cont, blobs


def executar(nome):
    h, n_prs, n_loc = atribuir(nome)
    ag = h[h.is_agente]
    primeiro = pd.Timestamp(candidato(nome).primeiro)
    motivos = []
    res = dict(projeto=nome, commits=len(h), prs_aidev=n_prs, prs_localizados=n_loc,
               agente_aidev=int((h.fonte == 'aidev').sum()), agente_assinatura=int((h.fonte == 'assinatura').sum()),
               pct_agente=round(100 * len(ag) / len(h), 1),
               agente_principal=ag.agente.value_counts().idxmax() if len(ag) else None,
               primeiro_pr_aidev=primeiro.strftime('%Y-%m-%d'))
    ai = h[h.fonte == 'aidev']
    res['aidev_x_assinatura_discordam'] = int((ai.assinatura.notna() & (ai.assinatura != ai.agente)).sum())
    if not len(ag):
        motivos.append('nenhum commit de agente no histórico')
    else:
        adocao = ag.data.min()
        pre12 = int(((h.data >= adocao - pd.DateOffset(months=12)) & (h.data < adocao)).sum())
        res.update(adocao=adocao.strftime('%Y-%m-%d'), adocao_ts=adocao.isoformat(), commits_12m_antes=pre12,
                   dias_adocao_menos_primeiro=(adocao.normalize() - primeiro.normalize()).days)
        if h.data.min() > adocao - pd.DateOffset(months=MIN_MESES_ANTES):
            motivos.append('menos de 12 meses de histórico antes da adoção')
        if pre12 < MIN_COMMITS_ANTES:
            motivos.append('menos de 30 commits nos 12 meses antes da adoção')
        if n_loc == 0 or not (h.fonte == 'aidev').any():
            motivos.append('PRs do AIDev não localizados')
        if adocao > ADOCAO_MAXIMA:
            motivos.append('adoção após 31/08/2025')
        cont, blobs = arquivos_por_mes(nome, repo_para_historico(nome), adocao)
        res['blobs_mensais'], res['blobs_janela'] = blobs_da_janela(nome, repo_para_historico(nome), adocao, blobs)
        mes_a = adocao.strftime('%Y-%m')
        res.update(max_arquivos_py=max(cont.values(), default=0),
                   meses_observados=sum(1 for m in cont if m >= mes_a))
        if res['max_arquivos_py'] > LIMITE_ARQUIVOS:
            motivos.append('mais de 5.000 arquivos .py num mês')
        if res['max_arquivos_py'] == 0:
            motivos.append('sem Python suficiente')
        if res['meses_observados'] < MIN_MESES_OBSERVADOS:
            motivos.append('meses insuficientes após a adoção')
    res['motivos'] = motivos
    gravar_json(pasta(nome) / 'atribuicao.json', res)
