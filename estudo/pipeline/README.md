# Pipeline do estudo completo

## Uso

    /opt/anaconda3/envs/agentes/bin/python rodar.py --todos --ate atribuicao --paralelo 4   # triagem
    python rodar.py --projetos dono/repo                                                    # processamento completo
    python descritivas.py            # QP1 a QP4, com e sem testes
    python comparar_piloto.py        # confere o piloto contra estudo/out/
    python comparar_reclone.py dono/repo <saida>   # confere um projeto refeito de um clone novo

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
  de Python (com testes) no mês −1; a lista fica em `analises/pouco_python.csv`.
- **Critérios de inclusão:** não mudam. `perto_do_limite.csv` lista, só para informação, os excluídos com
  pelo menos 10 meses de histórico, 20 commits, ou no máximo 7.000 arquivos, conforme o critério não cumprido.
- **Callaway e Sant'Anna:** só com controles ainda não tratados, sem estimar além do horizonte de
  `horizonte_cs.csv`.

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
