"""Monta out_completo/relatorio.md. Todo número vem de um CSV gerado pelo pipeline."""
import pandas as pd

from comum import OUT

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
    if float(v).is_integer() and casas <= 1:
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
        '### AutoGPT #10304\n\nÚnico caso de discordância entre AIDev e assinatura. O PR saiu de uma branch `codex/…` '
        'e o primeiro commit, sem assinatura, é o que o AIDev atribui ao OpenAI Codex (a autoria do Codex é inferida '
        'do nome da branch). Commits posteriores do mesmo PR trazem a marca do Claude Code. O squash mistura os dois. '
        '**Mantido o rótulo do AIDev**; afeta só o agente mostrado em QP3, não a contagem de commits de agente.'])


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
        'Avisos por KLOC, por mês relativo (banda simultânea):',
        tabela(['Mês', 'ATT', 'Banda 95%', 'Tratados'],
               [[fmt(r.e), fmt(r.att, 2), ic(r.att - r.critico * r.se, r.att + r.critico * r.se, 2), fmt(r.tratados)]
                for r in din.itertuples()])])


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
            'exemplo, ao anotar tipos), os avisos de função reaparecem como novos. No `dropseed/plain`, um único commit '
            'humano de anotações de tipo responde pela maior parte dos avisos da amostra humana por texto, e quase nenhum '
            'deles aparece pela regra ou pela AST. Por isso QP4 é mostrada com as três identidades.')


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


def piloto():
    linhas = []
    a, b = (ler(d / 'com_testes' / 'qp1_mediana.csv') for d in [PIL, DESC])
    for x, y in zip(a.itertuples(), b.itertuples()):
        linhas.append([f'QP1 {x.metrica}, {x.faixa} (%)', fmt(x.mediana), fmt(y.mediana)])
    a, b = (ler(d / 'com_testes' / 'qp2_agregado.csv') for d in [PIL, DESC])
    for (_, x), (_, y) in zip(a.iterrows(), b.iterrows()):
        linhas.append([f'QP2 {x.grupo}: avisos/KLOC', fmt(x['avisos novos por KLOC']), fmt(y['avisos novos por KLOC'])])
    a, b = (ler(d / 'com_testes' / 'qp4_agregado.csv') for d in [PIL, DESC])
    for (_, x), (_, y) in zip(a.iterrows(), b.iterrows()):
        for col, rot, casas in [('pct_presentes', 'presentes (%)', 1), ('s90', 'S(90)', 2), ('s365', 'S(365)', 2)]:
            linhas.append([f'QP4 {x.grupo}: {rot}', fmt(x[col], casas), fmt(y[col], casas)])
    n = ler(OUT / 'situacao.csv').situacao.eq('incluído').sum()
    return 'Com testes e adoção no instante do commit nas duas colunas.\n\n' + tabela(
        ['Medida', 'Piloto (5)', f'Estudo ({fmt(n)})'], linhas)


def validacao():
    p = ler(OUT / 'validacao' / 'populacoes.csv')
    precisao = OUT / 'validacao' / 'precisao.csv'
    texto = ('A precisão ainda **não foi medida**: as planilhas estão em `validacao/` para julgamento manual.'
             if not precisao.exists() else tabela(
                 ['Amostra', 'Julgados', 'Precisão', 'IC95%'],
                 [[r.amostra, fmt(r.julgados), fmt(r.precisao, 3), ic(r.ic_inf, r.ic_sup, 3)]
                  for r in ler(precisao).itertuples()]))
    return '\n\n'.join([
        tabela(['Amostra', 'População', 'Sorteados'], [[r.amostra, fmt(r.populacao), fmt(r.sorteados)] for r in p.itertuples()]),
        'Sorteio sistemático (semente 42) sobre a lista ordenada por agente e projeto. A planilha de commits humanos é '
        'opcional. Depois de preencher `correto`, rode `python amostra_validacao.py --calcular` (IC95% de Wilson).',
        texto])


def main():
    partes = [
        '# Relatório do estudo completo',
        'Origem e persistência da degradação de manutenibilidade após a adoção de agentes de codificação. Os números '
        'vêm dos CSVs de `out_completo/`; este arquivo é gerado por `pipeline/gerar_relatorio.py`.',
        '## 1. O que os dados permitem dizer', resumo(),
        '## 2. Amostra', funil(), '### Coortes e horizonte', coortes(),
        '## 3. Verificações', verificacoes(),
        '## 4. Atribuição', atribuicao(),
        '## 5. QP1: trajetória', qp1('com'), qp1('sem'), influencia(),
        '## 6. QP2: proveniência por arquivo', qp2('com'), qp2('sem'),
        '## 7. QP3: agente e intensidade', qp3('com'), qp3('sem'),
        '## 8. QP4: persistência', identidade(), qp4('com'), qp4('sem'),
        '## 9. Sensibilidades', sensibilidades(),
        '## 10. Comparação com o piloto', piloto(),
        '## 11. Validação manual', validacao(),
        '## 12. Limitações e próximos passos', LIMITES]
    (OUT / 'relatorio.md').write_text('\n\n'.join(partes) + '\n')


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
        '- **QP4.** Não há diferença detectável de persistência entre avisos de agentes e da amostra humana.\n'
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
