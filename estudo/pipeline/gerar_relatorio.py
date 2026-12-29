"""Monta out_completo/relatorio.md. Todo número vem de um CSV gerado pelo pipeline."""
import pandas as pd

from comum import ESTUDO, OUT

INF = OUT / 'analises' / 'inferencia'
DESC = OUT / 'analises' / 'descritivas'
PIL = OUT / 'analises' / 'piloto'


def ler(caminho):
    return pd.read_csv(caminho)


def fmt(v, casas=1):
    if isinstance(v, str):
        return v
    if pd.isna(v):
        return '—'
    if isinstance(v, bool):
        return 'sim' if v else 'não'
    v = round(float(v), casas) + 0.0          # evita "-0,0"
    if v.is_integer() and casas <= 1:
        return f'{int(v):,}'.replace(',', '.')
    return f'{v:,.{casas}f}'.replace(',', '§').replace('.', ',').replace('§', '.')


def pv(p):
    return '—' if pd.isna(p) else ('< 0,001' if p < 0.001 else fmt(p, 3))


def ic(lo, hi, casas=1):
    return '—' if pd.isna(lo) else f'[{fmt(lo, casas)}; {fmt(hi, casas)}]'


def tabela(cab, linhas):
    out = ['| ' + ' | '.join(cab) + ' |', '|' + '---|' * len(cab)]
    out += ['| ' + ' | '.join(str(x) for x in l) + ' |' for l in linhas]
    return '\n'.join(out)


def funil():
    c, s, x = ler(OUT / 'candidatos.csv'), ler(OUT / 'situacao.csv'), ler(OUT / 'exclusoes.csv')
    inc = s[s.situacao == 'incluído'].projeto
    linhas = [['Candidatos', fmt(len(c))]]
    linhas += [[f'Excluídos: {m}', fmt(n)] for m, n in x.motivo.value_counts().items()]
    linhas += [['**Incluídos**', f'**{fmt(len(inc))}**']]
    ag = c[c.full_name.isin(inc)].agente.value_counts()
    perto = ler(OUT / 'perto_do_limite.csv')
    return '\n\n'.join([
        tabela(['Etapa', 'Projetos'], linhas),
        'Cada excluído e os valores dos critérios estão em `exclusoes.csv`. O motivo mostrado é o primeiro que se aplica.',
        'Agente principal dos incluídos (no AIDev): ' + ', '.join(f'{a} {fmt(n)}' for a, n in ag.items()) + '.',
        '**Perto do limite** (continuam fora; os critérios não mudaram):',
        tabela(['Projeto', 'Motivo', 'Commits nos 12 meses', 'Meses de histórico', 'Máx. arquivos .py'],
               [[r.projeto, r.todos_os_motivos, fmt(r.commits_12m_antes), fmt(r.meses_historico_antes),
                 fmt(r.max_arquivos_py)] for r in perto.itertuples()])])


def coortes():
    c, h = ler(OUT / 'coortes_adocao.csv'), ler(OUT / 'horizonte_cs.csv')
    return '\n\n'.join([
        tabela(['Mês de adoção', 'Projetos'], [[r.mes_adocao, fmt(r.projetos)] for r in c.itertuples()]),
        tabela(['Meses após a adoção', 'Projetos tratados', 'Controles (mín.–máx.)'],
               [[fmt(r.meses_apos_adocao), fmt(r.projetos_tratados), f'{fmt(r.controles_min)}–{fmt(r.controles_max)}']
                for r in h.itertuples()]),
        f'O horizonte máximo é de {fmt(h.meses_apos_adocao.max())} meses, com '
        f'{fmt(h.projetos_tratados.iloc[-1])} projeto(s) tratado(s) no último. Nada é estimado além disso.'])


def verificacoes():
    v, r = ler(OUT / 'verificacoes.csv'), ler(OUT / 'reproducao_piloto.csv')
    d = ler(OUT / 'conferencia_adocao_piloto.csv')
    clone = ler(OUT / 'reclone.csv')
    n = len(v)
    linhas = [
        ['Contagem do histórico confere (log, rev-list, CSV)', f'{fmt(v.historico_confere.sum())} de {fmt(n)}'],
        ['Avisos introduzidos = presentes + corrigidos + em arquivos apagados', f'{fmt(v.totais_fecham.sum())} de {fmt(n)}'],
        ['PRs do AIDev localizados', f'{fmt((v.prs_aidev - v.prs_nao_localizados).sum())} de {fmt(v.prs_aidev.sum())}'],
        ['Arquivos não tocados com Δ de avisos ≠ 0', f'{fmt(v.u_com_delta.sum())} em {fmt((v.u_com_delta > 0).sum())} projetos'],
        ['… dos quais sem explicação', fmt(v.u_com_delta_sem_explicacao.sum())],
        ['Discordâncias entre AIDev e assinatura', fmt(v.discordancias_aidev_assinatura.sum())],
        ['Piloto reproduzido (convenção da meia-noite)', f'{fmt(r.igual.sum())} de {fmt(len(r))} itens'],
        ['Projeto refeito de um clone novo', f'{fmt(clone.igual.sum())} de {fmt(len(clone))} itens'],
    ]
    intens = d[d.coluna == 'intensidade']
    qp2 = d[d.tabela.str.startswith('qp2')]
    return '\n\n'.join([
        tabela(['Verificação', 'Resultado'], linhas),
        'Os arquivos não tocados que mudam são os alterados no mês da adoção antes do primeiro commit de agente: '
        'a base é a foto do fim do mês −1.',
        f'**Meia-noite contra instante da adoção.** Os notebooks contam a adoção à meia-noite UTC; o estudo usa o '
        f'instante do commit. No piloto, {fmt(len(d))} valores mudam: {fmt(len(qp2))} em QP2 e {fmt(len(d) - len(qp2))} '
        'na intensidade de uso (`conferencia_adocao_piloto.csv`). ' +
        ' '.join(f'Intensidade do {x.linha}: {fmt(x.meia_noite_piloto, 3)} → {fmt(x.instante_estudo, 3)}.'
                 for x in intens.itertuples())])


def atribuicao():
    r = ler(OUT / 'prs_nao_localizados.csv')
    e = ler(OUT / 'prs_excluidos.csv')
    m = ler(OUT / 'prs_mudanca_contagens.csv')
    pres = ler(OUT / 'prs_presenca_principal.csv')
    s = ler(OUT / 'sens_integradores_contagens.csv')
    nomes = dict(a='merge_commit_sha no first-parent', b='patch-id', c='outra branch', d='revertido ou reescrito',
                 e='sem explicação')
    exc = e.groupby('projeto').classe.value_counts().unstack(fill_value=0)
    res = ler(OUT / 'prs_nao_localizados_resumo.csv')
    mudou = m[m.commits_agente_depois != m.commits_agente_antes]
    return '\n\n'.join([
        f'### PRs do AIDev não localizados pelo número ou SHA\n\n{fmt(len(r))} PRs dos projetos incluídos foram '
        'consultados na API do GitHub. As classes e a ordem de decisão foram fixadas no README antes da consulta.',
        tabela(['Classe', 'PRs'], [[f'({k}) {v}', fmt((r.classe == k).sum())] for k, v in nomes.items()]),
        f'Só (a) e (b) passaram a contar como agente: {fmt(mudou.commits_agente_depois.sum() - mudou.commits_agente_antes.sum())} '
        f'commits novos em {fmt(len(mudou))} projetos. Pela regra dos 20%, '
        f'{fmt(res.sai_na_sensibilidade.sum())} projeto(s) vão para a sensibilidade de PRs sem explicação, '
        'porque nenhum PR ficou na classe (e); essa sensibilidade fica vazia.',
        f'**Excluídos por este motivo.** A mesma busca foi feita nos {fmt(e.projeto.nunique())} projetos excluídos por '
        '"PRs do AIDev não localizados". Só volta quem tem PR na branch principal por (a) ou (b) e passa nos demais '
        'critérios.',
        tabela(['Projeto', '(a)', '(b)', '(c)', 'Situação'],
               [[p, fmt(l.get('a', 0)), fmt(l.get('b', 0)), fmt(l.get('c', 0)),
                 ler(OUT / 'situacao.csv').set_index('projeto').situacao[p]] for p, l in exc.iterrows()]),
        '### Código de PRs de outra branch que chegou à principal\n\nLinhas de Python adicionadas pelos PRs (c) e (d), '
        'procuradas na principal (piso: renomeações não são seguidas).',
        tabela(['Destino', 'Linhas'], [
            ['Em commit de agente', fmt(pres.em_commit_de_agente.sum())],
            ['Em commit contado como humano', fmt(pres.em_commit_humano.sum())],
            ['Não encontradas', fmt(pres.nao_encontradas.sum())], ['Total', fmt(pres.linhas_py.sum())]]),
        f'**Sensibilidade "integradores" (limite superior).** Os {fmt(s.commits_reatribuidos.sum())} commits contados como '
        'humanos que carregam essas linhas passam a ser de agente, todos, sem corte. É um **limite superior** do que a '
        'atribuição pode estar perdendo, porque esses commits podem misturar trabalho humano.',
        tabela(['Projeto', 'Commits reatribuídos', 'Commits de agente', 'Avisos de agente', 'Adoção'],
               [[x.projeto, fmt(x.commits_reatribuidos), f'{fmt(x.commits_agente)} → {fmt(x.commits_agente_sens)}',
                 f'{fmt(x.avisos_agente)} → {fmt(x.avisos_agente_sens)}',
                 x.adocao if x.adocao == x.adocao_sens else f'{x.adocao} → {x.adocao_sens}'] for x in s.itertuples()]),
        caso_autogpt()])


def caso_autogpt():
    c = ler(INF / 'casos_citados.csv')
    c = c[c.caso == 'discordancia']
    r = c.iloc[0]
    return (f'### {r.projeto.split("/")[1]} #{int(r.pr)}\n\n'
            f'Discordâncias entre AIDev e assinatura neste projeto: {fmt(len(c))} (commit `{r.sha[:8]}`; AIDev: {r.aidev}, '
            f'assinatura: {r.assinatura}). O PR saiu de uma branch `codex/…` e o primeiro commit, sem assinatura, é o que '
            'sustenta o rótulo do AIDev (a autoria do Codex é inferida do nome da branch). Commits posteriores do mesmo PR '
            'trazem a marca do Claude Code. O squash mistura os dois. **Mantido o rótulo do AIDev**; afeta só o agente '
            'mostrado em QP3, não a contagem de commits de agente. Os detalhes dos commits do PR vieram da API do GitHub '
            'e não estão em CSV.')


def qp1(t):
    d = INF / f'base_{t}_testes'
    w, s, g, din = (ler(d / f'{n}.csv') for n in ['qp1_wilcoxon', 'qp1_segmentada', 'cs_geral', 'cs_dinamico'])
    din = din[din.desfecho == 'avisos_kloc']
    return '\n\n'.join([
        f'#### {t.capitalize()} testes',
        '**Variação contra o mês −1** (mediana entre projetos; Wilcoxon; p ajustado por Holm nos testes da tabela)',
        tabela(['Métrica', 'Faixa', 'n', 'Mediana (%)', 'IC95%', 'p (Holm)', 'r'],
               [[r.metrica, r.faixa, fmt(r.projetos), fmt(r.mediana_var_pct), ic(r.ic_inf, r.ic_sup), pv(r.p_holm),
                 fmt(r.r_bisserial, 2)] for r in w.itertuples()]),
        '**Regressão segmentada** (efeitos fixos de projeto, erro agrupado por projeto)',
        tabela(['Métrica', 'Termo', 'Coeficiente', 'IC95%', 'p'],
               [[r.metrica, dict(rel='tendência antes', post='salto na adoção', t_post='mudança de tendência',
                                 **{'np.log(sloc)': 'log(SLOC)'})[r.termo], fmt(r.coef, 3), ic(r.ic_inf, r.ic_sup, 3),
                 pv(r.p)] for r in s.itertuples()]),
        '**Callaway e Sant\'Anna** (controles ainda não tratados)',
        tabela(['Desfecho', 'Média no mês −1', 'ATT geral', 'Erro-padrão', 'ATT ± 1,96 EP'],
               [[r.desfecho, fmt(r.media_antes, 2), fmt(r.att, 3), fmt(r.se, 3),
                 ic(r.att - 1.96 * r.se, r.att + 1.96 * r.se, 3)] for r in g.itertuples()]),
        'Avisos por KLOC, por mês relativo (banda simultânea; **só os meses 0 e 1 têm base**, ver abaixo):',
        tabela(['Mês', 'ATT', 'Banda 95%', 'Tratados'],
               [[fmt(r.e), fmt(r.att, 2), ic(r.att - r.critico * r.se, r.att + r.critico * r.se, 2), fmt(r.tratados)]
                for r in din.itertuples()])])


def base_cs():
    """Unidade, base e suporte do efeito de Callaway e Sant'Anna."""
    linhas = []
    for t in ['com', 'sem']:
        d = INF / f'base_{t}_testes'
        p, g, v = ler(d / 'cs_painel.csv'), ler(d / 'cs_geral.csv'), ler(d / 'cs_geral_variavel.csv')
        trat = p[(p.g < p.g.max()) & (p.t == p.g - 1)]
        for x, y in zip(g.itertuples(), v.itertuples()):
            media = trat[x.desfecho].mean()
            linhas.append([t, x.desfecho, fmt(trat.repo.nunique()), fmt(media, 2), fmt(trat[x.desfecho].median(), 2),
                           f'{fmt(x.att, 3)} (EP {fmt(x.se, 3)})', f'{fmt(100 * x.att / media)}%',
                           f'{fmt(y.att, 3)} (EP {fmt(y.se, 3)})'])
    d = INF / 'base_com_testes'
    a, b = (ler(d / f'{n}.csv') for n in ['cs_dinamico', 'cs_dinamico_variavel'])
    a, b = (x[x.desfecho == 'avisos_kloc'] for x in (a, b))
    h = ler(OUT / 'horizonte_cs.csv').set_index('meses_apos_adocao').projetos_tratados
    cel = lambda r: f'{fmt(r.att, 2)} {ic(r.att - r.critico * r.se, r.att + r.critico * r.se, 2)}'
    geral = ler(d / 'cs_geral.csv').set_index('desfecho').loc['avisos_kloc']
    media = ler(d / 'cs_painel.csv')
    media = media[(media.g < media.g.max()) & (media.t == media.g - 1)].avisos_kloc.mean()
    return '\n\n'.join([
        '### Unidade e base do efeito',
        f'O ATT está na **unidade do desfecho**: {fmt(geral.att, 2)} em avisos por KLOC quer dizer {fmt(geral.att, 2)} '
        f'avisos a mais por mil linhas do que se esperaria sem a adoção (a estimativa não se distingue de zero). A base é a **média dos tratados no mês −1** '
        f'({fmt(media, 2)} avisos por KLOC, com testes); a razão entre os dois é a coluna "Relativo". Tratados são os '
        'projetos das coortes anteriores à última, que só serve de controle.',
        tabela(['Testes', 'Desfecho', 'Tratados', 'Média no mês −1', 'Mediana no mês −1', 'ATT (referência fixa)',
                'Relativo', 'ATT (referência variável)'], linhas),
        f'**Só os meses 0 e 1 têm base.** Há {fmt(h[0])} projetos tratados no mês 0 e {fmt(h[1])} no mês 1; no mês 2 '
        f'caem para {fmt(h[2])} e no último resta {fmt(h.iloc[-1])}. Os meses 2 em diante não sustentam conclusão.',
        '**Período de referência variável** (o padrão do `did`). Depois da adoção os dois períodos de referência usam o '
        'mês −1 de cada coorte, então o ATT é o mesmo por construção; o que muda é a leitura antes da adoção, em que '
        'cada mês é comparado com o anterior. Só os erros-padrão e as bandas variam um pouco. Avisos por KLOC, com testes:',
        tabela(['Mês', 'Referência fixa (ATT e banda)', 'Referência variável (ATT e banda)', 'Tratados'],
               [[fmt(x.e), cel(x), cel(y), fmt(x.tratados)] for x, y in zip(a.itertuples(), b.itertuples())])])


def influencia():
    i = ler(INF / 'base_com_testes' / 'cs_influencia.csv')
    linhas = []
    for y, g in i.groupby('desfecho', sort=False):
        base = g[g.sem_projeto.isna()].att.iloc[0]
        h = g[g.sem_projeto.notna()].sort_values('att')
        linhas.append([y, fmt(base, 3), f'{fmt(h.att.iloc[0], 3)} (sem {h.sem_projeto.iloc[0]})',
                       f'{fmt(h.att.iloc[-1], 3)} (sem {h.sem_projeto.iloc[-1]})'])
    p = ler(INF / 'base_com_testes' / 'painel.csv')
    w = p[p.repo == 'wizarrrr/wizarr'].set_index('rel')
    return '\n\n'.join([
        '**Influência de cada projeto** (diagnóstico feito depois de ver os resultados: o estimador é refeito tirando um '
        'projeto de cada vez).',
        tabela(['Desfecho', 'ATT com todos', 'Menor ATT', 'Maior ATT'], linhas),
        f'O `wizarr` tem {fmt(w.avisos_kloc[-2])} avisos por KLOC no mês −2 e {fmt(w.avisos_kloc[-1])} no mês −1 '
        f'({fmt(w.sloc[-1])} SLOC). Como é controle das coortes anteriores, essa queda entra no efeito estimado delas. '
        'Sem ele, o ATT de avisos por KLOC cai bastante. A estimativa principal continua com todos os projetos.'])


def qp2(t):
    d, dd = INF / f'base_{t}_testes', DESC / f'{t}_testes'
    a, m, p, r = ler(dd / 'qp2_agregado.csv'), ler(d / 'qp2_mediana_ic.csv'), ler(d / 'qp2_pareado.csv'), \
        ler(d / 'qp2_regressao_arquivo.csv')
    return '\n\n'.join([
        f'#### {t.capitalize()} testes',
        tabela(['Grupo', 'Arquivos', 'KLOC adicionada', 'Avisos novos/KLOC (agregado)', 'Mediana entre projetos', 'IC95%', 'n'],
               [[x['grupo'], fmt(x['arquivos']), fmt(x['KLOC adicionada'], 2), fmt(x['avisos novos por KLOC']),
                 fmt(y.mediana), ic(y.ic_inf, y.ic_sup), fmt(y.projetos)]
                for _, x in a.iterrows()
                for y in [m[(m.grupo == x['grupo']) & (m.metrica == 'avisos_por_kloc')].iloc[0]]]),
        tabela(['Comparação pareada', 'Métrica', 'n', 'Mediana da diferença', 'IC95%', 'p'],
               [[x.comparacao, x.metrica.replace('_por_kloc', '/KLOC'), fmt(x.projetos), fmt(x.mediana_diferenca),
                 ic(x.ic_inf, x.ic_sup), pv(x.p)] for x in p.itertuples()]),
        tabela(['Regressão por arquivo existente', 'Coeficiente de A', 'IC95%', 'p', 'Arquivos'],
               [[x.desfecho, fmt(x.coef_A, 3), ic(x.ic_inf, x.ic_sup, 3), pv(x.p), fmt(x.arquivos)] for x in r.itertuples()])])


def qp3(t):
    d = INF / f'base_{t}_testes'
    s, a = ler(d / 'qp3_spearman.csv'), ler(d / 'qp3_por_agente.csv')
    return '\n\n'.join([
        f'#### {t.capitalize()} testes',
        'Spearman entre a intensidade de uso e a variação da métrica (meses 9 a 12 contra o −1):',
        tabela(['Métrica', 'n', 'ρ', 'IC95%', 'p (Holm)'],
               [[x.metrica, fmt(x.projetos), fmt(x.rho, 2), ic(x.ic_inf, x.ic_sup, 2), pv(x.p_holm)] for x in s.itertuples()]),
        'Avisos novos por KLOC adicionada, por autor (mediana entre projetos; diferença pareada contra a amostra humana):',
        tabela(['Autor', 'Comparável', 'Projetos', 'Mediana', 'IC95%', 'Dif. para humano', 'IC95%', 'p'],
               [[x.ator, fmt(bool(x.comparavel)), fmt(x.projetos), fmt(x.mediana), ic(x.ic_inf, x.ic_sup),
                 fmt(x.mediana_dif_humano), ic(x.dif_ic_inf, x.dif_ic_sup), pv(x.p)] for x in a.itertuples()])])


def qp4(t):
    d = INF / f'base_{t}_testes'
    a, m, c, f = (ler(d / f'{n}.csv') for n in ['qp4_agregado', 'qp4_mediana_ic', 'qp4_comparacao', 'qp4_familias'])
    f = f[f.identidade == 'texto']
    return '\n\n'.join([
        f'#### {t.capitalize()} testes',
        tabela(['Identidade', 'Grupo', 'Projetos', 'Avisos', 'Removidos', 'Presentes (%)', 'S(90)', 'S(365)', 'Removidos por agente (%)'],
               [[x.identidade, x.grupo, fmt(x.projetos), fmt(x.avisos), fmt(x.removidos), fmt(x.pct_presentes),
                 fmt(x.s90, 2), fmt(x.s365, 2), fmt(x.pct_removidos_por_agente)] for x in a.itertuples()]),
        'Mediana entre projetos (texto):',
        tabela(['Grupo', 'Medida', 'Mediana', 'IC95%', 'n'],
               [[x.grupo, x.metrica, fmt(x.mediana, 2), ic(x.ic_inf, x.ic_sup, 2), fmt(x.projetos)]
                for x in m[m.identidade == 'texto'].itertuples()]),
        'Agente contra humano. A razão de riscos vem de um Cox estratificado por projeto, com erro agrupado (acima de 1: '
        'aviso de agente sai mais rápido). O log-rank agregado trata os avisos como independentes e **não deve ser '
        'interpretado**.',
        tabela(['Identidade', 'Razão de riscos', 'IC95%', 'p', 'Dif. S(90)', 'IC95%', 'Dif. S(365)', 'IC95%', 'p log-rank agregado'],
               [[x.identidade, fmt(x.razao_de_riscos, 2), ic(x.ic_inf, x.ic_sup, 2), pv(x.p_cox), fmt(x.dif_s90, 3),
                 ic(x.dif_s90_inf, x.dif_s90_sup, 3), fmt(x.dif_s365, 3), ic(x.dif_s365_inf, x.dif_s365_sup, 3),
                 pv(x.p_logrank_ignora_repo)] for x in c.itertuples()]),
        'Por família de regra (texto):',
        tabela(['Família', 'Avisos de agente', 'Avisos humanos', 'Razão de riscos', 'IC95%', 'p (Holm)'],
               [[x.familia, fmt(x.avisos_agente), fmt(x.avisos_humano), fmt(x.razao_de_riscos, 2),
                 ic(x.ic_inf, x.ic_sup, 2), pv(x.p_cox_holm)] for x in f.itertuples()])])


def identidade():
    s = ler(OUT / 'sensibilidade_ast.csv')
    return (f'**{fmt(s.mantidos_pela_ast.sum())} das {fmt(s.corrigidos_texto.sum())} remoções por texto não são remoções '
            f'pela AST, {fmt(s.mantidos_comando_identico.sum())} delas por reformatação ou movimento** (comando idêntico). '
            f'Pelo critério "só a regra", {fmt(s.mantidos_por_so_regra.sum())} remoções por texto continuam presentes.\n\n'
            'A identidade por texto também infla **introduções**: quando a linha de definição de uma função muda (por '
            'exemplo, ao anotar tipos), os avisos de função reaparecem como novos. ' + caso_plain())


def caso_plain():
    r = ler(INF / 'casos_citados.csv')
    r = r[r.caso == 'identidade'].iloc[0]
    return (f'No `{r.projeto}`, o commit humano `{r.sha[:8]}` (anotações de tipo) responde por {fmt(r.commit_texto)} dos '
            f'{fmt(r.humanos_texto)} avisos da amostra humana por texto, por {fmt(r.commit_regra)} de {fmt(r.humanos_regra)} '
            f'pela regra e por {fmt(r.commit_ast)} de {fmt(r.humanos_ast)} pela AST. Por isso QP4 é mostrada com as três '
            'identidades.')


def sensibilidades():
    variantes = [('base', 'Principal'), ('sem_pouco_python', 'Sem projetos com menos de 1 KLOC'),
                 ('integradores', 'Integradores como agente (limite superior)'),
                 ('adocao_primeiro', 'Adoção = primeiro PR do AIDev'),
                 ('sem_meses_limpeza', 'Sem os meses com limpeza (c ou queda)'),
                 ('subtracao_limpeza_a', 'Subtraindo limpezas (a)'), ('subtracao_limpeza_b', 'Subtraindo limpezas (b)'),
                 ('subtracao_limpeza_c', 'Subtraindo limpezas (c)')]
    blocos = []
    for t in ['com', 'sem']:
        linhas = []
        for v, rotulo in variantes:
            d = INF / f'{v}_{t}_testes'
            if not d.exists():
                continue
            w = ler(d / 'qp1_wilcoxon.csv')
            w = w[w.faixa == '12 a 15'].set_index('metrica')
            s = ler(d / 'qp1_segmentada.csv')
            s = s[(s.termo == 'post') & (s.metrica == 'Avisos por KLOC')].iloc[0]
            cs = d / 'cs_geral.csv'
            cs = ler(cs).set_index('desfecho').loc['avisos_kloc'] if cs.exists() else None
            linhas.append([rotulo, fmt(w.mediana_var_pct['Avisos por KLOC']),
                           fmt(w.mediana_var_pct['Complexidade média por função']), fmt(w.mediana_var_pct['SATD por KLOC']),
                           f'{fmt(s.coef, 2)} {ic(s.ic_inf, s.ic_sup, 2)}',
                           '—' if cs is None else f'{fmt(cs.att, 2)} (EP {fmt(cs.se, 2)})'])
        blocos += [f'**{t.capitalize()} testes**', tabela(
            ['Variante', 'Avisos/KLOC 12–15 (%)', 'Complexidade 12–15 (%)', 'SATD 12–15 (%)', 'Salto na adoção (avisos/KLOC)',
             'ATT avisos/KLOC'], linhas)]
    linhas = []
    for v, rotulo in variantes[:3]:
        for t in ['com', 'sem']:
            d = INF / f'{v}_{t}_testes'
            p = ler(d / 'qp2_pareado.csv')
            p = p[(p.comparacao == 'existentes: A − H') & (p.metrica == 'avisos_por_kloc')].iloc[0]
            c = ler(d / 'qp4_comparacao.csv').set_index('identidade').loc['texto']
            linhas.append([rotulo, t, f'{fmt(p.mediana_diferenca)} {ic(p.ic_inf, p.ic_sup)}',
                           f'{fmt(c.razao_de_riscos, 2)} {ic(c.ic_inf, c.ic_sup, 2)}'])
    limp = ler(OUT / 'limpezas_resumo.csv')
    pp = ler(DESC / 'pouco_python.csv')
    return '\n\n'.join(blocos + [
        tabela(['Variante', 'Testes', 'QP2: A − H (avisos/KLOC)', 'QP4: razão de riscos'], linhas),
        'As limpezas mudam só as séries mensais. A subtração existe apenas com testes, porque os deltas por commit não os '
        'separam; é sensibilidade, não resultado principal.',
        f'**Commits de limpeza marcados:** (a) palavra-chave {fmt(limp.a_mensagem.sum())}; (b) sem atualização de '
        f'dependência {fmt(limp.b_mensagem_sem_dependencia.sum())}; (c) palavra-chave e muda avisos '
        f'{fmt(limp.c_mensagem_e_muda_avisos.sum())}; configuração de linter {fmt(limp.config.sum())}; grande queda '
        f'(à parte) {fmt(limp.queda.sum())}. As versões (a) e (b) dão resultados quase iguais porque os commits de '
        'dependência quase nunca mudam a contagem de avisos.',
        '**Saem na sensibilidade de pouco Python:** ' +
        ', '.join(f'{r.projeto} ({fmt(r.sloc_mes_menos_1)} SLOC no mês −1)' for r in pp[pp.sai_na_sensibilidade].itertuples()) + '.',
        'O `AGI-Alpha-Agent-v0` foi excluído pelos critérios, então a versão "sem AGI" é o próprio resultado principal.'])


def n_piloto():
    return ler(PIL / 'com_testes' / 'qp1_por_projeto.csv').projeto.nunique()


def piloto():
    n = ler(OUT / 'situacao.csv').situacao.eq('incluído').sum()
    cab = ['Testes', 'Medida', f'Piloto ({fmt(n_piloto())})', f'Estudo ({fmt(n)})']

    # QP1: avisos por KLOC na faixa 12 a 15
    q1 = []
    for t in ['com', 'sem']:
        vals = {}
        for nome, d in [('p', PIL), ('e', DESC)]:
            x = ler(d / f'{t}_testes' / 'qp1_por_projeto.csv')
            vals[nome] = x[(x.metrica == 'Avisos por KLOC') & (x.faixa == '12 a 15')].set_index('projeto').var_pct.dropna()
        p, e = vals['p'], vals['e']
        q1 += [[t, 'variação mediana (%)', fmt(p.median()), fmt(e.median())],
               [t, 'projetos em queda', f'{fmt((p < 0).sum())} de {fmt(len(p))}', f'{fmt((e < 0).sum())} de {fmt(len(e))}'],
               [t, 'projetos em alta', f'{fmt((p > 0).sum())} de {fmt(len(p))}', f'{fmt((e > 0).sum())} de {fmt(len(e))}']]

    def muda(d):
        v = []
        for t in ['com', 'sem']:
            x = ler(d / f'{t}_testes' / 'qp1_por_projeto.csv')
            v.append(x[(x.metrica == 'Avisos por KLOC') & (x.faixa == '12 a 15')].set_index('projeto').var_pct)
        par = pd.concat(v, axis=1).dropna()
        return f'{fmt(((par.iloc[:, 0] < 0) != (par.iloc[:, 1] < 0)).sum())} de {fmt(len(par))}'
    q1.append(['com → sem', 'projetos cujo sinal muda ao tirar os testes', muda(PIL), muda(DESC)])
    pil_alta = ler(PIL / 'sem_testes' / 'qp1_por_projeto.csv')
    pil_alta = pil_alta[(pil_alta.metrica == 'Avisos por KLOC') & (pil_alta.faixa == '12 a 15') & (pil_alta.var_pct > 0)]

    # QP2 e QP4: publicado no artigo (saídas originais do piloto), piloto recalculado e estudo
    A, H = 'Pós: existentes, tocados por agente (A)', 'Pós: existentes, só humanos (H)'
    pub2 = ler(ESTUDO / 'out' / 'qp2_taxas.csv').set_index('grupo')
    pub2p = ler(ESTUDO / 'out' / 'qp2_por_projeto.csv', ).set_index('Unnamed: 0')
    pub_par = (pub2p.loc[A] - pub2p.loc[H]).dropna()

    def taxa_kloc(x):
        return f'{fmt(x["avisos novos por KLOC"])} ({fmt(x["KLOC adicionada"], 2)})'
    q2 = []
    for t in ['com', 'sem']:
        por, agr = {}, {}
        for nome, d in [('p', PIL), ('e', DESC)]:
            agr[nome] = ler(d / f'{t}_testes' / 'qp2_agregado.csv').set_index('grupo')
            x = ler(d / f'{t}_testes' / 'qp2_por_projeto.csv').pivot(index='projeto', columns='grupo',
                                                                    values='avisos_por_kloc')
            por[nome] = (x[A] - x[H]).dropna()
        pub = t == 'com'                                       # o artigo só publicou QP2 com testes
        for grupo, rot in [(A, 'existentes, agente (A)'), (H, 'existentes, só humanos (H)'),
                           ('Pós: novos, criados por agente', 'novos, criados por agente'),
                           ('Pós: novos, criados por humanos', 'novos, criados por humanos')]:
            q2.append([t, f'total: avisos/KLOC, {rot} (KLOC)', taxa_kloc(pub2.loc[grupo]) if pub else '—']
                      + [taxa_kloc(agr[k].loc[grupo]) for k in 'pe'])
        q2.append([t, 'por projeto: quantos têm A acima de H',
                   f'{fmt((pub_par > 0).sum())} de {fmt(len(pub_par))}' if pub else '—']
                  + [f'{fmt((por[k] > 0).sum())} de {fmt(len(por[k]))}' for k in 'pe'])
        q2.append([t, 'por projeto: mediana das diferenças A − H', 'não publicada' if pub else '—']
                  + [fmt(por[k].median()) for k in 'pe'])

    pub4 = ler(ESTUDO / 'out' / 'qp4_resumo.csv').set_index('grupo')
    nomes4 = dict(agente='Introduzidos por agentes', humano='Introduzidos por humanos')
    q4 = []
    for t in ['com', 'sem']:
        a, b = (ler(d / f'{t}_testes' / 'qp4_agregado.csv').set_index('grupo') for d in [PIL, DESC])
        for col, col_pub, rot, casas in [
                ('avisos', 'avisos', 'avisos rastreados', 0), ('pct_presentes', 'ainda presentes', 'ainda presentes (%)', 1),
                ('s90', 'S(90 dias)', 'S(90)', 2), ('s365', 'S(365 dias)', 'S(365)', 2),
                ('pct_removidos_por_agente', '% removidos por agente', 'remoções feitas por agente (%)', 1)]:
            for g in ['agente', 'humano']:
                v = pub4.loc[nomes4[g], col_pub]
                v = float(v.rstrip('%')) if isinstance(v, str) else v
                q4.append([t, f'{rot}, {g}', fmt(v, 0 if col.startswith('pct') else casas) if t == 'com' else '—',
                           fmt(a.loc[g, col], casas), fmt(b.loc[g, col], casas)])
    cab3 = ['Testes', 'Medida', f'Publicado no artigo ({fmt(n_piloto())})', f'Piloto recalculado ({fmt(n_piloto())})', f'Estudo ({fmt(n)})']
    return '\n\n'.join([
        '"Piloto recalculado" usa as regras atuais (adoção no instante do commit); o artigo contou a adoção à '
        'meia-noite UTC (seção 3). O artigo publicou QP2 e QP4 só com testes.',
        '**QP1: avisos por KLOC, 12 a 15 meses contra o mês −1**', tabela(cab, q1),
        f'No piloto, sem os testes o sinal se inverte em {muda(PIL)} projetos (' +
        ', '.join(f'{r.projeto.split("/")[1]} {fmt(r.var_pct, 0)}%' for r in pil_alta.itertuples()) +
        '). No estudo, a mediana continua negativa sem os testes.',
        '**QP2: proveniência**', tabela(cab3, q2),
        'O artigo comparava **totais** (soma dos avisos sobre a soma das KLOC de todos os projetos). A "mediana das '
        'diferenças por projeto" é outra conta, que dá o mesmo peso a cada projeto, e não foi publicada. Entre o '
        'publicado e o recalculado, os arquivos existentes dão as mesmas taxas; mudam a contagem de arquivos e, nos '
        'novos criados por humanos, a taxa, porque a adoção no instante do commit reclassifica arquivos do dia da adoção.',
        '**QP4: persistência (identidade por texto, total)**', tabela(cab3, q4),
        'Na QP4, a regra de adoção não altera os números do piloto: publicado e recalculado coincidem (o publicado está '
        'arredondado).',
        'O agregado é dominado pelos projetos com mais avisos; a mediana entre projetos está na seção 8.'])


def validacao():
    p = ler(OUT / 'validacao' / 'populacoes.csv')
    precisao = OUT / 'validacao' / 'precisao.csv'
    seg = pd.read_csv(OUT / 'validacao' / 'segundo_avaliador.csv', sep=None, engine='python').amostra.value_counts()
    texto = ('A precisão ainda **não foi medida**: as planilhas estão em `validacao/` para julgamento manual.'
             if not precisao.exists() else tabela(
                 ['Avaliador', 'Amostra', 'Pergunta', 'Recorte', 'Julgados', 'Precisão', 'IC95%'],
                 [[fmt(r.avaliador), r.amostra, r.pergunta, r.recorte, fmt(r.julgados), fmt(r.precisao, 3),
                   ic(r.ic_inf, r.ic_sup, 3)]
                  for r in ler(precisao).itertuples()]))
    return '\n\n'.join([
        tabela(['Amostra', 'População', 'Sorteados'], [[r.amostra, fmt(r.populacao), fmt(r.sorteados)] for r in p.itertuples()]),
        'Sorteio sistemático (semente 42) sobre a lista ordenada por agente e projeto. A planilha de commits humanos é '
        'opcional. As definições estão em `validacao/LEIA-ME.md`. Depois de preencher, rode `python amostra_validacao.py --calcular` (IC95% de Wilson). Respostas `dúvida` ficam fora da precisão e são contadas à parte.',
        f'`segundo_avaliador.csv` tem {fmt(seg.get("atribuicoes", 0))} atribuições e {fmt(seg.get("remocoes", 0))} remoções '
        'sorteadas (semente 42) das duas amostras, sem as '
        'respostas do primeiro avaliador. O `--calcular` reporta a concordância e o kappa de Cohen nos itens julgados '
        'pelos dois.',
        texto] + ([] if not (OUT / 'validacao' / 'kappa.csv').exists() else [tabela(
            ['Amostra', 'Pergunta', 'Itens', 'Concordância', 'Kappa'],
            [[r.amostra, r.pergunta, fmt(r.itens_dos_dois), fmt(r.concordancia, 3), fmt(r.kappa, 3)]
             for r in ler(OUT / 'validacao' / 'kappa.csv').itertuples()])]))


def main():
    partes = [
        '# Relatório do estudo completo',
        'Origem e persistência da degradação de manutenibilidade após a adoção de agentes de codificação. Os números '
        'vêm dos CSVs de `out_completo/`; este arquivo é gerado por `pipeline/gerar_relatorio.py`.',
        '## 1. O que os dados permitem dizer', resumo(),
        '### O que os dados permitem descartar', efeitos(),
        '## 2. Amostra', funil(), '### Coortes e horizonte', coortes(),
        '## 3. Verificações', verificacoes(),
        '### Testes na correção de Holm', holm_familias(),
        '## 4. Atribuição', atribuicao(),
        '## 5. QP1: trajetória', qp1('com'), qp1('sem'), base_cs(), influencia(),
        '## 6. QP2: proveniência por arquivo', qp2('com'), qp2('sem'),
        '## 7. QP3: agente e intensidade', qp3('com'), qp3('sem'),
        '## 8. QP4: persistência', identidade(), qp4('com'), qp4('sem'), exclusao(),
        '## 9. Sensibilidades', sensibilidades(),
        '## 10. Comparação com o piloto', piloto(),
        '## 11. Validação manual', validacao(),
        '## 12. Limitações e próximos passos', LIMITES]
    (OUT / 'relatorio.md').write_text('\n\n'.join(partes) + '\n')


def efeitos():
    e = ler(INF / 'efeitos.csv')
    casas = lambda m: 2 if ('ρ' in m or 'razão' in m or 'fração' in m or 'arquivo (regressão)' in m) else 1
    blocos = [
        'Para cada comparação de QP2, QP3 e QP4: a estimativa, o IC95% por bootstrap de repositórios (1.000 '
        'reamostras) e o que o intervalo permite descartar. Com 95% de confiança, os dados são pouco compatíveis com '
        'valores fora do intervalo; **qualquer valor dentro dele continua possível**. Não é teste de equivalência nem '
        'há correção para múltiplas comparações. A referência é o nível do grupo de comparação.']
    for t in ['com', 'sem']:
        linhas = []
        for x in e[e.testes == t].itertuples():
            c = casas(x.medida)
            linhas.append([x.qp, x.comparacao, x.medida, fmt(x.n), fmt(x.estimativa, c), ic(x.ic_inf, x.ic_sup, c),
                           f'menor que {fmt(x.ic_inf, c)} ou maior que {fmt(x.ic_sup, c)}', fmt(x.referencia, c),
                           '—' if pd.isna(x.r_bisserial) else f'{fmt(x.r_bisserial, 2)} {ic(x.r_inf, x.r_sup, 2)}'])
        blocos += [f'**{t.capitalize()} testes**', tabela(
            ['QP', 'Comparação', 'Medida', 'n', 'Estimativa', 'IC95%', 'Descarta valores', 'Referência',
             'r bisserial'], linhas)]

    def um(t, comparacao, medida=None):
        x = e[(e.testes == t) & (e.comparacao == comparacao)]
        return x.iloc[0]
    q2 = um('com', 'arquivos existentes: agente − só humanos')
    q4 = um('com', 'agente / humano (texto)')
    q3 = e[(e.testes == 'com') & (e.medida == 'ρ de Spearman')]
    blocos.append(
        f'**Leitura, com testes.** Em arquivos existentes, o intervalo da diferença agente − humanos vai de '
        f'{fmt(q2.ic_inf)} a {fmt(q2.ic_sup)} avisos por KLOC, sobre uma referência de {fmt(q2.referencia)}: descartam-se '
        f'diferenças fora dele, mas até {fmt(q2.ic_sup)} a mais continua compatível com os dados. Entre intensidade e '
        f'métricas, descartam-se |ρ| acima de {fmt(max(q3.ic_inf.abs().max(), q3.ic_sup.abs().max()), 2)}. Na persistência, '
        f'descarta-se razão de riscos abaixo de {fmt(q4.ic_inf, 2)} ou acima de {fmt(q4.ic_sup, 2)}. São margens '
        'largas: diferenças moderadas não foram descartadas.')
    return '\n\n'.join(blocos)


def holm_familias():
    linhas = []
    for t in ['com', 'sem']:
        d = INF / f'base_{t}_testes'
        w, s, f = (ler(d / f'{n}.csv') for n in ['qp1_wilcoxon', 'qp3_spearman', 'qp4_familias'])
        linhas.append(['QP1: Wilcoxon (métricas × faixas, inclui a faixa −6 a −2)', t, fmt(w.p_holm.notna().sum())])
        linhas.append(['QP3: Spearman (uma por métrica)', t, fmt(s.p_holm.notna().sum())])
        for i, g in f.groupby('identidade', sort=False):
            linhas.append([f'QP4: Cox por família de regra, identidade {i}', t, fmt(g.p_cox_holm.notna().sum())])
    return '\n\n'.join([
        'Cada linha é uma família corrigida por Holm em separado (e cada variante de sensibilidade repete as suas).',
        tabela(['Família', 'Testes', 'Nº de testes'], linhas),
        '**Sem correção:** regressão segmentada, Callaway e Sant\'Anna (que usa banda simultânea por mês), comparações '
        'pareadas e regressão de QP2, diferenças por agente de QP3 e a comparação geral de QP4.'])


def exclusao():
    """Exclusão de arquivo como remoção: definição, peso entre os eventos e sensibilidade."""
    ex, ce, au = (ler(INF / f'qp4_{n}.csv') for n in ['exclusoes', 'censura', 'autoria'])
    pil = ler(ESTUDO / 'out' / 'qp4_resumo.csv').set_index('grupo')['% removidos por agente']
    tot = ex[(ex.recorte == 'total') & (ex.identidade == 'texto')]
    top = ex[(ex.recorte != 'total') & (ex.identidade == 'texto')]
    inclui = lambda lo, hi, nulo: lo <= nulo <= hi
    n_rr = sum(inclui(r.rr_inf, r.rr_sup, 1) for r in ce.itertuples())
    n_s = sum(inclui(getattr(r, f'dif_s{t}_inf'), getattr(r, f'dif_s{t}_sup'), 0) for r in ce.itertuples() for t in [90, 365])
    persistencia = (
        f'A razão de riscos inclui 1 em {fmt(n_rr)} de {fmt(len(ce))} combinações (testes × identidade × versão), e a '
        f'diferença de S(t) inclui zero em {fmt(n_s)} de {fmt(2 * len(ce))}. ' +
        ('**A conclusão sobre persistência não muda ao tratar a exclusão como censura.**'
         if n_rr == len(ce) and n_s == 2 * len(ce) else '**Há combinações em que o intervalo não inclui o valor nulo.**'))
    n_ag = sum(not inclui(r.dif_inf, r.dif_sup, 0) for r in au.itertuples())
    n_par = sum(not inclui(r.par_inf, r.par_sup, 0) for r in au.itertuples())
    pct = lambda v, lo, hi: f'{fmt(v)} {ic(lo, hi)}'
    ref = au[(au.testes == 'com') & (au.identidade == 'texto') & (au.versao == 'com exclusões')].iloc[0]
    return '\n\n'.join([
        '### Exclusão de arquivo como remoção',
        '**Definição usada (análise principal):** um aviso introduzido é removido quando a contagem do seu par (regra, '
        'texto da linha) cai **ou o arquivo é apagado**. A exclusão conta como evento no Kaplan–Meier, no Cox e na autoria '
        'da remoção, feita pelo commit que apagou. **Sensibilidade:** a exclusão vira censura na data dela, e só a '
        'correção é evento.',
        tabela(['Testes', 'Grupo', 'Avisos', 'Eventos', 'Exclusões de arquivo', '% dos eventos', 'Projetos com exclusão'],
               [[r.testes, r.grupo, fmt(r.avisos), fmt(r.eventos), fmt(r.exclusoes), fmt(r.pct_dos_eventos),
                 fmt(r.projetos_com_exclusao)] for r in tot.itertuples()]),
        'Os 3 projetos que mais contribuem em cada grupo:',
        tabela(['Testes', 'Grupo', 'Projeto', 'Exclusões', '% das exclusões do grupo', '% dos eventos do projeto'],
               [[r.testes, r.grupo, r.projeto, fmt(r.exclusoes), fmt(r.pct_das_exclusoes), fmt(r.pct_dos_eventos)]
                for r in top.itertuples()]),
        '**Persistência: evento contra censura** (razão de riscos agente/humano; IC95% reamostrando repositórios)',
        tabela(['Testes', 'Identidade', 'Exclusão como', 'Razão de riscos', 'IC95%', 'S(90) agente', 'S(90) humano',
                'S(365) agente', 'S(365) humano'],
               [[r.testes, r.identidade, r.versao, fmt(r.razao_de_riscos, 2), ic(r.rr_inf, r.rr_sup, 2), fmt(r.s90_agente, 2),
                 fmt(r.s90_humano, 2), fmt(r.s365_agente, 2), fmt(r.s365_humano, 2)] for r in ce.itertuples()]),
        persistencia,
        '**Autoria da remoção: fração removida por commit de agente (%), total dos avisos**',
        tabela(['Testes', 'Identidade', 'Eventos', 'Avisos de agente', 'Avisos humanos', 'Diferença (pontos)'],
               [[r.testes, r.identidade, r.versao, pct(r.agente, r.agente_inf, r.agente_sup),
                 pct(r.humano, r.humano_inf, r.humano_sup), pct(r.diferenca, r.dif_inf, r.dif_sup)] for r in au.itertuples()]),
        f'No piloto publicado (com testes e exclusões, identidade por texto): {pil["Introduzidos por agentes"]} nos avisos '
        f'de agente e {pil["Introduzidos por humanos"]} nos humanos.',
        '**Autoria da remoção por projeto** (unidade principal do estudo)',
        tabela(['Testes', 'Identidade', 'Eventos', 'Mediana agente', 'Mediana humano', 'Projetos pareados',
                'Mediana da diferença', 'IC95%', 'Agente acima / humano acima'],
               [[r.testes, r.identidade, r.versao, fmt(r.mediana_proj_agente), fmt(r.mediana_proj_humano),
                 fmt(r.projetos_pareados), fmt(r.mediana_dif_pareada), ic(r.par_inf, r.par_sup),
                 f'{fmt(r.projetos_agente_acima)} / {fmt(r.projetos_humano_acima)}'] for r in au.itertuples()]),
        f'**Leitura.** No total dos avisos, o intervalo da diferença exclui zero em {fmt(n_ag)} de {fmt(len(au))} '
        f'combinações; na diferença pareada por projeto, em {fmt(n_par)} de {fmt(len(au))}. O total é dominado pelos '
        'projetos com mais remoções. A mediana pareada é baixa porque muitos projetos empatam; com testes, identidade por '
        f'texto e exclusões, entre os {fmt(ref.projetos_pareados)} pareados o agente fica acima em '
        f'{fmt(ref.projetos_agente_acima)} e o humano em {fmt(ref.projetos_humano_acima)}. É, no máximo, um **indício fraco** de que avisos introduzidos por agentes são mais '
        'removidos por agentes: não foi uma comparação prevista com teste, não tem correção para múltiplas comparações e '
        'se confunde com a intensidade de uso de cada projeto.'])


def resumo():
    def le(t, n):
        return ler(INF / f'base_{t}_testes' / f'{n}.csv')
    linhas = []
    for t in ['com', 'sem']:
        w = le(t, 'qp1_wilcoxon').set_index(['metrica', 'faixa'])
        s = le(t, 'qp1_segmentada').set_index(['metrica', 'termo'])
        cs = le(t, 'cs_geral').set_index('desfecho').loc['avisos_kloc']
        pre = le(t, 'qp2_pareado').set_index(['comparacao', 'metrica']).loc[('existentes: A − H', 'avisos_por_kloc')]
        c = le(t, 'qp4_comparacao').set_index('identidade').loc['texto']
        sp = le(t, 'qp3_spearman')
        med = lambda m: fmt(w.loc[(m, '12 a 15')].mediana_var_pct)
        linhas.append([t, med('Avisos por KLOC'), med('Complexidade média por função'), med('SATD por KLOC'),
                       pv(s.loc[('Avisos por KLOC', 'post')].p), f'{fmt(cs.att, 2)} (EP {fmt(cs.se, 2)})',
                       f'{fmt(pre.mediana_diferenca)} {ic(pre.ic_inf, pre.ic_sup)}',
                       fmt(sp.p_holm.min(), 2), f'{fmt(c.razao_de_riscos, 2)} {ic(c.ic_inf, c.ic_sup, 2)}'])
    seg = le('com', 'qp1_segmentada').set_index(['metrica', 'termo']).loc[('log(complexidade total)', 't_post')]
    novos = []
    for t in ['com', 'sem']:
        x = le(t, 'qp2_pareado').set_index(['comparacao', 'metrica']).loc[('novos: agente − humano', 'avisos_por_kloc')]
        novos.append(f'{t} testes {fmt(x.mediana_diferenca)} {ic(x.ic_inf, x.ic_sup)}, p = {pv(x.p)}')
    return '\n\n'.join([
        '- **QP1.** Entre 12 e 15 meses depois da adoção, avisos e SATD por KLOC estão abaixo do mês −1 e a '
        'complexidade por função está acima. **Isso não é efeito estimado da adoção:** a regressão segmentada não '
        'mostra salto na adoção, e o estimador com controles ainda não tratados não distingue o efeito de zero. '
        f'A única mudança de tendência com p < 0,05 é na complexidade total, controlado o tamanho (com testes: '
        f'{fmt(seg.coef, 3)} por mês em log, p = {pv(seg.p)}), sem correção para múltiplos testes.\n'
        '- **QP2.** Em arquivos já existentes, não há diferença detectável entre os tocados por agente e só por '
        'humanos. Em arquivos novos, o bootstrap indica menos avisos por KLOC nos criados por agente, mas o Wilcoxon '
        f'não confirma ({"; ".join(novos)}): é um indício, não um resultado firme.\n'
        '- **QP3.** Não há associação detectável entre intensidade de uso e variação das métricas, nem diferença '
        'detectável entre os agentes comparáveis e a amostra humana.\n'
        '- **QP4.** Não há diferença detectável de persistência entre avisos de agentes e da amostra humana, com a '
        'exclusão de arquivo contada como evento ou como censura. Na autoria da remoção há um indício fraco de que '
        'avisos de agentes saem mais por commits de agentes (ver "Exclusão de arquivo como remoção").\n'
        '- **Limite principal.** Sem grupo nunca tratado, o horizonte causal é curto e sensível a um projeto.',
        tabela(['Testes', 'Avisos/KLOC 12–15 (%)', 'Complexidade 12–15 (%)', 'SATD 12–15 (%)', 'p do salto na adoção',
                'ATT avisos/KLOC', 'QP2: A − H', 'QP3: menor p (Holm)', 'QP4: razão de riscos'], linhas),
        '"Não detectável" não quer dizer que o efeito é nulo: os intervalos são largos.'])


LIMITES = """- **Sem grupo nunca tratado.** É a próxima prioridade: ver `plano_controles.md`.
- **Atribuição sem precisão medida** até a validação ser preenchida. Commits de agente sem marca contam como humanos, e
  o squash atribui ao agente ajustes humanos feitos no PR.
- **Outra branch.** Parte do código de PRs integrados por outras branches está em commits contados como humanos; a
  sensibilidade "integradores" dá um limite superior.
- **Identidade dos avisos por texto** conta como novos os avisos de função cuja linha de definição mudou.
- **Amostra humana** sorteada entre commits posteriores à adoção; o sorteio inteiro muda se o conjunto de commits
  humanos muda.
- **Amostra de projetos** vinda do AIDev e filtrada pelos critérios de histórico; não representa todo o GitHub.
- **Avisos do Ruff** aproximam qualidade; não medem defeitos."""


if __name__ == '__main__':
    main()
