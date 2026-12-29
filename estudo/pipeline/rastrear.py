"""Rastreamento dos avisos (notebook 04), com o critério de identidade como parâmetro."""
import bisect
from collections import Counter, defaultdict

import pandas as pd

import cache
from comum import SEMENTE, adocao_de, alteracoes_por_commit, eh_py, head, ler_commits, pasta, repo_completo

CRITERIOS = {
    'texto': lambda a: (a[0], a[2]),     # principal: (regra, texto da linha)
    'regra': lambda a: (a[0], ''),       # sensibilidade do 04b: só a regra
    'ast': lambda a: (a[0], a[3]),       # sensibilidade: identidade pela AST
}


class Contexto:
    """Alterações, sorteio humano e blobs: o que os três critérios têm em comum."""

    def __init__(self, nome):
        self.nome = nome
        repo = repo_completo(nome)
        h = ler_commits(nome)
        adocao = adocao_de(nome)
        antes_adocao = h[h.data < adocao]
        mud = alteracoes_por_commit(repo, antes_adocao.iloc[-1].sha if len(antes_adocao) else None, head(nome))
        pos = {s: i for i, s in enumerate(h.sha)}
        self.data_de = dict(zip(h.sha, h.data))
        self.ag_de = dict(zip(h.sha, h.is_agente))
        self.nome_ag = dict(zip(h.sha, h.agente))

        linhas = []
        for c in h[h.data >= adocao].itertuples():
            for st, velho, novo, antes, depois in mud.get(c.sha, []):
                if eh_py(novo) and st != 'D':
                    linhas.append((c.sha, c.data, novo, bool(c.is_agente), c.agente, antes, depois))
        toque = pd.DataFrame(linhas, columns=['sha', 'data', 'caminho', 'is_agente', 'agente', 'antes', 'depois'])
        toque['is_agente'] = toque.is_agente.astype(bool)
        self.n_commits_agente = toque[toque.is_agente].sha.nunique()
        hum = toque[~toque.is_agente]
        hum_shas = pd.Series(hum.sha.unique())
        if len(hum_shas):
            hum_shas = hum_shas.sample(n=min(len(hum_shas), max(self.n_commits_agente, 10)), random_state=SEMENTE)
        sel = pd.concat([toque[toque.is_agente], hum[hum.sha.isin(set(hum_shas))]]).drop_duplicates(['sha', 'caminho'])
        self.rastro = [(t.sha, t.caminho, t.antes if isinstance(t.antes, str) else None,
                        t.depois if isinstance(t.depois, str) else None) for t in sel.itertuples()]

        eventos = defaultdict(list)
        for sha, lista in mud.items():
            if sha in pos:
                for st, velho, novo, antes, depois in lista:
                    eventos[velho].append((pos[sha], st, novo, depois, sha))
        for k in eventos:
            eventos[k].sort()
        posicoes = {k: [e[0] for e in v] for k, v in eventos.items()}

        def seguir(sha_intro, caminho):
            atual, i, saida = caminho, pos[sha_intro], []
            while True:
                ev = eventos.get(atual, [])
                j = bisect.bisect_right(posicoes.get(atual, []), i)
                mudou = False
                for pi, st, novo, depois, sha in ev[j:]:
                    if st == 'D':
                        saida.append((sha, None)); return saida
                    if st == 'R' and novo != atual:
                        saida.append((sha, depois)); atual, i, mudou = novo, pi, True
                        break
                    saida.append((sha, depois)); i = pi
                if not mudou:
                    return saida

        self.seg = {(s, p): seguir(s, p) for s, p, _, d in self.rastro if d}
        todos = ({b for r in self.rastro for b in r[2:] if b} |
                 {b for v in self.seg.values() for _, b in v if b})
        self.dados = cache.obter(repo, todos)

    def rodar(self, criterio):
        chave_de = CRITERIOS[criterio]
        conta, ocorr = {}, {}

        def contar(b):
            if b not in conta:
                conta[b] = Counter(chave_de(a) for a in self.dados[b]['av'])
            return conta[b]

        def ocorrencias(b):
            if b not in ocorr:
                d = defaultdict(list)
                for a in self.dados[b]['av']:
                    d[chave_de(a)].append(a)
                ocorr[b] = d
            return ocorr[b]

        introduzidos, alter, detalhe = [], [], []
        for sha, caminho, antes, depois in self.rastro:
            ca = contar(depois) if depois else Counter()
            cb = contar(antes) if antes else Counter()
            alter.append(dict(repo=self.nome, sha=sha, data=self.data_de[sha], autor_agente=bool(self.ag_de[sha]),
                              agente=self.nome_ag[sha], caminho=caminho,
                              sloc_antes=self.dados[antes]['sloc04'] if antes else 0,
                              sloc_depois=self.dados[depois]['sloc04'] if depois else 0,
                              avisos_antes=sum(cb.values()), avisos_depois=sum(ca.values())))
            for chave_av, n in (ca - cb).items():
                for k in range(n):
                    rem, como, b_antes, b_depois, anterior = None, None, None, None, depois
                    for s, b in self.seg.get((sha, caminho), []):
                        if b is None:
                            rem, como, b_antes = s, 'arquivo removido', anterior; break
                        if contar(b)[chave_av] < ca[chave_av] - k:
                            rem, como, b_antes, b_depois = s, 'aviso corrigido', anterior, b; break
                        anterior = b
                    introduzidos.append(dict(
                        repo=self.nome, sha=sha, data=self.data_de[sha], autor_agente=bool(self.ag_de[sha]),
                        agente=self.nome_ag[sha], caminho=caminho, regra=chave_av[0],
                        data_remocao=self.data_de.get(rem), como=como,
                        removido_por_agente=self.ag_de.get(rem) if rem else None))
                    inst = ocorrencias(depois)[chave_av][-(k + 1)]
                    detalhe.append(dict(linha=inst[1], texto=inst[2], ast=inst[3], blob=depois, sha_remocao=rem,
                                        blob_antes_remocao=b_antes, blob_depois_remocao=b_depois))
        return pd.DataFrame(alter, columns=COLUNAS_ALT), pd.DataFrame(introduzidos, columns=COLUNAS_INT), \
            pd.DataFrame(detalhe, columns=COLUNAS_DET)


COLUNAS_ALT = ['repo', 'sha', 'data', 'autor_agente', 'agente', 'caminho', 'sloc_antes', 'sloc_depois',
               'avisos_antes', 'avisos_depois']
COLUNAS_INT = ['repo', 'sha', 'data', 'autor_agente', 'agente', 'caminho', 'regra', 'data_remocao', 'como',
               'removido_por_agente']
COLUNAS_DET = ['linha', 'texto', 'ast', 'blob', 'sha_remocao', 'blob_antes_remocao', 'blob_depois_remocao']


def executar(nome):
    ctx = Contexto(nome)
    alter, intro, det = ctx.rodar('texto')
    p = pasta(nome)
    alter.to_csv(p / 'alteracoes.csv', index=False)
    intro.to_csv(p / 'avisos_introduzidos.csv', index=False)
    det.to_csv(p / 'avisos_detalhe.csv', index=False)
    return dict(alteracoes=len(alter), avisos=len(intro), blobs=len(ctx.dados))
