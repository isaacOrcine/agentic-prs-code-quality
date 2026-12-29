# Pipeline do estudo completo

## Uso

    /opt/anaconda3/envs/agentes/bin/python rodar.py --todos --ate atribuicao --paralelo 4   # triagem
    python rodar.py --projetos dono/repo                                                    # processamento completo
    python descritivas.py            # QP1 a QP4, com e sem testes
    python comparar_piloto.py        # confere o piloto contra estudo/out/
    python comparar_reclone.py dono/repo <saida>   # confere um projeto refeito de um clone novo

Depois do processamento:

    python coortes.py                # coortes e horizonte
    python investigar_prs.py         # PRs não localizados (usa a API do GitHub)
    python presenca_prs.py
    python sens_integradores.py      # sensibilidade dos commits integradores
    python descritivas.py --saida ../out_completo/analises/descritivas
    python descritivas.py --projetos <5 do piloto> --saida ../out_completo/analises/piloto
    python inferencia.py             # cerca de 15 min; usa callaway.R (R com o pacote did)
    python efeitos.py                # tamanhos de efeito com IC (depois de inferencia.py)
    python exclusao_arquivo.py       # QP4: exclusão de arquivo como evento ou censura
    python amostra_validacao.py      # e --calcular depois de preencher
    python gerar_relatorio.py        # out_completo/relatorio.md

Versões em `requirements.txt` e `package.json` (`npm install`). Corte do histórico: `--coleta`
(padrão 2026-10-27T09:16:51Z). Fim da janela mensal: `--fim` (padrão 2026-10-01).

## Data de adoção

Instante do primeiro commit atribuído a agente (`comum.adocao_de`), em todos os scripts. Onde a análise é
mensal, vale o mês desse commit.

Os notebooks 05 e 06 contam a adoção à meia-noite UTC do dia. Só `comparar_piloto.py` usa essa convenção,
para conferir o piloto, e grava em `out_completo/conferencia_adocao_piloto.csv` o que muda com o instante.

## Regras das análises (fixadas antes de rodá-las)

- **QP3, comparação entre agentes:** só entre agentes com pelo menos 5 projetos incluídos, contando o agente
  principal de cada projeto no AIDev (coluna `agente` de `candidatos.csv`). Na triagem: OpenAI Codex, Devin e
  Copilot. Cursor e Claude Code são apenas descritivos.
- **Pouco Python:** não é critério de exclusão. Há uma sensibilidade sem os projetos com menos de 1.000 SLOC
  de Python (com testes) no mês −1; a lista fica em `analises/descritivas/pouco_python.csv`.
- **Critérios de inclusão:** não mudam. `perto_do_limite.csv` lista, só para informação, os excluídos com
  pelo menos 10 meses de histórico, 20 commits, ou no máximo 7.000 arquivos, conforme o critério não cumprido.
- **Callaway e Sant'Anna:** só com controles ainda não tratados, sem estimar além do horizonte de
  `horizonte_cs.csv`.

- **PRs do AIDev sem explicação:** projetos com mais de 20% dos PRs do AIDev (mesclados) ainda na classe (e)
  abaixo ficam numa análise de sensibilidade, com resultados com e sem eles. Não é critério de exclusão.

## PRs do AIDev não localizados pelo número ou SHA

`investigar_prs.py` consulta a API do GitHub só para esses PRs e classifica cada um na primeira classe que
couber (regras fixadas antes da consulta):

- **(a) merge_commit_sha:** o `merge_commit_sha` está no first-parent da branch principal, até o corte. Em PR
  integrado por rebase, entram também os commits anteriores cujos títulos batem com os commits do PR.
- **(b) patch-id:** um commit do first-parent entre 1 dia antes da criação e 2 dias depois do merge tem o
  mesmo `git patch-id --stable` do diff do PR.
- **(c) outra branch:** a branch de destino não é a principal, ou o `merge_commit_sha` é ancestral da
  principal sem estar no first-parent.
- **(d) revertido ou reescrito:** há commit de reversão citando o PR ou o SHA; ou o destino era a principal e
  o `merge_commit_sha` não é mais ancestral dela; ou um único commit, a até 2 dias do merge, altera exatamente
  os mesmos arquivos com diff diferente.
- **(e) sem explicação.**

Só (a) e (b) passam a ser atribuídos a agente (`out_completo/prs_localizados_extra.csv`, lido por `atribuir.py`).
Saídas: `prs_nao_localizados.csv` e `prs_nao_localizados_resumo.csv`.

`presenca_prs.py` é um diagnóstico posterior, sem efeito na atribuição: quanto do Python dos PRs (c) e (d)
chegou à principal e em commit de agente ou de humano (`prs_presenca_principal.csv`, `prs_presenca_commits.csv`).

## Identidade dos avisos

Principal: par (regra, texto da linha). Sensibilidades: só a regra (notebook 04b) e AST.

## Limpezas humanas

Critério de mensagem em três versões: (a) palavra-chave; (b) sem atualizações de dependência (robô de
dependências como autor, ou título de atualização); (c) palavra-chave e mudança no total de avisos no
próprio commit. Mudança de configuração do linter e queda grande são critérios separados.

## A levar para o relatorio.md

- Quantas remoções por texto não são remoções pela AST, destacando as de reformatação ou movimento
  (números de `out_completo/sensibilidade_ast.csv`, recalculados com a amostra final).
- Quanto a adoção no instante do commit altera QP2 e intensidade do piloto (`conferencia_adocao_piloto.csv`).
