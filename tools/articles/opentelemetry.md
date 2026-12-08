## O caso concreto

Cada serviço da plataforma tem sua própria forma de exportar métricas e logs: um agente de um fornecedor, uma biblioteca de métricas diferente, um formato de log próprio. Trocar o destino dos dados exige alterar o código de todos os serviços. Quando a equipe decide migrar de backend, são semanas de trabalho em dezenas de repositórios, e cada serviço muda de forma ligeiramente diferente.

## O problema que o OpenTelemetry resolve

OpenTelemetry (OTel) é um padrão aberto para gerar, processar e exportar telemetria: traces, métricas e logs. Ele separa três preocupações que antes estavam misturadas no código de cada serviço:

- **Como o sinal é produzido**, pela API e pelo SDK dentro da aplicação.
- **Como o sinal é transportado**, pelo protocolo OTLP.
- **Para onde o sinal vai**, configurado fora do código, em um Collector.

Com essa separação, a aplicação não conhece o backend. Trocar o destino é uma mudança de configuração no Collector, e a instrumentação continua a mesma.

## Sem o conceito

```java
// código acoplado ao backend: trocar o destino exige reescrever o serviço
ClientConfig cliente = new FornecedorX.Cliente("https://ingest.fornecedorx.com", API_KEY);
cliente.enviarMetrica("pedidos.latencia", duracao, Map.of("rota", "/checkout"));
```

## Com o conceito

```java
// a API do OpenTelemetry não sabe para onde o dado vai
Meter meter = GlobalOpenTelemetry.getMeter("pedidos");
DoubleHistogram latencia = meter.histogramBuilder("pedidos.latencia").setUnit("ms").build();
latencia.record(duracao, Attributes.of(AttributeKey.stringKey("rota"), "/checkout"));
```

O destino é definido por variáveis de ambiente, como `OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4317`. Trocar o backend não toca no código.

## API, SDK e instrumentação

Três camadas aparecem em qualquer uso de OTel:

- **API.** O conjunto de interfaces que a aplicação usa para criar spans, métricas e logs. Sem SDK, a API faz operações sem efeito; é segura para bibliotecas dependerem dela.
- **SDK.** A implementação concreta: processa os sinais, aplica amostragem, agrupa lotes (batching) e exporta. É configurada pela aplicação ou pelo ambiente.
- **Instrumentação.** O código que chama a API. Pode ser **automática**, feita por biblioteca ou agente que cria spans sem alterar o código da aplicação, ou **manual**, escrita pela equipe para operações de negócio.

A instrumentação automática cobre HTTP, bancos e mensageria com pouco esforço. A manual cobre o que é específico do domínio, como "pagar pedido" ou "calcular frete".

## Instrumentação automática em Java

O agente Java do OpenTelemetry instrumenta bibliotecas conhecidas por bytecode, sem mudar o código da aplicação:

```
java -javaagent:opentelemetry-javaagent.jar \
     -Dotel.service.name=pedidos \
     -Dotel.exporter.otlp.endpoint=http://collector:4317 \
     -jar pedidos.jar
```

Para as operações de negócio, a instrumentação manual acrescenta spans próprios:

```java
Tracer tracer = GlobalOpenTelemetry.getTracer("pedidos");
Span span = tracer.spanBuilder("pedido.pagar").startSpan();
try (Scope scope = span.makeCurrent()) {
    span.setAttribute("pedido.id", pedido.getId());
    pagamentos.cobrar(pedido);
} finally {
    span.end();
}
```

Os dois se combinam: o span automático de HTTP fica como pai do span manual de negócio, e o trace mostra os dois no mesmo caminho.

## OTLP

OTLP (OpenTelemetry Protocol) é o protocolo de transporte padrão entre SDK, agentes e Collector. Ele existe em duas variantes: gRPC, na porta 4317, e HTTP, na porta 4318. Qualquer backend que entenda OTLP recebe os dados sem adaptação.

## O Collector

O Collector é um processo que recebe, transforma e envia telemetria. Ele é configurado em três tipos de componente:

- **Receivers.** Recebem os dados, por OTLP ou por outros formatos, como Prometheus.
- **Processors.** Transformam os dados: lote, limite de memória, remoção de atributos, amostragem.
- **Exporters.** Enviam os dados aos destinos.

Cada tipo de sinal tem seu pipeline, e os componentes são combinados nele:

```yaml
receivers:
  otlp:
    protocols:
      grpc:
processors:
  memory_limiter:
    limit_mib: 512
  batch:
exporters:
  otlp:
    endpoint: tempo:4317
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp]
```

O `memory_limiter` evita que o Collector cresça até a morte quando o destino fica lento. O `batch` agrupa os dados para reduzir o número de envios.

## Agente e gateway

Em arquiteturas maiores, há dois papéis. Um **agente** roda perto da aplicação, coleta os dados e faz o processamento leve. Um **gateway** centraliza as políticas compartilhadas, como roteamento, amostragem e autenticação. O agente protege a aplicação de falhas de rede; o gateway concentra a configuração.

## Filas, memória e perdas

Quando o destino fica indisponível, o Collector enfileira os dados. Sem limite, a memória cresce até o processo cair. Com `memory_limiter` e filas limitadas, o Collector descarta dados antes de ficar sem memória.

Esses descartes são perdas reais de telemetria, e precisam ser monitorados. O próprio Collector expõe métricas de dados recebidos, enviados e descartados. Um alarme sobre descartes é tão importante quanto um alarme sobre erros da aplicação, porque sem ele a equipe investiga um incidente sem os dados que deveriam existir.

## Amostragem

Traces completos de todas as requisições custam caro em volume. Amostragem reduz esse volume, com um custo: o trace descartado não existe mais quando um problema aparece.

- **Head sampling.** A decisão é tomada no início do trace, pelo SDK, com uma probabilidade. É barata e simples, mas não sabe se a requisição vai falhar. Com `OTEL_TRACES_SAMPLER=parentbased_traceidratio` e `OTEL_TRACES_SAMPLER_ARG=0.1`, o SDK mantém 10% dos traces respeitando a decisão do pai.
- **Tail sampling.** A decisão é tomada depois que os spans do trace chegam, no Collector. Permite manter todos os traces com erro ou com alta latência, com custo de memória, porque o Collector precisa segurar os spans até decidir. O processor `tail_sampling` existe na distribuição contrib do Collector.

Hipótese do exemplo: com head sampling de 10%, um trace de erro é mantido só em um a cada dez casos. Com tail sampling que mantém todos os erros, todo trace com falha é guardado, mesmo que sejam poucos.

## Dados sensíveis

Telemetria é copiada para vários lugares e vive por muito tempo. Atributos com e-mails, tokens, CPFs e dados de cartão não devem chegar ao backend. Remova-os no pipeline, com o processor `attributes` ou `transform`, e não em cada serviço. Assim, a regra vale para todos os serviços e pode ser auditada em um lugar só.

## Como aplicar

Comece pela instrumentação automática, que dá cobertura de HTTP, banco e mensageria em pouco tempo. Adicione spans manuais nas operações de negócio que a equipe precisa diagnosticar. Coloque um Collector entre as aplicações e os backends, e configure o `memory_limiter` e o `batch` desde o início. Monitore descartes e atrasos do próprio pipeline.

## Limites

- A instrumentação automática cria muitos spans. Sem filtro, o volume pode ser maior que o útil; configure quais bibliotecas instrumentar.
- Amostragem reduz custo e também reduz visibilidade. Escolha pela pergunta que a equipe quer responder.
- O ecossistema Java tem ferramentas próprias como Micrometer e Spring Boot Actuator. Elas se integram ao OpenTelemetry, mas os nomes de métricas e atributos podem diferir entre elas.

Artigo: Documentação do Collector | https://opentelemetry.io/docs/collector/
Artigo: Documentação sobre sampling | https://opentelemetry.io/docs/concepts/sampling/
