# Relatório do estudo completo

Origem e persistência da degradação de manutenibilidade após a adoção de agentes de codificação. Os números vêm dos CSVs de `out_completo/`; este arquivo é gerado por `pipeline/gerar_relatorio.py`.

## 1. O que os dados permitem dizer

- **QP1.** Entre 12 e 15 meses depois da adoção, avisos e SATD por KLOC estão abaixo do mês −1 e a complexidade por função está acima. **Isso não é efeito estimado da adoção:** a regressão segmentada não mostra salto na adoção, e o estimador com controles ainda não tratados não distingue o efeito de zero. A única mudança de tendência com p < 0,05 é na complexidade total, controlado o tamanho (com testes: 0,005 por mês em log, p = 0,018), sem correção para múltiplos testes.
- **QP2.** Em arquivos já existentes, não há diferença detectável entre os tocados por agente e só por humanos. Em arquivos novos, o bootstrap indica menos avisos por KLOC nos criados por agente, mas o Wilcoxon não confirma (com testes -1,4 [-4; -0,6], p = 0,195; sem testes -3,9 [-5,7; -2,1], p = 0,061): é um indício, não um resultado firme.
- **QP3.** Não há associação detectável entre intensidade de uso e variação das métricas, nem diferença detectável entre os agentes comparáveis e a amostra humana.
- **QP4.** Não há diferença detectável de persistência entre avisos de agentes e da amostra humana, com a exclusão de arquivo contada como evento ou como censura. Na autoria da remoção há um indício fraco de que avisos de agentes saem mais por commits de agentes (ver "Exclusão de arquivo como remoção").
- **Limite principal.** Sem grupo nunca tratado, o horizonte causal é curto e sensível a um projeto.

| Testes | Avisos/KLOC 12–15 (%) | Complexidade 12–15 (%) | SATD 12–15 (%) | p do salto na adoção | ATT avisos/KLOC | QP2: A − H | QP3: menor p (Holm) | QP4: razão de riscos |
|---|---|---|---|---|---|---|---|---|
| com | -17,3 | 7,1 | -41,3 | 0,166 | 5,48 (EP 4,30) | 3,2 [-0,8; 7] | 0,36 | 0,86 [0,56; 1,31] |
| sem | -11 | 7,8 | -33 | 0,208 | 5,07 (EP 4,21) | 2,7 [-2,7; 7,6] | 0,90 | 1,14 [0,89; 1,46] |

"Não detectável" não quer dizer que o efeito é nulo: os intervalos são largos.

### O que os dados permitem descartar

Para cada comparação de QP2, QP3 e QP4: a estimativa, o IC95% por bootstrap de repositórios (1.000 reamostras) e o que o intervalo permite descartar. Com 95% de confiança, os dados são pouco compatíveis com valores fora do intervalo; **qualquer valor dentro dele continua possível**. Não é teste de equivalência nem há correção para múltiplas comparações. A referência é o nível do grupo de comparação.

**Com testes**

| QP | Comparação | Medida | n | Estimativa | IC95% | Descarta valores | Referência | r bisserial |
|---|---|---|---|---|---|---|---|---|
| QP2 | arquivos existentes: agente − só humanos | avisos por KLOC (mediana das diferenças) | 51 | 3,2 | [-0,8; 7] | menor que -0,8 ou maior que 7 | 8,8 | 0,19 [-0,10; 0,50] |
| QP2 | arquivos novos: agente − humanos | avisos por KLOC (mediana das diferenças) | 46 | -1,4 | [-4; -0,6] | menor que -4 ou maior que -0,6 | 8,6 | -0,22 [-0,58; 0,11] |
| QP2 | arquivo existente tocado por agente | avisos por arquivo (regressão) | 54 | -0,15 | [-0,54; 0,29] | menor que -0,54 ou maior que 0,29 | 0,47 | — |
| QP3 | intensidade × Avisos por KLOC | ρ de Spearman | 54 | 0,06 | [-0,19; 0,30] | menor que -0,19 ou maior que 0,30 | — | — |
| QP3 | intensidade × Complexidade média por função | ρ de Spearman | 54 | -0,10 | [-0,38; 0,16] | menor que -0,38 ou maior que 0,16 | — | — |
| QP3 | intensidade × SATD por KLOC | ρ de Spearman | 45 | 0,26 | [-0,04; 0,51] | menor que -0,04 ou maior que 0,51 | — | — |
| QP3 | intensidade × Avisos de complexidade por KLOC | ρ de Spearman | 53 | 0,25 | [-0,02; 0,48] | menor que -0,02 ou maior que 0,48 | — | — |
| QP3 | intensidade × % de linhas duplicadas | ρ de Spearman | 53 | 0,06 | [-0,17; 0,29] | menor que -0,17 ou maior que 0,29 | — | — |
| QP3 | Copilot − amostra humana | avisos novos por KLOC (mediana das diferenças) | 21 | -2,1 | [-15,3; 5,6] | menor que -15,3 ou maior que 5,6 | 14 | — |
| QP3 | Devin − amostra humana | avisos novos por KLOC (mediana das diferenças) | 15 | -0,2 | [-10,6; 15,8] | menor que -10,6 ou maior que 15,8 | 14 | — |
| QP3 | OpenAI_Codex − amostra humana | avisos novos por KLOC (mediana das diferenças) | 33 | 1,8 | [-4,9; 5,2] | menor que -4,9 ou maior que 5,2 | 14 | — |
| QP4 | agente / humano (texto) | razão de riscos de remoção | 53 | 0,86 | [0,58; 1,34] | menor que 0,58 ou maior que 1,34 | — | — |
| QP4 | agente / humano (regra) | razão de riscos de remoção | 52 | 0,85 | [0,54; 1,40] | menor que 0,54 ou maior que 1,40 | — | — |
| QP4 | agente / humano (ast) | razão de riscos de remoção | 53 | 0,86 | [0,58; 1,32] | menor que 0,58 ou maior que 1,32 | — | — |
| QP4 | S(90): agente − humano (agregado) | fração ainda presente | 53 | 0,01 | [-0,09; 0,10] | menor que -0,09 ou maior que 0,10 | 0,80 | — |
| QP4 | S(365): agente − humano (agregado) | fração ainda presente | 53 | 0,04 | [-0,09; 0,17] | menor que -0,09 ou maior que 0,17 | 0,63 | — |
| QP4 | avisos ainda presentes: agente − humano | pontos percentuais (mediana das diferenças) | 48 | 0 | [-11,9; 3,2] | menor que -11,9 ou maior que 3,2 | 77,8 | -0,18 [-0,48; 0,16] |

**Sem testes**

| QP | Comparação | Medida | n | Estimativa | IC95% | Descarta valores | Referência | r bisserial |
|---|---|---|---|---|---|---|---|---|
| QP2 | arquivos existentes: agente − só humanos | avisos por KLOC (mediana das diferenças) | 51 | 2,7 | [-2,7; 7,6] | menor que -2,7 ou maior que 7,6 | 13,2 | 0,06 [-0,25; 0,38] |
| QP2 | arquivos novos: agente − humanos | avisos por KLOC (mediana das diferenças) | 38 | -3,9 | [-5,7; -2,1] | menor que -5,7 ou maior que -2,1 | 13,5 | -0,35 [-0,69; 0,02] |
| QP2 | arquivo existente tocado por agente | avisos por arquivo (regressão) | 54 | -0,07 | [-0,47; 0,40] | menor que -0,47 ou maior que 0,40 | 0,45 | — |
| QP3 | intensidade × Avisos por KLOC | ρ de Spearman | 54 | 0,10 | [-0,16; 0,35] | menor que -0,16 ou maior que 0,35 | — | — |
| QP3 | intensidade × Complexidade média por função | ρ de Spearman | 54 | -0,06 | [-0,33; 0,19] | menor que -0,33 ou maior que 0,19 | — | — |
| QP3 | intensidade × SATD por KLOC | ρ de Spearman | 44 | 0,21 | [-0,12; 0,48] | menor que -0,12 ou maior que 0,48 | — | — |
| QP3 | intensidade × Avisos de complexidade por KLOC | ρ de Spearman | 53 | 0,11 | [-0,17; 0,39] | menor que -0,17 ou maior que 0,39 | — | — |
| QP3 | intensidade × % de linhas duplicadas | ρ de Spearman | 53 | -0,10 | [-0,35; 0,15] | menor que -0,35 ou maior que 0,15 | — | — |
| QP3 | Copilot − amostra humana | avisos novos por KLOC (mediana das diferenças) | 20 | -6,8 | [-20,9; 9,7] | menor que -20,9 ou maior que 9,7 | 20,9 | — |
| QP3 | Devin − amostra humana | avisos novos por KLOC (mediana das diferenças) | 15 | 7,1 | [-11,7; 41,1] | menor que -11,7 ou maior que 41,1 | 20,9 | — |
| QP3 | OpenAI_Codex − amostra humana | avisos novos por KLOC (mediana das diferenças) | 32 | -5,3 | [-11; 10,1] | menor que -11 ou maior que 10,1 | 20,9 | — |
| QP4 | agente / humano (texto) | razão de riscos de remoção | 53 | 1,14 | [0,91; 1,52] | menor que 0,91 ou maior que 1,52 | — | — |
| QP4 | agente / humano (regra) | razão de riscos de remoção | 52 | 1,22 | [0,98; 1,62] | menor que 0,98 ou maior que 1,62 | — | — |
| QP4 | agente / humano (ast) | razão de riscos de remoção | 53 | 1,13 | [0,90; 1,49] | menor que 0,90 ou maior que 1,49 | — | — |
| QP4 | S(90): agente − humano (agregado) | fração ainda presente | 53 | -0,02 | [-0,10; 0,06] | menor que -0,10 ou maior que 0,06 | 0,81 | — |
| QP4 | S(365): agente − humano (agregado) | fração ainda presente | 53 | -0,02 | [-0,15; 0,10] | menor que -0,15 ou maior que 0,10 | 0,64 | — |
| QP4 | avisos ainda presentes: agente − humano | pontos percentuais (mediana das diferenças) | 48 | 0 | [-16,5; 3,1] | menor que -16,5 ou maior que 3,1 | 76,3 | -0,23 [-0,54; 0,11] |

**Leitura, com testes.** Em arquivos existentes, o intervalo da diferença agente − humanos vai de -0,8 a 7 avisos por KLOC, sobre uma referência de 8,8: descartam-se diferenças fora dele, mas até 7 a mais continua compatível com os dados. Entre intensidade e métricas, descartam-se |ρ| acima de 0,51. Na persistência, descarta-se razão de riscos abaixo de 0,58 ou acima de 1,34. São margens largas: diferenças moderadas não foram descartadas.

## 2. Amostra

| Etapa | Projetos |
|---|---|
| Candidatos | 99 |
| Excluídos: menos de 12 meses de histórico antes da adoção | 20 |
| Excluídos: menos de 30 commits nos 12 meses antes da adoção | 12 |
| Excluídos: mais de 5.000 arquivos .py num mês | 5 |
| Excluídos: nenhum commit de agente no histórico | 5 |
| Excluídos: PRs do AIDev não localizados | 2 |
| Excluídos: repositório indisponível | 1 |
| **Incluídos** | **54** |

Cada excluído e os valores dos critérios estão em `exclusoes.csv`. O motivo mostrado é o primeiro que se aplica.

Agente principal dos incluídos (no AIDev): OpenAI_Codex 32, Devin 10, Copilot 8, Cursor 3, Claude_Code 1.

**Perto do limite** (continuam fora; os critérios não mudaram):

| Projeto | Motivo | Commits nos 12 meses | Meses de histórico | Máx. arquivos .py |
|---|---|---|---|---|
| dagster-io/dagster | mais de 5.000 arquivos .py num mês | 5.601 | 85,4 | 6.057 |
| PolicyEngine/policyengine-us | mais de 5.000 arquivos .py num mês | 1.056 | 44,3 | 6.445 |
| stanford-crfm/haliax | menos de 30 commits nos 12 meses antes da adoção | 21 | 37,7 | 82 |
| BerriAI/litellm | mais de 5.000 arquivos .py num mês | 5.601 | 22,1 | 6.950 |
| ucbepic/docetl | menos de 12 meses de histórico antes da adoção | 488 | 11,8 | 204 |
| ai-shifu/ai-shifu | menos de 12 meses de histórico antes da adoção | 503 | 10,1 | 1.214 |
| Kiln-AI/Kiln | menos de 12 meses de histórico antes da adoção | 897 | 10,2 | 805 |

### Coortes e horizonte

| Mês de adoção | Projetos |
|---|---|
| 2024-11 | 1 |
| 2024-12 | 3 |
| 2025-01 | 4 |
| 2025-03 | 2 |
| 2025-04 | 2 |
| 2025-05 | 22 |
| 2025-06 | 13 |
| 2025-07 | 7 |

| Meses após a adoção | Projetos tratados | Controles (mín.–máx.) |
|---|---|---|
| 0 | 47 | 7–53 |
| 1 | 34 | 7–50 |
| 2 | 12 | 7–46 |
| 3 | 10 | 7–46 |
| 4 | 8 | 20–44 |
| 5 | 8 | 7–42 |
| 6 | 4 | 7–20 |
| 7 | 1 | 7–7 |

O horizonte máximo é de 7 meses, com 1 projeto(s) tratado(s) no último. Nada é estimado além disso.

## 3. Verificações

| Verificação | Resultado |
|---|---|
| Contagem do histórico confere (log, rev-list, CSV) | 54 de 54 |
| Avisos introduzidos = presentes + corrigidos + em arquivos apagados | 54 de 54 |
| PRs do AIDev localizados | 790 de 904 |
| Arquivos não tocados com Δ de avisos ≠ 0 | 24 em 11 projetos |
| … dos quais sem explicação | 0 |
| Discordâncias entre AIDev e assinatura | 1 |
| Piloto reproduzido (convenção da meia-noite) | 38 de 38 itens |
| Projeto refeito de um clone novo | 11 de 11 itens |

Os arquivos não tocados que mudam são os alterados no mês da adoção antes do primeiro commit de agente: a base é a foto do fim do mês −1.

**Meia-noite contra instante da adoção.** Os notebooks contam a adoção à meia-noite UTC; o estudo usa o instante do commit. No piloto, 19 valores mudam: 17 em QP2 e 2 na intensidade de uso (`conferencia_adocao_piloto.csv`). Intensidade do NewFuture/DDNS: 0,535 → 0,543.

### Testes na correção de Holm

Cada linha é uma família corrigida por Holm em separado (e cada variante de sensibilidade repete as suas).

| Família | Testes | Nº de testes |
|---|---|---|
| QP1: Wilcoxon (métricas × faixas, inclui a faixa −6 a −2) | com | 20 |
| QP3: Spearman (uma por métrica) | com | 5 |
| QP4: Cox por família de regra, identidade texto | com | 9 |
| QP4: Cox por família de regra, identidade regra | com | 9 |
| QP4: Cox por família de regra, identidade ast | com | 9 |
| QP1: Wilcoxon (métricas × faixas, inclui a faixa −6 a −2) | sem | 20 |
| QP3: Spearman (uma por métrica) | sem | 5 |
| QP4: Cox por família de regra, identidade texto | sem | 9 |
| QP4: Cox por família de regra, identidade regra | sem | 9 |
| QP4: Cox por família de regra, identidade ast | sem | 9 |

**Sem correção:** regressão segmentada, Callaway e Sant'Anna (que usa banda simultânea por mês), comparações pareadas e regressão de QP2, diferenças por agente de QP3 e a comparação geral de QP4.

## 4. Atribuição

### PRs do AIDev não localizados pelo número ou SHA

121 PRs dos projetos incluídos foram consultados na API do GitHub. As classes e a ordem de decisão foram fixadas no README antes da consulta.

| Classe | PRs |
|---|---|
| (a) merge_commit_sha no first-parent | 4 |
| (b) patch-id | 3 |
| (c) outra branch | 112 |
| (d) revertido ou reescrito | 2 |
| (e) sem explicação | 0 |

Só (a) e (b) passaram a contar como agente: 3 commits novos em 3 projetos. Pela regra dos 20%, 0 projeto(s) vão para a sensibilidade de PRs sem explicação, porque nenhum PR ficou na classe (e); essa sensibilidade fica vazia.

**Excluídos por este motivo.** A mesma busca foi feita nos 3 projetos excluídos por "PRs do AIDev não localizados". Só volta quem tem PR na branch principal por (a) ou (b) e passa nos demais critérios.

| Projeto | (a) | (b) | (c) | Situação |
|---|---|---|---|---|
| Ljzd-PRO/KToolBox | 0 | 0 | 8 | excluído |
| Pioreactor/pioreactor | 5 | 1 | 0 | incluído |
| unclecode/crawl4ai | 0 | 0 | 6 | excluído |

### Código de PRs de outra branch que chegou à principal

Linhas de Python adicionadas pelos PRs (c) e (d), procuradas na principal (piso: renomeações não são seguidas).

| Destino | Linhas |
|---|---|
| Em commit de agente | 656 |
| Em commit contado como humano | 308 |
| Não encontradas | 2.662 |
| Total | 3.626 |

**Sensibilidade "integradores" (limite superior).** Os 18 commits contados como humanos que carregam essas linhas passam a ser de agente, todos, sem corte. É um **limite superior** do que a atribuição pode estar perdendo, porque esses commits podem misturar trabalho humano.

| Projeto | Commits reatribuídos | Commits de agente | Avisos de agente | Adoção |
|---|---|---|---|---|
| DogukanUrker/FlaskBlog | 1 | 4 → 5 | 0 → 0 | 2025-07-03 |
| airbytehq/PyAirbyte | 1 | 243 → 244 | 162 → 162 | 2025-01-28 |
| jaseci-labs/jaseci | 5 | 85 → 90 | 46 → 53 | 2025-05-18 |
| langbot-app/LangBot | 1 | 83 → 84 | 306 → 306 | 2025-05-09 |
| mlflow/mlflow | 1 | 3.115 → 3.116 | 1.505 → 1.505 | 2025-05-23 |
| roboflow/inference | 1 | 59 → 60 | 767 → 779 | 2025-05-18 |
| stanford-crfm/levanter | 6 | 28 → 34 | 18 → 178 | 2025-05-25 |
| wandb/weave | 1 | 13 → 14 | 26 → 26 | 2025-06-02 → 2025-05-28 |
| wizarrrr/wizarr | 1 | 48 → 49 | 36 → 36 | 2025-06-04 |

### AutoGPT #10304

Discordâncias entre AIDev e assinatura neste projeto: 1 (commit `9fecbe2a`; AIDev: OpenAI_Codex, assinatura: Claude_Code). O PR saiu de uma branch `codex/…` e o primeiro commit, sem assinatura, é o que sustenta o rótulo do AIDev (a autoria do Codex é inferida do nome da branch). Commits posteriores do mesmo PR trazem a marca do Claude Code. O squash mistura os dois. **Mantido o rótulo do AIDev**; afeta só o agente mostrado em QP3, não a contagem de commits de agente. Os detalhes dos commits do PR vieram da API do GitHub e não estão em CSV.

## 5. QP1: trajetória

#### Com testes

**Variação contra o mês −1** (mediana entre projetos; Wilcoxon; p ajustado por Holm nos testes da tabela)

| Métrica | Faixa | n | Mediana (%) | IC95% | p (Holm) | r |
|---|---|---|---|---|---|---|
| Avisos por KLOC | -6 a -2 | 54 | 0,7 | [-0,2; 2,6] | 0,384 | 0,35 |
| Avisos por KLOC | 0 a 5 | 54 | -1,9 | [-3,8; -0,3] | 1,000 | -0,21 |
| Avisos por KLOC | 6 a 11 | 54 | -8,7 | [-12; -3,9] | < 0,001 | -0,67 |
| Avisos por KLOC | 12 a 15 | 54 | -17,3 | [-28,6; -10,1] | < 0,001 | -0,83 |
| Complexidade média por função | -6 a -2 | 54 | -0,7 | [-1,7; 0] | 0,507 | -0,32 |
| Complexidade média por função | 0 a 5 | 54 | 2,2 | [0,9; 4,1] | 0,002 | 0,60 |
| Complexidade média por função | 6 a 11 | 54 | 4,7 | [2,2; 7,4] | < 0,001 | 0,64 |
| Complexidade média por função | 12 a 15 | 54 | 7,1 | [1,7; 9,3] | 0,024 | 0,49 |
| SATD por KLOC | -6 a -2 | 45 | 5,4 | [0,6; 10,9] | 0,631 | 0,33 |
| SATD por KLOC | 0 a 5 | 45 | -6,6 | [-11,7; -1,7] | 0,707 | -0,31 |
| SATD por KLOC | 6 a 11 | 45 | -25,7 | [-35,9; -18,1] | < 0,001 | -0,69 |
| SATD por KLOC | 12 a 15 | 45 | -41,3 | [-49,7; -28] | < 0,001 | -0,89 |
| Avisos de complexidade por KLOC | -6 a -2 | 53 | 0 | [-0,8; 1,4] | 1,000 | 0,14 |
| Avisos de complexidade por KLOC | 0 a 5 | 53 | 0 | [-1,7; 2] | 1,000 | 0,07 |
| Avisos de complexidade por KLOC | 6 a 11 | 53 | 0 | [-3,8; 3,7] | 1,000 | 0,12 |
| Avisos de complexidade por KLOC | 12 a 15 | 53 | -3,2 | [-6,1; 1,6] | 1,000 | -0,07 |
| % de linhas duplicadas | -6 a -2 | 53 | 0,4 | [-2,1; 1,7] | 1,000 | 0,06 |
| % de linhas duplicadas | 0 a 5 | 53 | 0,7 | [-2,2; 9] | 0,720 | 0,27 |
| % de linhas duplicadas | 6 a 11 | 53 | 3,3 | [-1,2; 8,3] | 0,707 | 0,28 |
| % de linhas duplicadas | 12 a 15 | 53 | 3,5 | [-4,5; 10] | 1,000 | 0,18 |

**Regressão segmentada** (efeitos fixos de projeto, erro agrupado por projeto)

| Métrica | Termo | Coeficiente | IC95% | p |
|---|---|---|---|---|
| Avisos por KLOC | tendência antes | -0,446 | [-0,969; 0,077] | 0,095 |
| Avisos por KLOC | salto na adoção | -5,114 | [-12,356; 2,127] | 0,166 |
| Avisos por KLOC | mudança de tendência | 0,123 | [-0,485; 0,732] | 0,692 |
| Complexidade média por função | tendência antes | 0,011 | [0,002; 0,020] | 0,014 |
| Complexidade média por função | salto na adoção | -0,037 | [-0,143; 0,069] | 0,494 |
| Complexidade média por função | mudança de tendência | -0,001 | [-0,019; 0,017] | 0,906 |
| SATD por KLOC | tendência antes | -0,003 | [-0,040; 0,034] | 0,870 |
| SATD por KLOC | salto na adoção | -0,086 | [-0,264; 0,093] | 0,347 |
| SATD por KLOC | mudança de tendência | -0,043 | [-0,089; 0,004] | 0,072 |
| Avisos de complexidade por KLOC | tendência antes | -0,033 | [-0,139; 0,073] | 0,539 |
| Avisos de complexidade por KLOC | salto na adoção | 0,045 | [-0,574; 0,664] | 0,888 |
| Avisos de complexidade por KLOC | mudança de tendência | 0,020 | [-0,087; 0,127] | 0,715 |
| % de linhas duplicadas | tendência antes | 0,034 | [-0,074; 0,142] | 0,538 |
| % de linhas duplicadas | salto na adoção | 0,088 | [-0,561; 0,737] | 0,790 |
| % de linhas duplicadas | mudança de tendência | -0,109 | [-0,240; 0,022] | 0,103 |
| log(complexidade total) | tendência antes | -0,001 | [-0,004; 0,003] | 0,768 |
| log(complexidade total) | salto na adoção | -0,009 | [-0,034; 0,017] | 0,503 |
| log(complexidade total) | mudança de tendência | 0,005 | [0,001; 0,009] | 0,018 |
| log(complexidade total) | log(SLOC) | 1,007 | [0,974; 1,041] | < 0,001 |

**Callaway e Sant'Anna** (controles ainda não tratados)

| Desfecho | Média no mês −1 | ATT geral | Erro-padrão | ATT ± 1,96 EP |
|---|---|---|---|---|
| avisos_kloc | 23,89 | 5,475 | 4,298 | [-2,949; 13,899] |
| cc_func | 3,21 | 0,218 | 0,136 | [-0,049; 0,486] |
| satd_kloc | 1,39 | -0,001 | 0,057 | [-0,113; 0,111] |
| compl_kloc | 5,63 | 0,568 | 0,312 | [-0,043; 1,178] |
| dup_pct | 9,27 | 0,699 | 0,524 | [-0,329; 1,726] |

Avisos por KLOC, por mês relativo (banda simultânea; **só os meses 0 e 1 têm base**, ver abaixo):

| Mês | ATT | Banda 95% | Tratados |
|---|---|---|---|
| -11 | 16,65 | [-34,32; 67,63] | 13 |
| -10 | 8,59 | [-10,25; 27,42] | 35 |
| -9 | 7,77 | [-10,83; 26,37] | 37 |
| -8 | 7,23 | [-10,80; 25,26] | 39 |
| -7 | 7,48 | [-10,26; 25,23] | 39 |
| -6 | 6,40 | [-10,25; 23,05] | 43 |
| -5 | 6,83 | [-8,34; 22,01] | 46 |
| -4 | 3,33 | [-11,55; 18,21] | 47 |
| -3 | 4,25 | [-10,45; 18,95] | 47 |
| -2 | 5,04 | [-9,77; 19,84] | 47 |
| -1 | 0,00 | — | 47 |
| 0 | 5,65 | [-9,72; 21,02] | 47 |
| 1 | 3,06 | [-2,76; 8,87] | 34 |
| 2 | 5,79 | [-0,40; 11,98] | 12 |
| 3 | 7,64 | [-0,22; 15,50] | 10 |
| 4 | 10,07 | [-6,64; 26,78] | 8 |
| 5 | 7,85 | [-4,28; 19,99] | 8 |
| 6 | 5,18 | [-7,42; 17,77] | 4 |
| 7 | 7,82 | [-3,03; 18,67] | 1 |

#### Sem testes

**Variação contra o mês −1** (mediana entre projetos; Wilcoxon; p ajustado por Holm nos testes da tabela)

| Métrica | Faixa | n | Mediana (%) | IC95% | p (Holm) | r |
|---|---|---|---|---|---|---|
| Avisos por KLOC | -6 a -2 | 54 | 0,2 | [-0,5; 1,9] | 1,000 | 0,20 |
| Avisos por KLOC | 0 a 5 | 54 | -1,2 | [-2,6; 0,3] | 1,000 | -0,13 |
| Avisos por KLOC | 6 a 11 | 54 | -4 | [-9,3; -1] | 0,051 | -0,45 |
| Avisos por KLOC | 12 a 15 | 54 | -11 | [-17,9; -3,5] | < 0,001 | -0,63 |
| Complexidade média por função | -6 a -2 | 54 | -0,9 | [-1,8; 0] | 0,113 | -0,42 |
| Complexidade média por função | 0 a 5 | 54 | 2 | [1,1; 3,2] | < 0,001 | 0,64 |
| Complexidade média por função | 6 a 11 | 54 | 5,4 | [3,9; 7,6] | < 0,001 | 0,78 |
| Complexidade média por função | 12 a 15 | 54 | 7,8 | [4,2; 10,3] | < 0,001 | 0,74 |
| SATD por KLOC | -6 a -2 | 44 | 3,6 | [0,2; 10,1] | 0,459 | 0,35 |
| SATD por KLOC | 0 a 5 | 44 | -5,8 | [-11,9; -0,9] | 1,000 | -0,25 |
| SATD por KLOC | 6 a 11 | 44 | -26,6 | [-29,3; -12,1] | 0,001 | -0,65 |
| SATD por KLOC | 12 a 15 | 44 | -33 | [-50,4; -27,8] | < 0,001 | -0,76 |
| Avisos de complexidade por KLOC | -6 a -2 | 53 | -0,7 | [-1,9; 0] | 1,000 | -0,21 |
| Avisos de complexidade por KLOC | 0 a 5 | 53 | 1,4 | [-0,4; 4,3] | 0,518 | 0,30 |
| Avisos de complexidade por KLOC | 6 a 11 | 53 | 3,6 | [-0,4; 11,8] | 0,121 | 0,41 |
| Avisos de complexidade por KLOC | 12 a 15 | 53 | 4,4 | [-0,3; 13] | 0,143 | 0,39 |
| % de linhas duplicadas | -6 a -2 | 53 | 0 | [-3,3; 2,5] | 1,000 | -0,11 |
| % de linhas duplicadas | 0 a 5 | 53 | -0,7 | [-3,7; 3,1] | 1,000 | 0,06 |
| % de linhas duplicadas | 6 a 11 | 53 | 1 | [-8,4; 13,9] | 1,000 | 0,19 |
| % de linhas duplicadas | 12 a 15 | 53 | -2,7 | [-14,9; 3,7] | 1,000 | 0,04 |

**Regressão segmentada** (efeitos fixos de projeto, erro agrupado por projeto)

| Métrica | Termo | Coeficiente | IC95% | p |
|---|---|---|---|---|
| Avisos por KLOC | tendência antes | -0,422 | [-0,954; 0,111] | 0,120 |
| Avisos por KLOC | salto na adoção | -4,675 | [-11,947; 2,596] | 0,208 |
| Avisos por KLOC | mudança de tendência | 0,165 | [-0,452; 0,783] | 0,599 |
| Complexidade média por função | tendência antes | 0,013 | [0,001; 0,024] | 0,034 |
| Complexidade média por função | salto na adoção | -0,029 | [-0,101; 0,044] | 0,439 |
| Complexidade média por função | mudança de tendência | 0,011 | [-0,005; 0,028] | 0,177 |
| SATD por KLOC | tendência antes | -0,003 | [-0,048; 0,043] | 0,907 |
| SATD por KLOC | salto na adoção | -0,074 | [-0,286; 0,138] | 0,495 |
| SATD por KLOC | mudança de tendência | -0,043 | [-0,098; 0,013] | 0,133 |
| Avisos de complexidade por KLOC | tendência antes | -0,011 | [-0,126; 0,104] | 0,849 |
| Avisos de complexidade por KLOC | salto na adoção | 0,556 | [-0,564; 1,675] | 0,331 |
| Avisos de complexidade por KLOC | mudança de tendência | 0,038 | [-0,082; 0,158] | 0,532 |
| % de linhas duplicadas | tendência antes | -0,008 | [-0,111; 0,096] | 0,885 |
| % de linhas duplicadas | salto na adoção | 0,206 | [-0,457; 0,868] | 0,543 |
| % de linhas duplicadas | mudança de tendência | -0,058 | [-0,172; 0,055] | 0,315 |
| log(complexidade total) | tendência antes | 0,000 | [-0,003; 0,003] | 0,990 |
| log(complexidade total) | salto na adoção | -0,007 | [-0,034; 0,019] | 0,581 |
| log(complexidade total) | mudança de tendência | 0,001 | [-0,004; 0,007] | 0,648 |
| log(complexidade total) | log(SLOC) | 1,018 | [0,939; 1,096] | < 0,001 |

**Callaway e Sant'Anna** (controles ainda não tratados)

| Desfecho | Média no mês −1 | ATT geral | Erro-padrão | ATT ± 1,96 EP |
|---|---|---|---|---|
| avisos_kloc | 26,87 | 5,073 | 4,207 | [-3,173; 13,318] |
| cc_func | 3,24 | 0,168 | 0,152 | [-0,129; 0,465] |
| satd_kloc | 1,65 | 0,031 | 0,082 | [-0,130; 0,193] |
| compl_kloc | 7,02 | 0,481 | 0,342 | [-0,189; 1,151] |
| dup_pct | 8,01 | 0,445 | 0,522 | [-0,578; 1,468] |

Avisos por KLOC, por mês relativo (banda simultânea; **só os meses 0 e 1 têm base**, ver abaixo):

| Mês | ATT | Banda 95% | Tratados |
|---|---|---|---|
| -11 | 16,42 | [-32,68; 65,51] | 13 |
| -10 | 8,59 | [-9,60; 26,78] | 35 |
| -9 | 7,64 | [-10,30; 25,59] | 37 |
| -8 | 7,14 | [-10,03; 24,31] | 39 |
| -7 | 7,18 | [-9,84; 24,20] | 39 |
| -6 | 6,13 | [-10,11; 22,36] | 43 |
| -5 | 6,42 | [-8,20; 21,03] | 46 |
| -4 | 3,06 | [-11,32; 17,43] | 47 |
| -3 | 3,93 | [-10,23; 18,09] | 47 |
| -2 | 4,73 | [-9,55; 19,02] | 47 |
| -1 | 0,00 | — | 47 |
| 0 | 5,52 | [-8,90; 19,94] | 47 |
| 1 | 2,50 | [-3,05; 8,05] | 34 |
| 2 | 5,62 | [-0,55; 11,78] | 12 |
| 3 | 5,72 | [0,20; 11,23] | 10 |
| 4 | 8,90 | [-6,89; 24,69] | 8 |
| 5 | 7,18 | [-4,68; 19,05] | 8 |
| 6 | 3,61 | [-11,96; 19,18] | 4 |
| 7 | 8,44 | [-1,86; 18,74] | 1 |

### Unidade e base do efeito

O ATT está na **unidade do desfecho**: 5,48 em avisos por KLOC quer dizer 5,48 avisos a mais por mil linhas do que se esperaria sem a adoção (a estimativa não se distingue de zero). A base é a **média dos tratados no mês −1** (22,14 avisos por KLOC, com testes); a razão entre os dois é a coluna "Relativo". Tratados são os projetos das coortes anteriores à última, que só serve de controle.

| Testes | Desfecho | Tratados | Média no mês −1 | Mediana no mês −1 | ATT (referência fixa) | Relativo | ATT (referência variável) |
|---|---|---|---|---|---|---|---|
| com | avisos_kloc | 47 | 22,14 | 15,11 | 5,475 (EP 4,298) | 24,7% | 5,475 (EP 4,044) |
| com | cc_func | 47 | 3,17 | 2,95 | 0,218 (EP 0,136) | 6,9% | 0,218 (EP 0,126) |
| com | satd_kloc | 47 | 1,46 | 0,87 | -0,001 (EP 0,057) | -0,1% | -0,001 (EP 0,059) |
| com | compl_kloc | 47 | 5,58 | 4,83 | 0,568 (EP 0,312) | 10,2% | 0,568 (EP 0,304) |
| com | dup_pct | 47 | 9,95 | 7,26 | 0,699 (EP 0,524) | 7% | 0,699 (EP 0,489) |
| sem | avisos_kloc | 47 | 25,33 | 17,92 | 5,073 (EP 4,207) | 20% | 5,073 (EP 3,890) |
| sem | cc_func | 47 | 3,17 | 2,84 | 0,168 (EP 0,152) | 5,3% | 0,168 (EP 0,146) |
| sem | satd_kloc | 47 | 1,77 | 0,93 | 0,031 (EP 0,082) | 1,8% | 0,031 (EP 0,079) |
| sem | compl_kloc | 47 | 7,05 | 6,20 | 0,481 (EP 0,342) | 6,8% | 0,481 (EP 0,319) |
| sem | dup_pct | 47 | 8,43 | 5,62 | 0,445 (EP 0,522) | 5,3% | 0,445 (EP 0,471) |

**Só os meses 0 e 1 têm base.** Há 47 projetos tratados no mês 0 e 34 no mês 1; no mês 2 caem para 12 e no último resta 1. Os meses 2 em diante não sustentam conclusão.

**Período de referência variável** (o padrão do `did`). Depois da adoção os dois períodos de referência usam o mês −1 de cada coorte, então o ATT é o mesmo por construção; o que muda é a leitura antes da adoção, em que cada mês é comparado com o anterior. Só os erros-padrão e as bandas variam um pouco. Avisos por KLOC, com testes:

| Mês | Referência fixa (ATT e banda) | Referência variável (ATT e banda) | Tratados |
|---|---|---|---|
| -11 | 16,65 [-34,32; 67,63] | 0,50 [-1,66; 2,65] | 13 |
| -10 | 8,59 [-10,25; 27,42] | -0,39 [-2,97; 2,18] | 35 |
| -9 | 7,77 [-10,83; 26,37] | -0,20 [-0,92; 0,53] | 37 |
| -8 | 7,23 [-10,80; 25,26] | 0,20 [-0,63; 1,02] | 39 |
| -7 | 7,48 [-10,26; 25,23] | -0,74 [-2,37; 0,90] | 39 |
| -6 | 6,40 [-10,25; 23,05] | 1,82 [-1,71; 5,35] | 43 |
| -5 | 6,83 [-8,34; 22,01] | -2,14 [-8,59; 4,31] | 46 |
| -4 | 3,33 [-11,55; 18,21] | -0,15 [-1,59; 1,30] | 47 |
| -3 | 4,25 [-10,45; 18,95] | 0,82 [-1,75; 3,38] | 47 |
| -2 | 5,04 [-9,77; 19,84] | -5,04 [-20,28; 10,21] | 47 |
| -1 | 0,00 — | 5,65 [-9,75; 21,05] | 47 |
| 0 | 5,65 [-9,72; 21,02] | 3,06 [-2,93; 9,04] | 47 |
| 1 | 3,06 [-2,76; 8,87] | 5,79 [-0,18; 11,76] | 34 |
| 2 | 5,79 [-0,40; 11,98] | 7,64 [0,29; 14,99] | 12 |
| 3 | 7,64 [-0,22; 15,50] | 10,07 [-6,74; 26,87] | 10 |
| 4 | 10,07 [-6,64; 26,78] | 7,85 [-5,20; 20,90] | 8 |
| 5 | 7,85 [-4,28; 19,99] | 5,18 [-8,12; 18,47] | 8 |
| 6 | 5,18 [-7,42; 17,77] | 7,82 [-3,85; 19,49] | 4 |

**Influência de cada projeto** (diagnóstico feito depois de ver os resultados: o estimador é refeito tirando um projeto de cada vez).

| Desfecho | ATT com todos | Menor ATT | Maior ATT |
|---|---|---|---|
| avisos_kloc | 5,475 | 2,482 (sem wizarrrr/wizarr) | 6,213 (sem python/python-docs-zh-tw) |
| cc_func | 0,218 | 0,112 (sem DogukanUrker/FlaskBlog) | 0,255 (sem NewFuture/DDNS) |
| satd_kloc | -0,001 | -0,024 (sem andrewm4894/anomstack) | 0,036 (sem AgentOps-AI/agentops) |
| compl_kloc | 0,568 | 0,374 (sem DogukanUrker/FlaskBlog) | 0,683 (sem jxxghp/MoviePilot) |
| dup_pct | 0,699 | 0,385 (sem DogukanUrker/FlaskBlog) | 0,903 (sem AgentOps-AI/agentops) |

O `wizarr` tem 254,3 avisos por KLOC no mês −2 e 36 no mês −1 (1.834 SLOC). Como é controle das coortes anteriores, essa queda entra no efeito estimado delas. Sem ele, o ATT de avisos por KLOC cai bastante. A estimativa principal continua com todos os projetos.

## 6. QP2: proveniência por arquivo

#### Com testes

| Grupo | Arquivos | KLOC adicionada | Avisos novos/KLOC (agregado) | Mediana entre projetos | IC95% | n |
|---|---|---|---|---|---|---|
| Pré-adoção: alterados | 6.353 | 256,37 | 18,8 | 13,4 | [9,8; 17,9] | 44 |
| Pós: existentes, só humanos (H) | 7.715 | 398,82 | 10,1 | 8,9 | [5,7; 12,8] | 52 |
| Pós: existentes, tocados por agente (A) | 3.630 | 564,27 | 10,2 | 11,1 | [8,9; 13,6] | 53 |
| Pós: novos, criados por humanos | 32.220 | 6.367,07 | 9,7 | 8,6 | [7,1; 10,9] | 52 |
| Pós: novos, criados por agente | 4.138 | 684,91 | 7,9 | 6,5 | [4,6; 9,6] | 47 |

| Comparação pareada | Métrica | n | Mediana da diferença | IC95% | p |
|---|---|---|---|---|---|
| existentes: A − H | avisos/KLOC | 51 | 3,2 | [-0,8; 7] | 0,239 |
| novos: agente − humano | avisos/KLOC | 46 | -1,4 | [-4; -0,6] | 0,195 |
| A − pré-adoção | avisos/KLOC | 44 | -2,4 | [-9; 2,4] | 0,267 |
| existentes: A − H | complexidade/KLOC | 51 | 5,9 | [-16,7; 26,3] | 0,287 |
| novos: agente − humano | complexidade/KLOC | 46 | 3,7 | [-25,3; 16,2] | 0,900 |
| A − pré-adoção | complexidade/KLOC | 44 | 13,5 | [-6,5; 28,5] | 0,161 |

| Regressão por arquivo existente | Coeficiente de A | IC95% | p | Arquivos |
|---|---|---|---|---|
| d_avisos | -0,151 | [-0,570; 0,269] | 0,481 | 11.319 |
| d_cc | 0,570 | [-4,965; 6,106] | 0,840 | 11.319 |

#### Sem testes

| Grupo | Arquivos | KLOC adicionada | Avisos novos/KLOC (agregado) | Mediana entre projetos | IC95% | n |
|---|---|---|---|---|---|---|
| Pré-adoção: alterados | 4.831 | 178,81 | 23,7 | 18,8 | [14,5; 22,1] | 41 |
| Pós: existentes, só humanos (H) | 5.978 | 256,78 | 13,3 | 13,4 | [9,7; 17,2] | 52 |
| Pós: existentes, tocados por agente (A) | 2.674 | 353,28 | 13,4 | 13,7 | [9,6; 17,2] | 53 |
| Pós: novos, criados por humanos | 19.850 | 3.362,70 | 14,8 | 13,9 | [12,2; 15,9] | 51 |
| Pós: novos, criados por agente | 2.178 | 326,76 | 12 | 9,7 | [5,8; 14,9] | 40 |

| Comparação pareada | Métrica | n | Mediana da diferença | IC95% | p |
|---|---|---|---|---|---|
| existentes: A − H | avisos/KLOC | 51 | 2,7 | [-2,7; 7,6] | 0,721 |
| novos: agente − humano | avisos/KLOC | 38 | -3,9 | [-5,7; -2,1] | 0,061 |
| A − pré-adoção | avisos/KLOC | 41 | -3 | [-9,9; 1,3] | 0,087 |
| existentes: A − H | complexidade/KLOC | 51 | 18,8 | [-18,6; 53,5] | 0,139 |
| novos: agente − humano | complexidade/KLOC | 38 | -6,8 | [-19,3; 9,3] | 0,658 |
| A − pré-adoção | complexidade/KLOC | 41 | 18,5 | [-7,2; 46] | 0,115 |

| Regressão por arquivo existente | Coeficiente de A | IC95% | p | Arquivos |
|---|---|---|---|---|
| d_avisos | -0,072 | [-0,496; 0,352] | 0,739 | 8.626 |
| d_cc | 0,412 | [-5,649; 6,473] | 0,894 | 8.626 |

## 7. QP3: agente e intensidade

#### Com testes

Spearman entre a intensidade de uso e a variação da métrica (meses 9 a 12 contra o −1):

| Métrica | n | ρ | IC95% | p (Holm) |
|---|---|---|---|---|
| Avisos por KLOC | 54 | 0,06 | [-0,19; 0,30] | 1,000 |
| Complexidade média por função | 54 | -0,10 | [-0,38; 0,16] | 1,000 |
| SATD por KLOC | 45 | 0,26 | [-0,04; 0,51] | 0,361 |
| Avisos de complexidade por KLOC | 53 | 0,25 | [-0,02; 0,48] | 0,361 |
| % de linhas duplicadas | 53 | 0,06 | [-0,17; 0,29] | 1,000 |

Avisos novos por KLOC adicionada, por autor (mediana entre projetos; diferença pareada contra a amostra humana):

| Autor | Comparável | Projetos | Mediana | IC95% | Dif. para humano | IC95% | p |
|---|---|---|---|---|---|---|---|
| Claude_Code | não | 35 | 8,6 | [4,8; 12,2] | -2 | [-10,4; 1] | 0,245 |
| Copilot | sim | 21 | 13,2 | [3,9; 14,7] | -2,1 | [-15,3; 5,6] | 0,357 |
| Cursor | não | 23 | 8 | [4,6; 12,3] | -2,8 | [-10,9; -1,1] | 0,026 |
| Devin | sim | 15 | 11,6 | [5; 31,1] | -0,2 | [-10,6; 15,8] | 0,955 |
| Humano | sim | 53 | 14 | [10,3; 18,2] | — | — | — |
| Jules | não | 2 | 58,6 | [23,2; 94,1] | 49 | [9,2; 88,7] | — |
| OpenAI_Codex | sim | 34 | 13,6 | [2; 23] | 1,8 | [-4,9; 5,2] | 0,475 |

#### Sem testes

Spearman entre a intensidade de uso e a variação da métrica (meses 9 a 12 contra o −1):

| Métrica | n | ρ | IC95% | p (Holm) |
|---|---|---|---|---|
| Avisos por KLOC | 54 | 0,10 | [-0,16; 0,35] | 1,000 |
| Complexidade média por função | 54 | -0,06 | [-0,33; 0,19] | 1,000 |
| SATD por KLOC | 44 | 0,21 | [-0,12; 0,48] | 0,903 |
| Avisos de complexidade por KLOC | 53 | 0,11 | [-0,17; 0,39] | 1,000 |
| % de linhas duplicadas | 53 | -0,10 | [-0,35; 0,15] | 1,000 |

Avisos novos por KLOC adicionada, por autor (mediana entre projetos; diferença pareada contra a amostra humana):

| Autor | Comparável | Projetos | Mediana | IC95% | Dif. para humano | IC95% | p |
|---|---|---|---|---|---|---|---|
| Claude_Code | não | 33 | 13,3 | [9,4; 23,9] | -3,2 | [-13,2; -0,5] | 0,144 |
| Copilot | sim | 20 | 15,8 | [3,9; 29,7] | -6,8 | [-20,9; 9,7] | 0,330 |
| Cursor | não | 23 | 13 | [5,7; 25,6] | -3,9 | [-14,3; -0,5] | 0,048 |
| Devin | sim | 15 | 41,7 | [9,4; 62,9] | 7,1 | [-11,7; 41,1] | 0,208 |
| Humano | sim | 53 | 20,9 | [16,3; 24,7] | — | — | — |
| Jules | não | 2 | 92,8 | [25,5; 160] | 77,4 | [7,6; 147,2] | — |
| OpenAI_Codex | sim | 33 | 13,3 | [0; 23,1] | -5,3 | [-11; 10,1] | 0,844 |

## 8. QP4: persistência

**528 das 4.251 remoções por texto não são remoções pela AST, 261 delas por reformatação ou movimento** (comando idêntico). Pelo critério "só a regra", 1.062 remoções por texto continuam presentes.

A identidade por texto também infla **introduções**: quando a linha de definição de uma função muda (por exemplo, ao anotar tipos), os avisos de função reaparecem como novos. No `dropseed/plain`, o commit humano `369353f9` (anotações de tipo) responde por 69 dos 74 avisos da amostra humana por texto, por 5 de 8 pela regra e por 5 de 9 pela AST. Por isso QP4 é mostrada com as três identidades.

#### Com testes

| Identidade | Grupo | Projetos | Avisos | Removidos | Presentes (%) | S(90) | S(365) | Removidos por agente (%) |
|---|---|---|---|---|---|---|---|---|
| texto | agente | 49 | 8.929 | 2.042 | 77,1 | 0,81 | 0,67 | 25,5 |
| texto | humano | 52 | 12.034 | 3.216 | 73,3 | 0,80 | 0,63 | 18,2 |
| regra | agente | 49 | 8.286 | 1.657 | 80 | 0,83 | 0,70 | 24,8 |
| regra | humano | 50 | 10.343 | 2.424 | 76,6 | 0,84 | 0,68 | 19,1 |
| ast | agente | 49 | 9.153 | 2.198 | 76 | 0,80 | 0,65 | 25,5 |
| ast | humano | 51 | 12.161 | 3.407 | 72 | 0,80 | 0,62 | 18,9 |

Mediana entre projetos (texto):

| Grupo | Medida | Mediana | IC95% | n |
|---|---|---|---|---|
| agente | pct_presentes | 83,33 | [57,50; 88,48] | 49 |
| agente | s90 | 0,86 | [0,77; 0,96] | 49 |
| agente | s365 | 0,73 | [0,49; 0,84] | 49 |
| humano | pct_presentes | 77,82 | [65,71; 85,72] | 52 |
| humano | s90 | 0,89 | [0,83; 0,94] | 52 |
| humano | s365 | 0,70 | [0,48; 0,82] | 52 |

Agente contra humano. A razão de riscos vem de um Cox estratificado por projeto, com erro agrupado (acima de 1: aviso de agente sai mais rápido). O log-rank agregado trata os avisos como independentes e **não deve ser interpretado**.

| Identidade | Razão de riscos | IC95% | p | Dif. S(90) | IC95% | Dif. S(365) | IC95% | p log-rank agregado |
|---|---|---|---|---|---|---|---|---|
| texto | 0,86 | [0,56; 1,31] | 0,478 | 0,007 | [-0,095; 0,095] | 0,041 | [-0,092; 0,167] | < 0,001 |
| regra | 0,85 | [0,52; 1,40] | 0,527 | -0,010 | [-0,107; 0,072] | 0,025 | [-0,106; 0,158] | 0,008 |
| ast | 0,86 | [0,57; 1,30] | 0,474 | -0,001 | [-0,100; 0,080] | 0,032 | [-0,111; 0,163] | 0,006 |

Por família de regra (texto):

| Família | Avisos de agente | Avisos humanos | Razão de riscos | IC95% | p (Holm) |
|---|---|---|---|---|---|
| B | 986 | 1.689 | 0,97 | [0,74; 1,28] | 1,000 |
| C | 784 | 933 | 1,14 | [0,80; 1,62] | 1,000 |
| E | 365 | 351 | 1,10 | [0,58; 2,07] | 1,000 |
| ERA | 779 | 971 | 0,93 | [0,37; 2,34] | 1,000 |
| F | 992 | 1.635 | 0,57 | [0,26; 1,21] | 1,000 |
| PLC | 92 | 360 | 2,29 | [0,30; 17,41] | 1,000 |
| PLE | 0 | 14 | — | — | — |
| PLR | 3.282 | 4.120 | 0,98 | [0,76; 1,27] | 1,000 |
| PLW | 474 | 558 | 1,08 | [0,54; 2,15] | 1,000 |
| SIM | 1.174 | 1.371 | 0,97 | [0,71; 1,34] | 1,000 |

#### Sem testes

| Identidade | Grupo | Projetos | Avisos | Removidos | Presentes (%) | S(90) | S(365) | Removidos por agente (%) |
|---|---|---|---|---|---|---|---|---|
| texto | agente | 49 | 6.054 | 1.581 | 73,9 | 0,80 | 0,62 | 25,2 |
| texto | humano | 52 | 8.729 | 2.255 | 74,2 | 0,81 | 0,64 | 17,1 |
| regra | agente | 49 | 5.505 | 1.264 | 77 | 0,82 | 0,65 | 24,4 |
| regra | humano | 50 | 7.268 | 1.571 | 78,4 | 0,86 | 0,70 | 18,7 |
| ast | agente | 49 | 6.207 | 1.701 | 72,6 | 0,78 | 0,60 | 25,3 |
| ast | humano | 51 | 8.880 | 2.356 | 73,5 | 0,81 | 0,64 | 18,3 |

Mediana entre projetos (texto):

| Grupo | Medida | Mediana | IC95% | n |
|---|---|---|---|---|
| agente | pct_presentes | 81,08 | [50,00; 88,24] | 49 |
| agente | s90 | 0,86 | [0,75; 0,96] | 49 |
| agente | s365 | 0,76 | [0,41; 0,84] | 49 |
| humano | pct_presentes | 76,26 | [65,32; 86,15] | 52 |
| humano | s90 | 0,89 | [0,82; 0,94] | 52 |
| humano | s365 | 0,67 | [0,49; 0,84] | 52 |

Agente contra humano. A razão de riscos vem de um Cox estratificado por projeto, com erro agrupado (acima de 1: aviso de agente sai mais rápido). O log-rank agregado trata os avisos como independentes e **não deve ser interpretado**.

| Identidade | Razão de riscos | IC95% | p | Dif. S(90) | IC95% | Dif. S(365) | IC95% | p log-rank agregado |
|---|---|---|---|---|---|---|---|---|
| texto | 1,14 | [0,89; 1,46] | 0,299 | -0,017 | [-0,104; 0,056] | -0,023 | [-0,148; 0,095] | < 0,001 |
| regra | 1,22 | [0,95; 1,57] | 0,115 | -0,040 | [-0,116; 0,009] | -0,048 | [-0,165; 0,080] | < 0,001 |
| ast | 1,13 | [0,89; 1,45] | 0,317 | -0,030 | [-0,108; 0,027] | -0,048 | [-0,173; 0,067] | < 0,001 |

Por família de regra (texto):

| Família | Avisos de agente | Avisos humanos | Razão de riscos | IC95% | p (Holm) |
|---|---|---|---|---|---|
| B | 852 | 1.507 | 1,01 | [0,77; 1,32] | 1,000 |
| C | 747 | 897 | 1,08 | [0,78; 1,51] | 1,000 |
| E | 192 | 279 | 1,87 | [1,01; 3,49] | 0,434 |
| ERA | 425 | 388 | 1,63 | [0,69; 3,86] | 1,000 |
| F | 502 | 1.150 | 0,77 | [0,40; 1,46] | 1,000 |
| PLC | 61 | 334 | 2,82 | [0,38; 20,88] | 1,000 |
| PLE | 0 | 3 | — | — | — |
| PLR | 2.585 | 3.212 | 1,13 | [0,88; 1,46] | 1,000 |
| PLW | 325 | 345 | 1,15 | [0,71; 1,86] | 1,000 |
| SIM | 364 | 585 | 0,95 | [0,65; 1,39] | 1,000 |

### Exclusão de arquivo como remoção

**Definição usada (análise principal):** um aviso introduzido é removido quando a contagem do seu par (regra, texto da linha) cai **ou o arquivo é apagado**. A exclusão conta como evento no Kaplan–Meier, no Cox e na autoria da remoção, feita pelo commit que apagou. **Sensibilidade:** a exclusão vira censura na data dela, e só a correção é evento.

| Testes | Grupo | Avisos | Eventos | Exclusões de arquivo | % dos eventos | Projetos com exclusão |
|---|---|---|---|---|---|---|
| com | agente | 8.929 | 2.042 | 429 | 21 | 19 |
| com | humano | 12.034 | 3.216 | 578 | 18 | 20 |
| sem | agente | 6.054 | 1.581 | 295 | 18,7 | 15 |
| sem | humano | 8.729 | 2.255 | 353 | 15,7 | 17 |

Os 3 projetos que mais contribuem em cada grupo:

| Testes | Grupo | Projeto | Exclusões | % das exclusões do grupo | % dos eventos do projeto |
|---|---|---|---|---|---|
| com | agente | AgentOps-AI/agentops | 114 | 26,6 | 32,4 |
| com | agente | OEvortex/Webscout | 75 | 17,5 | 68,2 |
| com | agente | langbot-app/LangBot | 53 | 12,4 | 31,2 |
| com | humano | airbytehq/airbyte | 288 | 49,8 | 31,7 |
| com | humano | Significant-Gravitas/AutoGPT | 67 | 11,6 | 16,5 |
| com | humano | langbot-app/LangBot | 48 | 8,3 | 32,4 |
| sem | agente | OEvortex/Webscout | 75 | 25,4 | 68,2 |
| sem | agente | AgentOps-AI/agentops | 55 | 18,6 | 23,5 |
| sem | agente | langbot-app/LangBot | 45 | 15,3 | 29,6 |
| sem | humano | airbytehq/airbyte | 134 | 38 | 54,5 |
| sem | humano | langbot-app/LangBot | 39 | 11 | 28,5 |
| sem | humano | OEvortex/Webscout | 35 | 9,9 | 67,3 |

**Persistência: evento contra censura** (razão de riscos agente/humano; IC95% reamostrando repositórios)

| Testes | Identidade | Exclusão como | Razão de riscos | IC95% | S(90) agente | S(90) humano | S(365) agente | S(365) humano |
|---|---|---|---|---|---|---|---|---|
| com | texto | evento | 0,86 | [0,58; 1,34] | 0,81 | 0,80 | 0,67 | 0,63 |
| com | texto | censura | 0,83 | [0,56; 1,26] | 0,85 | 0,82 | 0,73 | 0,70 |
| com | regra | evento | 0,85 | [0,54; 1,40] | 0,83 | 0,84 | 0,70 | 0,68 |
| com | regra | censura | 0,82 | [0,52; 1,33] | 0,87 | 0,87 | 0,76 | 0,76 |
| com | ast | evento | 0,86 | [0,58; 1,32] | 0,80 | 0,80 | 0,65 | 0,62 |
| com | ast | censura | 0,85 | [0,58; 1,26] | 0,83 | 0,82 | 0,70 | 0,69 |
| sem | texto | evento | 1,14 | [0,91; 1,52] | 0,80 | 0,81 | 0,62 | 0,64 |
| sem | texto | censura | 1,11 | [0,91; 1,47] | 0,83 | 0,83 | 0,67 | 0,70 |
| sem | regra | evento | 1,22 | [0,98; 1,62] | 0,82 | 0,86 | 0,65 | 0,70 |
| sem | regra | censura | 1,19 | [0,97; 1,55] | 0,86 | 0,89 | 0,71 | 0,77 |
| sem | ast | evento | 1,13 | [0,90; 1,49] | 0,78 | 0,81 | 0,60 | 0,64 |
| sem | ast | censura | 1,11 | [0,91; 1,44] | 0,81 | 0,84 | 0,64 | 0,71 |

A razão de riscos inclui 1 em 12 de 12 combinações (testes × identidade × versão), e a diferença de S(t) inclui zero em 24 de 24. **A conclusão sobre persistência não muda ao tratar a exclusão como censura.**

**Autoria da remoção: fração removida por commit de agente (%), total dos avisos**

| Testes | Identidade | Eventos | Avisos de agente | Avisos humanos | Diferença (pontos) |
|---|---|---|---|---|---|
| com | texto | com exclusões | 25,5 [14,6; 38,3] | 18,2 [9,7; 26] | 7,3 [0,2; 17,6] |
| com | texto | só correções | 24,6 [12,9; 37,6] | 15,4 [6,4; 25,3] | 9,1 [0,6; 19,3] |
| com | regra | com exclusões | 24,8 [13,5; 39,5] | 19,1 [10,4; 27,7] | 5,7 [-3,2; 17,4] |
| com | regra | só correções | 23,2 [11; 38,8] | 15,6 [6,5; 27,1] | 7,6 [-2,5; 20,7] |
| com | ast | com exclusões | 25,5 [14; 37,9] | 18,9 [7,2; 26,8] | 6,7 [-0,1; 15,9] |
| com | ast | só correções | 24,5 [12; 37,3] | 16,3 [6,1; 25,8] | 8,1 [0,6; 17,1] |
| sem | texto | com exclusões | 25,2 [13,1; 39] | 17,1 [8,5; 24,7] | 8,1 [-0,9; 18,9] |
| sem | texto | só correções | 24,5 [12,6; 37,9] | 15,1 [6,5; 23,6] | 9,4 [0,7; 19,6] |
| sem | regra | com exclusões | 24,4 [10,6; 40] | 18,7 [8,1; 26,4] | 5,7 [-4; 18,1] |
| sem | regra | só correções | 23,2 [10; 38,6] | 16,4 [6,2; 24,9] | 6,8 [-1,2; 18,5] |
| sem | ast | com exclusões | 25,3 [12,5; 39,1] | 18,3 [7,4; 25,9] | 7 [-0,7; 16,7] |
| sem | ast | só correções | 24,5 [12,1; 36,8] | 16,5 [5,6; 25,3] | 7,9 [0,6; 16,9] |

No piloto publicado (com testes e exclusões, identidade por texto): 64% nos avisos de agente e 31% nos humanos.

**Autoria da remoção por projeto** (unidade principal do estudo)

| Testes | Identidade | Eventos | Mediana agente | Mediana humano | Projetos pareados | Mediana da diferença | IC95% | Agente acima / humano acima |
|---|---|---|---|---|---|---|---|---|
| com | texto | com exclusões | 6,4 | 0 | 37 | 0 | [0; 7,6] | 16 / 6 |
| com | texto | só correções | 7,4 | 0 | 36 | 0 | [0; 6,9] | 15 / 7 |
| com | regra | com exclusões | 7,8 | 0 | 32 | 0 | [0; 7,8] | 15 / 6 |
| com | regra | só correções | 3,7 | 0 | 31 | 0 | [0; 9,7] | 14 / 7 |
| com | ast | com exclusões | 8,6 | 0 | 36 | 0 | [0; 8,4] | 16 / 7 |
| com | ast | só correções | 6,8 | 0 | 35 | 0 | [0; 10,4] | 15 / 8 |
| sem | texto | com exclusões | 5,7 | 0 | 35 | 0 | [0; 7,7] | 15 / 5 |
| sem | texto | só correções | 5,7 | 0 | 35 | 0 | [0; 11,1] | 15 / 6 |
| sem | regra | com exclusões | 3,6 | 0 | 30 | 0 | [0; 8,1] | 14 / 6 |
| sem | regra | só correções | 3,6 | 0 | 30 | 0 | [0; 11,4] | 13 / 7 |
| sem | ast | com exclusões | 6,2 | 0 | 34 | 0 | [0; 9,1] | 15 / 7 |
| sem | ast | só correções | 3,8 | 0 | 34 | 0 | [0; 11,1] | 15 / 7 |

**Leitura.** No total dos avisos, o intervalo da diferença exclui zero em 5 de 12 combinações; na diferença pareada por projeto, em 0 de 12. O total é dominado pelos projetos com mais remoções. A mediana pareada é baixa porque muitos projetos empatam; com testes, identidade por texto e exclusões, entre os 37 pareados o agente fica acima em 16 e o humano em 6. É, no máximo, um **indício fraco** de que avisos introduzidos por agentes são mais removidos por agentes: não foi uma comparação prevista com teste, não tem correção para múltiplas comparações e se confunde com a intensidade de uso de cada projeto.

## 9. Sensibilidades

**Com testes**

| Variante | Avisos/KLOC 12–15 (%) | Complexidade 12–15 (%) | SATD 12–15 (%) | Salto na adoção (avisos/KLOC) | ATT avisos/KLOC |
|---|---|---|---|---|---|
| Principal | -17,3 | 7,1 | -41,3 | -5,11 [-12,36; 2,13] | 5,48 (EP 4,30) |
| Sem projetos com menos de 1 KLOC | -17,8 | 7 | -41,3 | -5,28 [-12,66; 2,10] | 6,21 (EP 4,25) |
| Integradores como agente (limite superior) | -17,3 | 7,1 | -41,3 | -5,06 [-12,31; 2,18] | 5,72 (EP 4,67) |
| Adoção = primeiro PR do AIDev | -19,4 | 6,7 | -41,3 | -4,97 [-12,15; 2,22] | 5,02 (EP 3,54) |
| Sem os meses com limpeza (c ou queda) | -16,9 | 3,7 | -35,9 | -5,92 [-14,37; 2,53] | — |
| Subtraindo limpezas (a) | -12,4 | 5,2 | -38,4 | -4,03 [-11,09; 3,04] | 4,21 (EP 4,04) |
| Subtraindo limpezas (b) | -12,4 | 5,2 | -38,4 | -4,03 [-11,09; 3,04] | 4,21 (EP 4,04) |
| Subtraindo limpezas (c) | -12,6 | 5,5 | -39,2 | -3,96 [-11,05; 3,12] | 4,22 (EP 4,04) |

**Sem testes**

| Variante | Avisos/KLOC 12–15 (%) | Complexidade 12–15 (%) | SATD 12–15 (%) | Salto na adoção (avisos/KLOC) | ATT avisos/KLOC |
|---|---|---|---|---|---|
| Principal | -11 | 7,8 | -33 | -4,68 [-11,95; 2,60] | 5,07 (EP 4,21) |
| Sem projetos com menos de 1 KLOC | -11,3 | 7,8 | -33 | -4,83 [-12,24; 2,58] | 5,78 (EP 4,10) |
| Integradores como agente (limite superior) | -11 | 7,8 | -33 | -4,61 [-11,88; 2,67] | 5,33 (EP 4,52) |
| Adoção = primeiro PR do AIDev | -11 | 7,8 | -33 | -4,48 [-11,69; 2,74] | 4,84 (EP 3,36) |
| Sem os meses com limpeza (c ou queda) | -9,6 | 5,6 | -31,1 | -5,47 [-13,98; 3,04] | — |

| Variante | Testes | QP2: A − H (avisos/KLOC) | QP4: razão de riscos |
|---|---|---|---|
| Principal | com | 3,2 [-0,8; 7] | 0,86 [0,56; 1,31] |
| Principal | sem | 2,7 [-2,7; 7,6] | 1,14 [0,89; 1,46] |
| Sem projetos com menos de 1 KLOC | com | 3,2 [-0,8; 7] | 0,86 [0,56; 1,31] |
| Sem projetos com menos de 1 KLOC | sem | 2,7 [-2,7; 7,6] | 1,14 [0,89; 1,46] |
| Integradores como agente (limite superior) | com | 3,1 [-1,5; 6,9] | 0,86 [0,57; 1,30] |
| Integradores como agente (limite superior) | sem | 3,1 [-2,5; 8,1] | 1,12 [0,89; 1,42] |

As limpezas mudam só as séries mensais. A subtração existe apenas com testes, porque os deltas por commit não os separam; é sensibilidade, não resultado principal.

**Commits de limpeza marcados:** (a) palavra-chave 9.194; (b) sem atualização de dependência 8.555; (c) palavra-chave e muda avisos 2.890; configuração de linter 983; grande queda (à parte) 52. As versões (a) e (b) dão resultados quase iguais porque os commits de dependência quase nunca mudam a contagem de avisos.

**Saem na sensibilidade de pouco Python:** python/python-docs-zh-tw (184 SLOC no mês −1).

O `AGI-Alpha-Agent-v0` foi excluído pelos critérios, então a versão "sem AGI" é o próprio resultado principal.

## 10. Comparação com o piloto

"Piloto recalculado" usa as regras atuais (adoção no instante do commit); o artigo contou a adoção à meia-noite UTC (seção 3). O artigo publicou QP2 e QP4 só com testes.

**QP1: avisos por KLOC, 12 a 15 meses contra o mês −1**

| Testes | Medida | Piloto (5) | Estudo (54) |
|---|---|---|---|
| com | variação mediana (%) | -10,8 | -17,3 |
| com | projetos em queda | 5 de 5 | 46 de 54 |
| com | projetos em alta | 0 de 5 | 8 de 54 |
| sem | variação mediana (%) | 1,3 | -11 |
| sem | projetos em queda | 2 de 5 | 41 de 54 |
| sem | projetos em alta | 3 de 5 | 13 de 54 |
| com → sem | projetos cujo sinal muda ao tirar os testes | 3 de 5 | 7 de 54 |

No piloto, sem os testes o sinal se inverte em 3 de 5 projetos (numbagg 1%, DDNS 92%, PyAirbyte 11%). No estudo, a mediana continua negativa sem os testes.

**QP2: proveniência**

| Testes | Medida | Publicado no artigo (5) | Piloto recalculado (5) | Estudo (54) |
|---|---|---|---|---|
| com | total: avisos/KLOC, existentes, agente (A) (KLOC) | 8,1 (8,36) | 8,1 (8,36) | 10,2 (564,27) |
| com | total: avisos/KLOC, existentes, só humanos (H) (KLOC) | 0,6 (1,75) | 0,6 (1,75) | 10,1 (398,82) |
| com | total: avisos/KLOC, novos, criados por agente (KLOC) | 5 (39,38) | 5 (40,57) | 7,9 (684,91) |
| com | total: avisos/KLOC, novos, criados por humanos (KLOC) | 13,1 (42,96) | 13,4 (41,76) | 9,7 (6.367,07) |
| com | por projeto: quantos têm A acima de H | 3 de 4 | 3 de 4 | 31 de 51 |
| com | por projeto: mediana das diferenças A − H | não publicada | 11,1 | 3,2 |
| sem | total: avisos/KLOC, existentes, agente (A) (KLOC) | — | 8,6 (7,48) | 13,4 (353,28) |
| sem | total: avisos/KLOC, existentes, só humanos (H) (KLOC) | — | 0,6 (1,74) | 13,3 (256,78) |
| sem | total: avisos/KLOC, novos, criados por agente (KLOC) | — | 5,9 (18,30) | 12 (326,76) |
| sem | total: avisos/KLOC, novos, criados por humanos (KLOC) | — | 20,7 (16,23) | 14,8 (3.362,70) |
| sem | por projeto: quantos têm A acima de H | — | 3 de 4 | 29 de 51 |
| sem | por projeto: mediana das diferenças A − H | — | 13,9 | 2,7 |

O artigo comparava **totais** (soma dos avisos sobre a soma das KLOC de todos os projetos). A "mediana das diferenças por projeto" é outra conta, que dá o mesmo peso a cada projeto, e não foi publicada. Entre o publicado e o recalculado, os arquivos existentes dão as mesmas taxas; mudam a contagem de arquivos e, nos novos criados por humanos, a taxa, porque a adoção no instante do commit reclassifica arquivos do dia da adoção.

**QP4: persistência (identidade por texto, total)**

| Testes | Medida | Publicado no artigo (5) | Piloto recalculado (5) | Estudo (54) |
|---|---|---|---|---|
| com | avisos rastreados, agente | 324 | 324 | 8.929 |
| com | avisos rastreados, humano | 235 | 235 | 12.034 |
| com | ainda presentes (%), agente | 74 | 74,4 | 77,1 |
| com | ainda presentes (%), humano | 81 | 80,9 | 73,3 |
| com | S(90), agente | 0,78 | 0,78 | 0,81 |
| com | S(90), humano | 0,81 | 0,81 | 0,80 |
| com | S(365), agente | 0,74 | 0,74 | 0,67 |
| com | S(365), humano | 0,77 | 0,77 | 0,63 |
| com | remoções feitas por agente (%), agente | 64 | 63,9 | 25,5 |
| com | remoções feitas por agente (%), humano | 31 | 31,1 | 18,2 |
| sem | avisos rastreados, agente | — | 188 | 6.054 |
| sem | avisos rastreados, humano | — | 172 | 8.729 |
| sem | ainda presentes (%), agente | — | 75,5 | 73,9 |
| sem | ainda presentes (%), humano | — | 77,9 | 74,2 |
| sem | S(90), agente | — | 0,80 | 0,80 |
| sem | S(90), humano | — | 0,78 | 0,81 |
| sem | S(365), agente | — | 0,75 | 0,62 |
| sem | S(365), humano | — | 0,71 | 0,64 |
| sem | remoções feitas por agente (%), agente | — | 69,6 | 25,2 |
| sem | remoções feitas por agente (%), humano | — | 18,4 | 17,1 |

Na QP4, a regra de adoção não altera os números do piloto: publicado e recalculado coincidem (o publicado está arredondado).

O agregado é dominado pelos projetos com mais avisos; a mediana entre projetos está na seção 8.

## 11. Validação manual

| Amostra | População | Sorteados |
|---|---|---|
| atribuicoes | 9.338 | 196 |
| remocoes | 5.258 | 196 |
| commits_humanos_opcional | 93.043 | 60 |

Sorteio sistemático (semente 42) sobre a lista ordenada por agente e projeto. A planilha de commits humanos é opcional. As definições estão em `validacao/LEIA-ME.md`. Depois de preencher, rode `python amostra_validacao.py --calcular` (IC95% de Wilson). Respostas `dúvida` ficam fora da precisão e são contadas à parte.

`segundo_avaliador.csv` tem 25 atribuições e 25 remoções sorteadas (semente 42) das duas amostras, sem as respostas do primeiro avaliador. O `--calcular` reporta a concordância e o kappa de Cohen nos itens julgados pelos dois.

A precisão ainda **não foi medida**: as planilhas estão em `validacao/` para julgamento manual.

## 12. Limitações e próximos passos

- **Sem grupo nunca tratado.** É a próxima prioridade: ver `plano_controles.md`.
- **Atribuição sem precisão medida** até a validação ser preenchida. Commits de agente sem marca contam como humanos, e
  o squash atribui ao agente ajustes humanos feitos no PR.
- **Outra branch.** Parte do código de PRs integrados por outras branches está em commits contados como humanos; a
  sensibilidade "integradores" dá um limite superior.
- **Identidade dos avisos por texto** conta como novos os avisos de função cuja linha de definição mudou.
- **Amostra humana** sorteada entre commits posteriores à adoção; o sorteio inteiro muda se o conjunto de commits
  humanos muda.
- **Amostra de projetos** vinda do AIDev e filtrada pelos critérios de histórico; não representa todo o GitHub.
- **Avisos do Ruff** aproximam qualidade; não medem defeitos.
