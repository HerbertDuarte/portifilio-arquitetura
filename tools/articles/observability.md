## O caso concreto

O painel de latência do serviço de pedidos mostra média de 236 ms, um número que parece saudável. Mesmo assim, a equipe de suporte recebe reclamações de clientes que esperam mais de 3 segundos no checkout. A média esconde o problema: 98% das requisições são rápidas, e 2% são muito lentas. Sem olhar a distribuição, não há como saber que parte dos clientes sofre e por quê.

## O problema que a observabilidade resolve

Monitoramento responde perguntas que a equipe já sabe fazer: o serviço está no ar? A latência passou do limite? Observabilidade permite responder perguntas que ninguém pensou em fazer antes. Um sistema observável deixa-se interrogar com dados suficientes para explicar um comportamento novo, sem reimplantar código para descobrir o que aconteceu.

A observabilidade se apoia em três tipos de sinal, cada um com um papel:

- **Métricas.** Números agregados ao longo do tempo. Respondem "quanto" e "quando", e servem para alarmes e tendências.
- **Traces.** O caminho de uma operação pelos serviços. Respondem "onde" o tempo foi gasto.
- **Logs.** Registros de eventos com contexto. Respondem "o que aconteceu" em um momento específico.

## Média e cauda

Considere 100 requisições: 98 respondem em 180 ms e 2 em 3 s. A média é de 236,4 ms. Pelo método do posto mais próximo, o p50 é de 180 ms, e o p99 é de 3.000 ms, porque a posição 99 cai entre as duas respostas lentas.

A média combina tudo em um número só e esconde a cauda, onde estão os clientes que sofrem. Percentis mostram a distribuição: p50 é a resposta típica, p95 e p99 mostram a experiência dos clientes mais afetados. Por isso o painel de latência deve mostrar pelo menos p50, p95 e p99.

## Sem o conceito

```java
long soma = 0;
for (long latencia : latencias) soma += latencia;
double media = (double) soma / latencias.size();   // um número que esconde a cauda
```

## Com o conceito: histogramas

Um histograma guarda a contagem de requisições em faixas de latência. Com ele, o percentil é calculado a partir dos buckets, por janela de tempo e por recorte.

```java
Timer timer = Timer.builder("pedidos.latencia")
    .publishPercentileHistogram()     // Micrometer publica os buckets
    .tag("rota", "/checkout")
    .register(registry);
timer.record(duracao);
```

No Prometheus, o percentil de uma janela é calculado a partir dos buckets:

```
histogram_quantile(0.99,
  sum by (le) (rate(http_server_requests_seconds_bucket{rota="/checkout"}[5m])))
```

A consulta responde qual é o p99 do checkout nos últimos cinco minutos. O histograma não guarda cada latência, então o percentil é uma aproximação limitada pelos buckets escolhidos.

## Tipos de métrica

- **Counter.** Cresce sempre, por exemplo o total de requisições. Para ver a taxa, calcule a derivada em uma janela.
- **Gauge.** Sobe e desce, por exemplo a quantidade de conexões abertas.
- **Histogram.** Distribuição de valores em buckets, como a latência.

Escolher o tipo errado produz gráficos enganosos. Um counter plotado sem derivada parece uma linha que só sobe e não diz nada sobre o ritmo atual.

## Métodos: RED, USE e Golden Signals

Três conjuntos de métricas dão um ponto de partida:

- **RED** (Rate, Errors, Duration), para serviços que recebem requisições: taxa de requisições, taxa de erros e distribuição de duração.
- **USE** (Utilization, Saturation, Errors), para recursos como CPU, disco e pools de conexões: utilização, saturação (trabalho esperando) e erros.
- **Golden Signals**, do livro do Google SRE: latência, tráfego, erros e saturação. É um resumo próximo do RED, com saturação explícita.

Use RED para os serviços e USE para os recursos. Os dois juntos respondem a maioria das perguntas de capacidade.

## Cardinalidade

Cardinalidade é o número de combinações possíveis de valores de rótulos. Cada combinação gera uma série temporal, com custo de armazenamento e consulta.

Rótulos como `rota`, `status` e `região` têm conjuntos pequenos e são bons. Rótulos como `usuario_id` ou `pedido_id` têm milhões de valores e explodem a cardinalidade, derrubando o sistema de métricas. Esses identificadores pertencem a logs e traces, onde são pesquisados por valor exato.

Hipótese do exemplo: 50 rotas, 5 códigos de status e 10 regiões geram 2.500 séries. Adicionar um rótulo de `usuario_id` com 100.000 usuários multiplica o número de séries por 100.000.

## Da métrica à investigação

Um exemplo de investigação mostra como os sinais se conectam:

1. O alarme indica que o p99 do checkout passou de 2 s.
2. O painel por rota mostra que a alta é concentrada em `/checkout/pagamento`.
3. Um **exemplar** (uma requisição representativa ligada ao bucket do histograma) leva ao trace daquela requisição.
4. O trace mostra que 1,2 s do tempo estão em uma consulta ao banco de fraude.
5. Os logs estruturados com o `trace_id` daquela requisição mostram o erro de conexão que causou a espera.

Cada passo usa um sinal diferente, e o `trace_id` é a chave que os liga. Sem o identificador comum, cada sinal vira uma investigação separada.

## Logs estruturados

Log estruturado é um registro com campos, não uma frase de texto:

```json
{"nivel":"WARN","msg":"timeout na dependência","servico":"pagamentos",
 "trace_id":"4bf92f3577b34da6a3ce929d0e0e4736","dependencia":"fraude","duracao_ms":3012}
```

Campos padronizados permitem filtrar por `trace_id`, por serviço ou por dependência. Em Loki, por exemplo, uma consulta como `{servico="pagamentos"} |= "4bf92f35"` localiza os logs de uma requisição.

Não registre dados sensíveis nos logs: senhas, tokens e dados de cartão nunca devem aparecer, mesmo em ambiente de teste.

## Health checks

Health checks respondem se o serviço está pronto para receber tráfego. Separe dois tipos:

- **Liveness.** O processo está vivo? Se não, o orquestrador deve reiniciá-lo.
- **Readiness.** O serviço pode receber requisições agora? Se não, o balanceador deve tirá-lo da rotação, sem reiniciar.

Um health check que verifica dependências externas pode derrubar o serviço inteiro quando uma dependência cai. Para readiness, verifique o que o serviço precisa para atender, e para liveness, apenas se o processo responde.

No Spring Boot, o Actuator expõe esses endpoints. Em `application.properties`, `management.endpoints.web.exposure.include=health,prometheus` publica o health check e as métricas para o Prometheus.

## Como aplicar

Comece pelo RED em cada serviço, com histogramas de latência e os rótulos de baixa cardinalidade. Adicione o USE nos recursos que limitam a capacidade. Conecte os três sinais com um identificador comum e padronize os logs como registros com campos. Só então construa dashboards: cada painel deve responder uma pergunta concreta.

## Limites

- Percentis agregados entre instâncias não se combinam. A média de p99 de duas instâncias não é o p99 do conjunto. Agregue histogramas e calcule o percentil depois.
- Métricas são agregadas, então não mostram uma requisição específica. Para isso servem traces e logs.
- Mais sinais custam mais. Defina retenção e amostragem conforme as perguntas que a equipe precisa responder.

Artigo: OpenTelemetry, introdução à observabilidade | https://opentelemetry.io/docs/concepts/observability-primer/
