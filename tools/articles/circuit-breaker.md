## O caso concreto

O serviço de checkout chama uma API de pagamentos que começa a responder com lentidão. Cada chamada espera até o timeout de 5 segundos. As threads do checkout ficam presas esperando, o pool de conexões se esgota, e rotas que não dependem de pagamento, como a consulta de catálogo, também param. Uma dependência lenta derrubou um sistema inteiro.

## O problema que o circuit breaker resolve

Sem proteção, cada requisição que chega ao checkout insiste em uma dependência que já sabe-se estar falhando. Isso causa três danos:

- **Espera desperdiçada.** Cada chamada consome segundos de thread para receber uma falha provável.
- **Falha em cascata.** O chamador fica lento por causa da espera, e o chamador do chamador também. A falha sobe pela cadeia.
- **Sobrecarga na dependência recuperável.** Enquanto ela tenta se recuperar, recebe o tráfego normal inteiro.

O circuit breaker observa as chamadas e, quando detecta falhas em excesso, para de encaminhá-las. As chamadas recusadas falham imediatamente, sem consumir recursos.

## Sem o conceito

```java
public Pagamento cobrar(Pedido pedido) {
    // Cada chamada espera até o timeout, mesmo que a API esteja caída há minutos
    return pagamentosClient.cobrar(pedido);
}
```

## Com o conceito

```java
CircuitBreakerConfig config = CircuitBreakerConfig.custom()
    .slidingWindowType(SlidingWindowType.COUNT_BASED)
    .slidingWindowSize(20)                 // janela das últimas 20 chamadas
    .minimumNumberOfCalls(20)              // sem volume mínimo, não abre
    .failureRateThreshold(50)              // abre se 50% das chamadas falharam
    .waitDurationInOpenState(Duration.ofSeconds(30))
    .permittedNumberOfCallsInHalfOpenState(3)
    .build();

CircuitBreaker cb = CircuitBreaker.of("pagamentos", config);

public Pagamento cobrar(Pedido pedido) {
    return cb.executeSupplier(() -> pagamentosClient.cobrar(pedido));
}
```

Quando o circuito está aberto, `executeSupplier` lança `CallNotPermittedException` na hora. O chamador decide o que fazer: mostrar uma mensagem, enfileirar o pedido ou usar um fallback.

Com Spring Cloud CircuitBreaker, a mesma ideia aparece com um fallback explícito:

```java
return circuitBreakerFactory.create("pagamentos")
    .run(() -> pagamentosClient.cobrar(pedido),
         erro -> Pagamento.pendenteDeAnalise(pedido));
```

## Estados

O circuito tem três estados:

| Estado | O que acontece com as chamadas | Transição |
| --- | --- | --- |
| Fechado | Passam para a dependência; falhas são contadas na janela | Abre quando a taxa de falhas cruza o limite, com volume mínimo |
| Aberto | Recusadas localmente (fail fast) | Após o tempo de espera, vai para meio aberto |
| Meio aberto | Um número limitado de chamadas de teste passa | Sucesso fecha o circuito; falha volta a abri-lo |

No estado aberto, o chamador recebe a resposta imediatamente. No meio aberto, as poucas chamadas de sondagem verificam se a dependência voltou sem liberar a rajada inteira de volta.

## Janela e volume mínimo

A janela define quais chamadas contam. Pode ser contada por número de chamadas (as últimas 20) ou por tempo (os últimos 60 segundos). O volume mínimo impede que o circuito abra com poucos dados: duas falhas em duas chamadas são ruído em um serviço que recebe dez requisições por minuto.

Hipótese do exemplo: janela de 20 chamadas, volume mínimo de 20 e limite de 50% de falhas. Com essa configuração, o circuito só abre depois de ver pelo menos 10 falhas nas últimas 20 chamadas.

## Quais erros contam

Só falhas de infraestrutura devem contar: timeout, conexão recusada e `5xx`. Erros de negócio, como `400` ou uma recusa de cartão, são respostas válidas da dependência. Se contarem, um volume grande de recusas legítimas abre o circuito e bloqueia pagamentos que funcionariam.

Em Resilience4j, isso se configura com listas de exceções que registram falha ou são ignoradas. A regra é a mesma em qualquer biblioteca: classifique cada erro pelo que ele diz sobre a saúde da dependência.

## Fallback e degradação

Fallback é a alternativa quando o circuito recusa a chamada. A escolha é uma decisão de negócio, não técnica:

- **Aceitável.** Recomendações genéricas no lugar das personalizadas; valor em cache de alguns minutos; pedido aceito e cobrado depois, com aviso ao cliente.
- **Inaceitável.** Autorizar um pagamento com saldo presumido; confirmar uma reserva sem verificar o estoque.

Degradação graciosa é o conjunto dessas alternativas: o sistema continua oferecendo a parte que consegue, com uma experiência reduzida.

## Retry, deadline e circuito juntos

O circuito fica fora da política de retry. Cada tentativa passa pelo circuito e respeita o deadline do chamador. Retry dentro de um circuito aberto só gasta tempo, porque todas as tentativas serão recusadas.

## Limites e sinais de produção

O circuito protege capacidade e reduz a espera em cascata, mas precisa de calibração por dependência. Um limite que abre com facilidade demais torna o serviço instável; um que abre tarde demais não protege.

Acompanhe transições por hora, chamadas recusadas por estado, tempo em estado aberto e a fração de sondagens bem-sucedidas. Aberturas frequentes indicam limite mal calibrado ou dependência instável. Circuito aberto por muito tempo indica que a dependência precisa de ação, não de mais espera.

Artigo: Azure Architecture Center, padrão Circuit Breaker | https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
