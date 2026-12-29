# Validação manual

Responda sempre `sim`, `não` ou `dúvida`. Use `observacao` para o que justificar a resposta. O segundo avaliador
julga sem ver as respostas do primeiro.

## Atribuições (`atribuicoes.csv`, coluna `correto`)

- **sim:** há evidência de que o commit foi produzido por um agente de codificação (PR aberto por agente,
  assinatura ou branch do agente). **Não se exige que seja o agente indicado** na coluna `agente`.
- **não:** é trabalho humano.
- **dúvida:** há mistura ou faltam evidências.

## Remoções (`remocoes.csv`, colunas `aviso_corrigido` e `autoria_correta`)

Abra `url_introducao` para ver o aviso e `url_remocao` para ver o que o fez sumir.

**`aviso_corrigido`**

- **sim:** o código mudou e o problema deixou de existir.
- **não:** foi reformatação, movimento ou exclusão do arquivo.
- **dúvida:** não dá para decidir pelo diff.

**`autoria_correta`:** o commit de **remoção** (`url_remocao`) é mesmo de quem a coluna `remocao_atribuida_a` diz
(`agente` ou `humano`)? A evidência de agente é a mesma das atribuições, sem exigir um agente específico.

- **sim:** a evidência concorda com a atribuição (para `humano`: não há sinal de agente).
- **não:** a evidência contradiz a atribuição.
- **dúvida:** há mistura ou faltam evidências.

As colunas `grupo` e `agente` dizem quem **introduziu** o aviso; não são julgadas aqui.

## Commits humanos (`commits_humanos_opcional.csv`, coluna `correto`, opcional)

- **sim:** é trabalho humano, como o pipeline atribuiu.
- **não:** há evidência de agente de codificação.
- **dúvida:** há mistura ou faltam evidências.

## Segundo avaliador (`segundo_avaliador.csv`)

50 itens das duas primeiras planilhas. Nas linhas com `amostra = atribuicoes`, preencha só `correto`; nas linhas com
`amostra = remocoes`, preencha só `aviso_corrigido` e `autoria_correta`.

## Cálculo

    cd estudo/pipeline
    python amostra_validacao.py --calcular     # precisão com IC95% (Wilson) e kappa de Cohen, por pergunta
    python gerar_relatorio.py

`dúvida` fica fora da precisão (é contada à parte) e é uma categoria própria no kappa. Para `aviso_corrigido`, a
precisão sai com todas as remoções e só com as que o pipeline marcou como `aviso corrigido`, porque as exclusões de
arquivo são `não` por definição.
