## O caso concreto

A equipe de plataforma recebe um alarme a cada pico de erro de dois minutos, e a cada alarme alguém acorda para investigar. Metade dos picos some sozinha antes de qualquer ação. A outra metade é uma falha que dura horas e passa quase despercebida, porque cada erro isolado parece pequeno. O alarme não diz se o serviço está cumprindo a promessa que faz aos usuários.

## O problema que SLO e error budget resolvem

Confiabilidade absoluta não existe, e buscá-la custa caro. Um serviço com 100% de disponibilidade exigiria desligar qualquer mudança. O SLO define quanta falha é aceitável, e o error budget transforma essa tolerância em um recurso que a equipe pode consumir, planejar e proteger.

Com a meta definida, a conversa muda. Em vez de "o serviço caiu, por que?", a pergunta passa a ser "quanto do orçamento do mês já foi gasto, e na velocidade atual, quando ele acaba?".

## SLI, SLO e SLA

Três termos são usados com frequência e não são sinônimos:

- **SLI (Service Level Indicator)** é a medida. Uma fração de eventos bons sobre eventos válidos, observada na perspectiva do usuário. Exemplo: requisições com resposta 2xx em menos de 300 ms, dividido por todas as requisições válidas.
- **SLO (Service Level Objective)** é a meta sobre o SLI em uma janela. Exemplo: 99,9% das requisições boas em 30 dias.
- **SLA (Service Level Agreement)** é um compromisso contratual, com consequências, como créditos ou multas. Normalmente é menos exigente que o SLO, para que a equipe tenha margem para cumpri-lo.

O SLI deve ser medido onde o usuário sente o problema. Um SLI medido só no servidor não vê falhas de rede entre o cliente e o balanceador.

## Sem o conceito e com o conceito

Sem SLO, o alarme dispara com qualquer pico, a qualquer hora:

```
if (taxa_erro_5min > 0.01) alarmar();   // um minuto ruim acorda a equipe
```

Com SLO, o alarme usa burn rate em duas janelas. Para um SLO de 99,9%, a taxa permitida é 0,001:

```
(
  sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
  > 14 * 0.001
)
and
(
  sum(rate(http_requests_total{status=~"5.."}[1h])) / sum(rate(http_requests_total[1h]))
  > 6 * 0.001
)
```

Um pico de cinco minutos cumpre só a primeira condição e não dispara. Uma falha que dura uma hora cumpre as duas.

## Como calcular o SLI

O SLI é uma razão de eventos. Em Prometheus, um exemplo para requisições do checkout:

```
sum(rate(http_requests_total{rota="/checkout", status=~"2.."}[30d]))
/
sum(rate(http_requests_total{rota="/checkout", status!~"4.."}[30d]))
```

O numerador conta as requisições boas (2xx). O denominador conta as válidas, excluindo `4xx`, que são erros do cliente e não da plataforma. Essa escolha é uma decisão: incluir `4xx` no denominador é possível, mas penaliza o serviço por erros que ele não causou.

Hipótese do exemplo: o SLI usa as requisições de checkout, excluindo 4xx. Outra escolha poderia medir apenas latência, mas nesse caso a meta precisa dizer qual latência conta como boa.

## O orçamento de erro

O orçamento de erro é a fração que pode falhar. Com SLO de 99,9%, o orçamento é de 0,1%.

Hipótese do exemplo: tráfego constante de um milhão de requisições em 30 dias. O orçamento é de mil falhas no período inteiro. Cada falha consome parte dele, e um incidente grande pode esgotá-lo de uma vez.

O orçamento é um recurso. A equipe pode gastá-lo em mudanças arriscadas, em experimentos e em manutenção. Quando ele acaba, a política define o que acontece: congelar mudanças e priorizar confiabilidade, até o orçamento se recuperar.

## Burn rate

O burn rate mede a velocidade de consumo do orçamento. É a taxa de erro observada dividida pela taxa de erro permitida:

burn rate = taxa de erro observada / (1 − SLO)

Com SLO de 99,9%, a taxa permitida é de 0,1%:

| Erro observado | Burn rate | Tempo para esgotar o orçamento de 30 dias |
| --- | --- | --- |
| 0,1% | 1× | 30 dias |
| 1% | 10× | 3 dias |
| 5% | 50× | cerca de 14 horas |

Com burn rate de 1×, o orçamento acaba exatamente no fim da janela. Com 10×, acaba em três dias. O burn rate indica urgência melhor que a taxa de erro isolada, porque converte o erro em tempo até a falha da meta.

## Alertas por janelas

Um alarme que dispara com qualquer erro gera ruído. Um alarme que espera muito tempo chega tarde. O alerta por burn rate combina duas janelas:

- Uma **janela curta** (5 minutos) detecta falhas rápidas, mas reage a picos.
- Uma **janela longa** (1 hora) confirma que a falha é persistente.

O alerta dispara quando as duas passam do limite. Os limiares do exemplo são ilustrativos: 14× na janela curta e 6× na longa.

Um pico breve dispara a janela curta, mas não a longa. Uma falha persistente dispara as duas. A diferença entre os dois casos é o que a equipe precisa saber: o primeiro não exige ação imediata, o segundo exige.

## Volume mínimo

Em serviços com pouco tráfego, poucas falhas mudam a taxa de forma grande. Hipótese: com 20 requisições por hora, uma única falha equivale a 5% da janela, o que dispara um alarme sem que nada grave esteja acontecendo. Exija um número mínimo de requisições antes de avaliar a taxa.

## Alertas e ação

Um alerta sem ação definida vira ruído. Para cada alerta, defina:

- **Quem é acionado.** A equipe de plantão para alertas de burn rate alto; um ticket para alertas lentos.
- **O que fazer.** Verificar a dependência, reverter a última mudança, reduzir a carga.
- **O que não fazer.** Congelar o serviço por causa de um pico já encerrado.

Alertas rápidos pedem ação humana imediata. Alertas lentos pedem investigação no próximo dia útil.

## Transportar os parâmetros

Ao aplicar o modelo a outro serviço, revise cada parâmetro:

- A meta do SLO, que depende da expectativa dos usuários daquele serviço.
- A janela, que pode ser de 7 ou de 30 dias conforme o ritmo de mudanças.
- O volume mínimo, que depende do tráfego.
- A fonte de erros, por exemplo se `4xx` contam ou não.
- A ação esperada para cada alerta.

Copiar os números de outro serviço sem revisá-los produz alarmes que não refletem o comportamento real.

## Como aplicar

Comece com um único SLO para a jornada mais importante do usuário, medido no ponto mais próximo dele. Calcule o orçamento e o burn rate. Crie dois alertas por burn rate, um rápido e um lento, cada um com ação definida. Revise a meta depois de três meses, com dados reais.

## Limites

- SLO não substitui a análise do incidente. O orçamento mostra quanto foi gasto, não por que.
- Metas muito altas congelam o desenvolvimento; metas muito baixas não protegem o usuário. A meta é uma decisão de produto e de engenharia juntos.
- Métricas de SLO precisam ser confiáveis. Um SLI que falha silenciosamente produz um orçamento falso.

Artigo: Google SRE Workbook, alertas por SLO | https://sre.google/workbook/alerting-on-slos/
