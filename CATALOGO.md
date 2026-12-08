# Catálogo de arquitetura de software

O portfólio terá 17 páginas derivadas das seguintes abas de `roadmap_backend.html`.

- Consistência e transações distribuídas
- Resiliência, Circuit Breaker e Retry
- Observabilidade e OpenTelemetry

A ordem dá mais peso ao que um dev backend consegue aplicar em produção, explicar em entrevistas e usar em decisões de arquitetura. Entre temas com utilidade semelhante, vêm primeiro os que cabem em um post com um problema reconhecível, uma mudança visível e uma lição prática. O potencial de alcance é uma hipótese editorial. Depois dos primeiros posts, usar impressões para comparar a distribuição, salvamentos para avaliar utilidade e visualizações para comparar publicações em vídeo. [Orientações do LinkedIn para vídeos](https://www.linkedin.com/business/talent/blog/talent-acquisition/how-create-videos-for-linkedin-feed) · [Análise de publicações](https://www.linkedin.com/help/linkedin/answer/a516971)

## Prioridade de implementação

### Primeira leva

As três primeiras páginas usam o mesmo cenário de pagamento em pontos diferentes da falha. Saga e Outbox ampliam o cenário para pedidos, estoque e eventos. A página de tracing mostra como diagnosticar esse tipo de sistema em produção. [AWS Cloud Design Patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/) · [Retries na AWS](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html) · [Propagação de contexto em OpenTelemetry](https://opentelemetry.io/docs/concepts/context-propagation/)

| Ordem | Página | Aplicação profissional | Gancho para a animação |
| --- | --- | --- | --- |
| 1 | Idempotência · `/idempotency` | Proteger APIs e consumidores contra efeitos duplicados. | O cliente tenta pagar de novo após um timeout. O contador mostra uma ou duas cobranças. |
| 2 | Retry, timeout e backoff · `/retry-backoff` | Tratar falhas transitórias sem esgotar o prazo da operação nem amplificar a carga. | Vários clientes repetem juntos. Com jitter, as tentativas se espalham no tempo. |
| 3 | Circuit Breaker · `/circuit-breaker` | Impedir que uma dependência instável derrube fluxos que poderiam continuar. | O circuito abre após uma sequência de falhas e testa a recuperação em meio aberto. |
| 4 | Saga Pattern · `/saga-pattern` | Coordenar operações entre serviços com bancos próprios e lidar com falhas parciais. | O pagamento falha depois da reserva de estoque. A saga libera a reserva. |
| 5 | Transactional Outbox · `/transactional-outbox` | Evitar a perda do evento quando a gravação no banco e o envio ao broker falham de forma independente. | O processo cai logo após o commit. A compra existe e o evento ainda pode ser publicado. |
| 6 | Tracing distribuído · `/distributed-tracing` | Localizar a origem de erros e latência entre serviços, bancos e filas. | Uma compra leva segundos. A linha do tempo mostra onde o tempo foi gasto. |

### Segunda leva

| Ordem | Página | Aplicação profissional | Gancho para a animação |
| --- | --- | --- | --- |
| 7 | Isolamento de transações · `/transaction-isolation` | Proteger atualizações concorrentes e escolher o isolamento e o lock adequados. | Dois clientes reservam a última unidade do estoque ao mesmo tempo. |
| 8 | Rate Limiting · `/rate-limiting` | Definir cotas de tráfego e controlar rajadas na entrada da API. | Uma rajada de requisições consome os tokens até a API começar a devolver 429. |
| 9 | Backpressure e sobrecarga · `/backpressure` | Proteger filas, workers e recursos compartilhados quando a capacidade se esgota. | A fila cresce mais rápido que os workers conseguem processar. A admissão de trabalho muda. |
| 10 | Observabilidade · `/observability` | Investigar incidentes cruzando logs, métricas e traces. | A média de latência parece saudável. O p99 revela clientes esperando muito mais. |
| 11 | OpenTelemetry · `/opentelemetry` | Instrumentar serviços e montar um pipeline do SDK ao Collector e aos destinos. | A telemetria sai do serviço, passa por processamento e chega aos destinos de cada sinal. |
| 12 | Modelos de consistência · `/consistency-models` | Escolher garantias de leitura e lidar com divergência entre réplicas. | O usuário atualiza um dado e recebe o valor antigo de outra réplica. |
| 13 | SLO e Error Budget · `/slo-error-budget` | Definir metas de confiabilidade e alertar conforme a velocidade de consumo do orçamento. | Um pico breve e uma falha persistente consomem o mesmo orçamento em ritmos diferentes. |

### Terceira leva

| Ordem | Página | Aplicação profissional | Gancho para a animação |
| --- | --- | --- | --- |
| 14 | CQRS e Event Sourcing · `/cqrs-event-sourcing` | Avaliar a separação de leitura e escrita e a persistência por eventos como decisões independentes. | Uma projeção é apagada e reconstruída a partir do histórico de eventos. |
| 15 | Locks distribuídos · `/distributed-locks` | Proteger acesso concorrente a recursos e tratar o risco de um detentor com lease expirado voltar a escrever. | Um worker pausa e volta depois que outro já adquiriu o lock. O token permite rejeitar a escrita antiga. |
| 16 | Testes de resiliência · `/resilience-testing` | Validar respostas a falhas e recuperação com experimentos reproduzíveis. | Uma dependência fica lenta sob carga e o gráfico mostra como os serviços se recuperam. |
| 17 | Ledger de partidas dobradas · `/double-entry-ledger` | Modelar operações financeiras auditáveis e reconciliar divergências. | Um pagamento altera duas contas, e um estorno acrescenta lançamentos que preservam o histórico. |

## Conceitos mantidos dentro das páginas

### Consistência e transações distribuídas

- **Idempotência.** Chaves, deduplicação de eventos, Transactional Inbox e tratamento de mensagens repetidas.
- **Saga e Outbox.** Atomicidade distribuída, coreografia, orquestração e compensações em Saga, com 2PC como comparação. Dual write, CDC e garantias entre banco e broker em Outbox, incluindo como a publicação pode ser repetida e por que o consumidor precisa lidar com isso.
- **Isolamento.** ACID, níveis de isolamento, dirty read, non-repeatable read, phantom read, lost update, race conditions e locks otimista e pessimista.
- **Modelos de consistência e locks.** BASE, consistência forte e eventual, CAP, PACELC, linearizabilidade, quórum, replicação síncrona e assíncrona e split brain. Explicar consenso, Raft e Paxos como contexto de coordenação. Mostrar fencing tokens, clock skew e limites dos locks na página de locks distribuídos.
- **Histórico e reconciliação.** Versionamento de entidades e eventos em CQRS e Event Sourcing. Ordenação de eventos como contexto de reconstrução. Reconciliação de inconsistências e garantias financeiras na página de ledger.

### Resiliência, Circuit Breaker e Retry

- **Retry e Circuit Breaker.** Retry inclui timeout, deadline e sua propagação, erros transitórios e permanentes, backoff exponencial, jitter, retry storm, thundering herd e retry budget. Circuit Breaker inclui estados, fail fast, fallback, degradação graciosa e falhas em cascata. Ilustrar políticas por serviço com Resilience4j e Spring Cloud Circuit Breaker como exemplos.
- **Sobrecarga.** Token bucket e leaky bucket ficam em Rate Limiting. Bulkhead, isolamento de recursos, load shedding, connection pooling e aplicação a consumidores de eventos ficam em Backpressure. Load balancing entra como contexto de capacidade e distribuição.
- **Testes.** Chaos engineering, injeção de falhas com Toxiproxy, carga, stress e recuperação. Usar tolerância a falhas, alta disponibilidade, SPOF, RPO, RTO, recuperação de desastres e redundância Multi-AZ e Multi-Region como contexto para explicar quais falhas testar e o que medir.

### Observabilidade e OpenTelemetry

- **Observabilidade.** Monitoramento, logs estruturados, latência, throughput, taxa de erros, p50/p95/p99, counter, gauge, histogram, health checks, cardinalidade, RED, USE e Golden Signals. Usar Prometheus, PromQL, Grafana e Loki nos exemplos de diagnóstico e dashboards.
- **Tracing distribuído.** Correlation ID, Trace ID, Span ID, propagação de contexto, W3C Trace Context, Baggage, HTTP e mensageria assíncrona. Mostrar correlação entre sinais e diagnóstico de gargalos com Tempo ou Jaeger.
- **OpenTelemetry.** API, SDK, Java Agent, instrumentação automática e manual de HTTP, bancos e mensageria, OTLP, Collector, receivers, processors, exporters, head sampling, tail sampling, custo e remoção de dados sensíveis. Micrometer e Spring Boot Actuator entram como exemplos no ecossistema Java.
- **SLO.** SLI, SLO, SLA, error budget e alertas por burn rate.

## Downloads para o LinkedIn

- Cada rota terá uma animação principal original e o botão **Baixar GIF** abaixo da figura. O download entrega um arquivo animado com o slug do tema, por exemplo `idempotency.gif`. Oferecer **Baixar MP4** para o upload como vídeo no LinkedIn. [Formatos de mídia aceitos pelo LinkedIn](https://www.linkedin.com/help/linkedin/answer/a564109)
- Renderizar os mesmos estados e textos da cena interativa em uma composição vertical 4:5. Abrir com o problema, manter rótulos legíveis no celular e terminar com o resultado e o nome do autor. O GIF terá um ciclo inicial de 6 a 12 segundos, resolução de referência de 720 × 900 e até 50 quadros como alvo de exportação. Otimizar a paleta e definir as pausas pelos tempos dos quadros.
- Gerar GIF e MP4 durante a produção da página, publicar os arquivos junto ao site e servir por links de download diretos. Para o MP4, usar H.264 e conferir as especificações de duração, resolução e taxa de quadros do LinkedIn na publicação. Manter textos e crédito afastados das bordas. [Requisitos de vídeo do LinkedIn](https://www.linkedin.com/help/linkedin/answer/a7494039)
- Na revisão de cada página, conferir o download em desktop e celular, abrir o GIF para verificar a animação completa e checar que a leitura funciona sem áudio. Incluir uma legenda textual com o resumo do fluxo junto à cena.
