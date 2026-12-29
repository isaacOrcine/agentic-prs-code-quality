# Plano dos controles que nunca adotaram

Próximo passo prioritário. Nada daqui foi coletado.

## Por que

Todos os projetos incluídos adotaram em poucos meses próximos (`coortes_adocao.csv`). Com controles "ainda não
tratados", o horizonte do estimador é curto e, a partir dos primeiros meses, restam poucos projetos tratados
(`horizonte_cs.csv`). Um grupo nunca tratado permite estimar efeitos em prazos maiores e não depende das últimas
coortes como comparação.

## Candidatos

- Repositórios públicos, principalmente em Python, que não aparecem no AIDev.
- Sem sinal de agente em todo o histórico até a data de coleta: as mesmas assinaturas de `atribuir.py`, e
  nenhum arquivo de instrução de agente (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `.cursor/`,
  `.github/copilot-instructions.md`).
- Os mesmos critérios de inclusão, calculados em relação à data de pseudoadoção da coorte pareada: 12 meses de
  histórico, 30 commits nesses 12 meses, no máximo 5.000 arquivos `.py`, 12 meses observados depois e Python
  no mês −1.

## Pareamento

Para cada projeto tratado, na data de adoção dele (mês −1):

| Variável | Medida | Regra inicial |
|---|---|---|
| Linguagem | fração de SLOC em Python | ambos com Python como linguagem principal |
| Tamanho | SLOC de Python (log) | diferença dentro do caliper |
| Atividade | commits nos 12 meses antes (log) | diferença dentro do caliper |
| Idade | meses desde o primeiro commit | diferença dentro do caliper |
| Estrelas | total no mês −1 (log) | diferença dentro do caliper |

Vizinho mais próximo na distância de Mahalanobis, até 3 controles por tratado, com reposição, caliper de 0,25
desvio-padrão. Informar o balanceamento (diferença padronizada de médias) antes e depois, e quantos tratados
ficam sem par. Comparar também a tendência das métricas nos meses −12 a −1.

Estrelas em uma data passada não vêm da API comum: usar o histórico de `stargazers` com data ou o GH Archive.
Se não for viável, usar as estrelas na coleta e declarar a limitação.

## Ordem de trabalho

1. Montar a lista de candidatos pela busca da API do GitHub, por faixa de estrelas e data de criação.
2. Triagem com clone sem conteúdo (`blob:none`), como nos tratados, e descarte de quem tem sinal de agente.
3. Fixar pareamento e caliper neste arquivo **antes** de medir qualquer métrica dos controles.
4. Medir só os pareados e rodar Callaway e Sant'Anna com `control_group = "nevertreated"`, mantendo o
   "notyettreated" como comparação.
5. Pedir aprovação antes de ultrapassar o limite de download já aprovado.

## Limites

A falta de assinatura não prova que o projeto não usa agentes: há uso sem marca no commit, como o autocompletar
em editor. Os controles são "sem sinal de adoção", e o efeito estimado tende a ser atenuado se parte deles usar.
Validar à mão uma amostra dos controles.
