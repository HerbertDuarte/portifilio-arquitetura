## O caso concreto

Uma compra demora 1,4 segundo para ser concluída. O gateway registra o tempo total, mas não diz onde ele foi gasto. A investigação passa por quatro serviços, dois bancos e uma fila. Cada equipe examina seus logs e conclui que a culpa está em outro lugar. Sem uma forma de seguir a mesma compra por todos os serviços, a investigação dura horas.

## O problema que o tracing distribuído resolve

Em um sistema com vários serviços, uma operação de negócio atravessa muitos processos. Cada processo tem seus logs e métricas, sem uma ligação entre eles. Para responder "onde a compra 4bf9 gastou tempo", seria necessário juntar manualmente os registros de cada serviço, pelo horário e por palpite.

Tracing distribuído resolve isso com um identificador comum: cada operação recebe um Trace ID, e cada trecho dela, um Span ID. Os trechos se organizam em uma árvore que mostra o caminho completo, com a duração de cada um.

## Conceitos básicos

- **Trace.** A operação completa, como uma compra. Tem um Trace ID único.
- **Span.** Um trecho da operação, com início, fim, nome e atributos. Tem um Span ID.
- **Relação pai e filho.** Um span pode ter filhos. A chamada ao banco é filha do pedido, que é filho do gateway.
- **Correlation ID.** Um identificador de correlação mais simples, muitas vezes só uma string enviada em cabeçalhos. O trace é a versão estruturada desse conceito, com spans e durações.

## Sem o conceito

```
[gateway]  2024-05-10 10:01:03.120  recebeu compra 42   duração 1400 ms
[pedidos]  2024-05-10 10:01:03.180  criando pedido       duração ?
[banco]    2024-05-10 10:01:03.200  consulta lenta       duração ?
```

Os registros não têm identificador comum. Para ligar as linhas, é preciso confiar no horário, que nem sempre coincide entre máquinas.

## Com o conceito

```
trace 4bf92f3577b34da6a3ce929d0e0e4736
├─ gateway  POST /compras                1400 ms
│  └─ pedidos  criarPedido               1380 ms
│     ├─ estoque  reservar                300 ms   (paralelo)
│     └─ banco  SELECT pedidos          1200 ms
```

A árvore mostra que o banco ocupa 1.200 ms dos 1.400 ms, e que o estoque roda em paralelo sem bloquear o resultado.

## Propagação de contexto

A propagação é o mecanismo que transporta o Trace ID e o Span ID pai entre processos. Sem ela, cada serviço começa um trace novo e a árvore se quebra.

Em HTTP, o padrão é o cabeçalho `traceparent`, definido pelo W3C Trace Context:

```
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

O formato tem quatro partes: versão (`00`), Trace ID de 16 bytes em hexadecimal, ID do span pai de 8 bytes e flags (`01` indica que o trace foi amostrado). Cada serviço lê o cabeçalho, cria um span filho e envia o cabeçalho atualizado para a próxima chamada.

O cabeçalho `tracestate` carrega informações específicas de cada fornecedor. O **Baggage** carrega pares chave-valor que atravessam toda a cadeia, como `tenant=acme`. Use Baggage com parcimônia, porque ele é enviado a todos os serviços, inclusive aos externos, e não deve conter dados sensíveis.

Com o OpenTelemetry, a propagação em chamadas HTTP feitas por bibliotecas instrumentadas acontece sozinha. Em chamadas manuais, é preciso injetar o contexto no cabeçalho:

```java
TextMapSetter<HttpRequest.Builder> setter = (carrier, chave, valor) -> carrier.header(chave, valor);
GlobalOpenTelemetry.getPropagators().getTextMapPropagator()
    .inject(Context.current(), requisicao, setter);
```

## Mensageria assíncrona

Em filas, o produtor não espera a resposta do consumidor, então o trace precisa atravessar a mensagem. O produtor cria um span e coloca o contexto nos cabeçalhos da mensagem. O consumidor lê o contexto e cria um span.

Há duas formas de relacionar os spans:

- **Filho.** O consumidor cria um span filho do produtor. Adequado quando o processamento começa logo após a publicação e faz parte da mesma operação.
- **Link.** O span do consumidor aponta para o contexto do produtor sem ser filho dele. Adequado quando a mensagem pertence a vários traces, como um lote de pedidos, ou quando o processamento começa muito depois da publicação.

A espera na fila aparece como o intervalo entre o fim do produtor e o início do consumidor. Sem o contexto propagado, esse intervalo some e o consumidor parece rápido.

## Somar spans pode enganar

Em chamadas paralelas, somar a duração dos spans supera o tempo real da operação. No exemplo da árvore, a soma é de 1.400 + 1.380 + 300 + 1.200 = 4.280 ms, mas a operação leva 1.400 ms, porque o estoque corre em paralelo com o banco.

Para encontrar o que atrasa a resposta, procure o **caminho crítico**: a sequência de spans cujo fim determina o fim do pai. No exemplo, o caminho crítico passa pelo banco, não pelo estoque.

## Lacunas de instrumentação

Um intervalo dentro de um span pai sem nenhum span filho indica uma lacuna de instrumentação: algo acontece ali, mas nenhum span registra. Trate-a como dívida de observabilidade antes de concluir que o tempo está em outro lugar. Muitas vezes é uma chamada manual sem instrumentação, ou uma biblioteca sem suporte.

## Amostragem

Um trace amostrado mostra o que aconteceu naquela operação, não a frequência do problema. Se 1% das compras são amostradas, um problema que afeta 5% das compras aparece em poucos traces. Para saber a frequência, combine traces com métricas.

O sampling decide quais traces são guardados. Head sampling decide no início, tail sampling decide depois que os spans chegam, como descrito na página de OpenTelemetry. A escolha precisa considerar as perguntas que a equipe quer responder.

## Como aplicar

Adote o cabeçalho `traceparent` como padrão em todos os serviços, inclusive os externos que aceitam. Instrumente as bibliotecas de HTTP, banco e mensageria antes de escrever spans manuais. Garanta que o Trace ID aparece nos logs, para ligar os dois sinais. Revise as lacunas de instrumentação quando um trace parecer incompleto.

## Limites

- Tracing aumenta o volume de dados e a latência, por pouco que seja. Use amostragem em produção.
- Spans de mensageria podem ser difíceis de correlacionar quando o consumidor reprocessa mensagens antigas. Links resolvem parte do problema.
- Um trace mostra o caminho de uma operação. Para tendências e alarmes, use métricas.

Artigo: OpenTelemetry, propagação de contexto | https://opentelemetry.io/docs/concepts/context-propagation/
