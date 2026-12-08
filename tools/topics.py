from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    slug: str
    group: str
    title: str
    question: str
    intro: str
    source: tuple[str, str]


TOPICS = (
    Topic(
        "idempotency", "consistency", "Idempotência",
        "Uma segunda tentativa pode cobrar duas vezes?",
        "A API processa o pagamento, mas o cliente recebe um timeout. Repetir a operação com a mesma chave permite recuperar o resultado da primeira tentativa sem aplicar outra cobrança.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/"),
    ),
    Topic(
        "retry-backoff", "resilience", "Retry, timeout e backoff",
        "O que acontece quando todo mundo tenta de novo?",
        "Três clientes recebem uma falha transitória ao mesmo tempo. Veja como atrasos diferentes espalham os retries, dando à API espaço para se recuperar.",
        ("AWS Well-Architected", "https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html"),
    ),
    Topic(
        "circuit-breaker", "resilience", "Circuit Breaker",
        "Como conter a falha de uma dependência?",
        "Uma API de pagamentos começa a falhar. O circuito interrompe chamadas condenadas e autoriza um teste controlado quando há chance de recuperação.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker"),
    ),
    Topic(
        "saga-pattern", "consistency", "Saga Pattern",
        "Quem libera o estoque quando o pagamento falha?",
        "Pedidos, estoque e pagamentos usam bancos próprios. Uma saga organiza as transações locais e executa ações compensatórias quando uma etapa posterior falha.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga.html"),
    ),
    Topic(
        "transactional-outbox", "consistency", "Transactional Outbox",
        "O pedido foi salvo. E se o envio falhar?",
        "O serviço precisa gravar um pedido e publicar um evento. A outbox permite recuperar a publicação mesmo quando o processo cai logo depois do commit.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html"),
    ),
    Topic(
        "distributed-tracing", "observability", "Tracing distribuído",
        "Em qual serviço a compra ficou lenta?",
        "A compra levou 1,4 segundo. O trace liga os spans de cada serviço à operação original e revela onde a maior parte do tempo foi gasta.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/context-propagation/"),
    ),
    Topic(
        "transaction-isolation", "consistency", "Isolamento de transações",
        "Dois clientes reservam a última unidade.",
        "As duas transações leem estoque igual a um. Uma atualização condicional ajuda o banco a preservar a condição de que só existe uma unidade para vender.",
        ("PostgreSQL", "https://www.postgresql.org/docs/current/transaction-iso.html"),
    ),
    Topic(
        "rate-limiting", "resilience", "Rate Limiting",
        "O que acontece quando os tokens acabam?",
        "Um cliente envia uma rajada para uma API. No token bucket, cada pedido consome um token e o balde é reabastecido com o passar do tempo.",
        ("Azure Well-Architected", "https://learn.microsoft.com/en-us/azure/well-architected/design-guides/throttling"),
    ),
    Topic(
        "backpressure", "resilience", "Backpressure e sobrecarga",
        "A fila encheu. Quem precisa desacelerar?",
        "O produtor envia mais trabalho do que os workers conseguem consumir. Uma fila limitada torna a saturação visível e permite sinalizar para o produtor reduzir o ritmo.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/"),
    ),
    Topic(
        "observability", "observability", "Observabilidade",
        "O que a média de latência esconde?",
        "A média parece aceitável, mas parte dos clientes espera vários segundos. Combine métricas, traces e logs para investigar quem foi afetado e por quê.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/observability-primer/"),
    ),
    Topic(
        "opentelemetry", "observability", "OpenTelemetry",
        "Como a telemetria chega ao destino?",
        "Um serviço gera sinais com OpenTelemetry. O Collector recebe a telemetria, aplica processamento e exporta cada sinal para o destino escolhido.",
        ("OpenTelemetry Collector", "https://opentelemetry.io/docs/collector/"),
    ),
    Topic(
        "consistency-models", "consistency", "Modelos de consistência",
        "Por que outra réplica ainda mostra o valor antigo?",
        "Uma gravação chega ao líder e é replicada depois. Uma leitura feita cedo demais numa réplica pode ver o valor anterior.",
        ("Azure Cosmos DB", "https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels"),
    ),
    Topic(
        "slo-error-budget", "observability", "SLO e Error Budget",
        "A falha está consumindo o orçamento rápido demais?",
        "Uma API tem meta de 99,9% de requisições bem-sucedidas. O orçamento de erro é a fração de 0,1% que pode falhar dentro da janela acordada.",
        ("Google SRE Workbook", "https://sre.google/workbook/alerting-on-slos/"),
    ),
    Topic(
        "cqrs-event-sourcing", "consistency", "CQRS e Event Sourcing",
        "Como reconstruir a leitura a partir do histórico?",
        "No exemplo, os eventos formam a fonte de verdade. Uma projeção mantém um modelo simples para leitura e pode ser reconstruída repetindo o histórico.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing"),
    ),
    Topic(
        "distributed-locks", "consistency", "Locks distribuídos",
        "E se o worker voltar depois de perder o lock?",
        "Um worker pausa e seu lease expira. Outro worker assume. O recurso rejeita a escrita do primeiro quando ela chega com um fencing token antigo.",
        ("Martin Kleppmann", "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html"),
    ),
    Topic(
        "resilience-testing", "resilience", "Testes de resiliência",
        "O serviço se recupera depois de uma falha?",
        "Um teste controlado coloca latência extra na dependência. O objetivo é medir se a aplicação contém o impacto e volta ao estado normal depois.",
        ("Principles of Chaos Engineering", "https://principlesofchaos.org/"),
    ),
    Topic(
        "double-entry-ledger", "consistency", "Ledger de partidas dobradas",
        "Como estornar um pagamento sem apagar o histórico?",
        "Uma plataforma mantém saldos de clientes e lojistas. Ao transferir R$ 100 entre essas duas contas de passivo, registra um débito e um crédito de mesmo valor.",
        ("TigerBeetle", "https://docs.tigerbeetle.com/coding/financial-accounting/"),
    ),
)
