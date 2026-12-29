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

A adoção é o primeiro commit atribuído a agente. **A hora do dia não é tratada da mesma forma em todo
o pipeline**, porque os notebooks também diferem. O pipeline mantém o comportamento de cada notebook:

| Onde | Convenção | Origem |
|---|---|---|
| `atribuir.py` (12 meses de histórico, 30 commits, data máxima) | instante do commit | notebook 02 |
| `rastrear.py`, `identidade.py` | instante do commit | notebook 04 |
| `verificacoes.py` | instante do commit | — |
| `medir.py`, `acumulado.py`/`limpezas.py`, QP1 e duplicação | só o mês da adoção | notebook 03 e 05 |
| `descritivas.py`, QP2 e intensidade | meia-noite UTC do dia | notebook 05 |

As duas funções estão em `comum.py`: `adocao_de` (instante) e `adocao_dia` (meia-noite).

Efeito no piloto (`out_completo/convencao_adocao.csv`): só o DDNS muda, porque teve commits no dia da
adoção antes do primeiro commit de agente. `out_completo/triagem.csv` registra, por projeto, se a
meia-noite mudaria a decisão de inclusão (`meia_noite_muda_inclusao`).

## Identidade dos avisos

Principal: par (regra, texto da linha). Sensibilidades: só a regra (notebook 04b) e AST.

## Limpezas humanas

Critério de mensagem em três versões: (a) palavra-chave; (b) sem atualizações de dependência (robô de
dependências como autor, ou título de atualização); (c) palavra-chave e mudança no total de avisos no
próprio commit. Mudança de configuração do linter e queda grande são critérios separados.

## A levar para o relatorio.md

- Quantas remoções por texto não são remoções pela AST, destacando as de reformatação ou movimento
  (números de `out_completo/sensibilidade_ast.csv`, recalculados com a amostra final).
- A diferença de convenção da data de adoção, descrita acima.
