"""Verificações automáticas do piloto, por projeto."""
import pandas as pd

from comum import (TESTE, adocao_de, alteracoes_por_commit, eh_py, git, gravar_json, head, ler_commits, ler_json,
                   pasta, repo_completo)


def _blob(repo, sha, caminho):
    saida = git(repo, 'ls-tree', sha, '--', caminho).decode().split()
    return saida[2] if saida else None


def executar(nome):
    p = pasta(nome)
    repo = repo_completo(nome)
    h = ler_commits(nome)
    adocao = adocao_de(nome)
    res = ler_json(p / 'atribuicao.json')

    log = (p / 'log.txt').read_text(encoding='utf-8', errors='replace').count('\x1e')
    rev = int(git(repo, 'rev-list', '--first-parent', '--count', head(nome)).decode())

    # arquivos não tocados depois da adoção (grupo U) não podem mudar de avisos
    f = pd.read_parquet(p / 'arquivos_mensais.parquet', columns=['mes', 'arquivo', 'avisos', 'blob'])
    a = adocao
    f['rel'] = (f.mes.str[:4].astype(int) * 12 + f.mes.str[5:].astype(int)) - (a.year * 12 + a.month)
    antes = h[h.data < adocao]
    mud = alteracoes_por_commit(repo, antes.iloc[-1].sha if len(antes) else None, head(nome))
    tocados = {novo for c in h[h.data >= adocao].sha for st, _, novo, *_ in mud.get(c, []) if st != 'D' and eh_py(novo)}
    pre = f[f.rel == -1].set_index('arquivo').avisos
    ult = f.sort_values('rel').groupby('arquivo').tail(1).set_index('arquivo').avisos
    u = [x for x in ult.index if x in pre.index and x not in tocados]

    # Δ≠0 em U é esperado quando o arquivo mudou no mês da adoção, antes do commit do agente
    # (a base é a foto do fim do mês −1). Sem explicação = difere do estado no instante da adoção.
    delta = ult.loc[u] - pre.loc[u]
    finais = f.sort_values('rel').groupby('arquivo').tail(1).set_index('arquivo').blob
    u_mudados = [x for x in delta.index if delta[x] != 0]
    u_sem_explicacao = [x for x in u_mudados
                        if not len(antes) or _blob(repo, antes.iloc[-1].sha, x) != finais[x]]

    n = pd.read_csv(p / 'avisos_introduzidos.csv')
    ass = h[h.fonte == 'assinatura']
    ok = dict(
        projeto=nome, commits_log=log, commits_rev_list=rev, commits_csv=len(h), historico_confere=log == rev == len(h),
        discordancias_aidev_assinatura=res['aidev_x_assinatura_discordam'],
        assinatura_mais_antiga=str(ass.data.min().date()) if len(ass) else None,
        adocao=res['adocao'], primeiro_pr_aidev=res['primeiro_pr_aidev'],
        prs_aidev=res['prs_aidev'], prs_nao_localizados=res['prs_aidev'] - res['prs_localizados'],
        arquivos_u=len(u), soma_delta_avisos_u=int(delta.sum()),
        u_com_delta=len(u_mudados), u_com_delta_sem_explicacao=len(u_sem_explicacao),
        avisos_introduzidos=len(n), ainda_presentes=int(n.como.isna().sum()),
        corrigidos=int((n.como == 'aviso corrigido').sum()), em_arquivos_apagados=int((n.como == 'arquivo removido').sum()))
    ok['totais_fecham'] = ok['avisos_introduzidos'] == ok['ainda_presentes'] + ok['corrigidos'] + ok['em_arquivos_apagados']
    gravar_json(p / 'verificacoes.json', ok)
