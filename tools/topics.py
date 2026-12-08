from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    slug: str
    group: str
    title: str
    question: str
    intro: str
    use: str
    tradeoff: str
    source: tuple[str, str]


TOPICS = (
    Topic(
        "idempotency", "consistency", "Idempotência",
        "Uma segunda tentativa pode cobrar duas vezes?",
        "A API processa o pagamento, mas o cliente recebe um timeout. Repetir a operação com a mesma chave permite recuperar o resultado da primeira tentativa sem aplicar outra cobrança.",
        "Gere uma chave por intenção de pagamento e reutilize o valor nos retries. A API delimita o escopo da chave, verifica o payload e persiste o resultado associado. Para consumir eventos, um registro de mensagens processadas pode cumprir papel semelhante.",
        "Trate requisições concorrentes com a mesma chave, defina por quanto tempo o resultado será retido e coordene o registro da chave com o efeito da operação. Quando a cobrança acontece em um provedor externo, use a idempotência oferecida por ele e planeje a reconciliação.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/"),
    ),
    Topic(
        "retry-backoff", "resilience", "Retry, timeout e backoff",
        "O que acontece quando todo mundo tenta de novo?",
        "Três clientes recebem uma falha transitória ao mesmo tempo. Veja como atrasos diferentes espalham os retries, dando à API espaço para se recuperar.",
        "Use timeout por tentativa, um prazo total e um limite de tentativas. Aumente o intervalo com backoff exponencial e sorteie um atraso com jitter. Defina uma camada responsável pelo retry para evitar multiplicação entre serviços.",
        "Só repita falhas elegíveis enquanto houver tempo no prazo total. Operações com efeitos colaterais precisam de idempotência ou de outro mecanismo que torne a repetição segura.",
        ("AWS Well-Architected", "https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html"),
    ),
    Topic(
        "circuit-breaker", "resilience", "Circuit Breaker",
        "Como conter a falha de uma dependência?",
        "Uma API de pagamentos começa a falhar. O circuito interrompe chamadas condenadas e autoriza um teste controlado quando há chance de recuperação.",
        "Em estado fechado, meça falhas e chamadas lentas numa janela. Ao cruzar o limite, abra o circuito e falhe rapidamente ou use fallback. Em meio aberto, deixe passar poucas chamadas de teste.",
        "O circuito protege capacidade e reduz espera em cascata. Ajuste janelas e limites por dependência, monitore aberturas e só escolha fallback quando a semântica do fluxo permitir.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker"),
    ),
    Topic(
        "saga-pattern", "consistency", "Saga Pattern",
        "Quem libera o estoque quando o pagamento falha?",
        "Pedidos, estoque e pagamentos usam bancos próprios. Uma saga organiza as transações locais e executa ações compensatórias quando uma etapa posterior falha.",
        "Em orquestração, um coordenador guarda o estado e decide o próximo comando. Em coreografia, serviços reagem aos eventos uns dos outros. O fluxo ilustrado usa um orquestrador para recuperar a reserva.",
        "Compensações são operações de negócio que também podem falhar. Torne-as idempotentes, persista o progresso e trate estados intermediários. Uma compensação pode cancelar uma reserva sem apagar seu histórico.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga.html"),
    ),
    Topic(
        "transactional-outbox", "consistency", "Transactional Outbox",
        "O pedido foi salvo. E se o envio falhar?",
        "O serviço precisa gravar um pedido e publicar um evento. A outbox permite recuperar a publicação mesmo quando o processo cai logo depois do commit.",
        "Na mesma transação do banco, grave a entidade e a linha de outbox. Use um publicador que leia a outbox por polling ou CDC e envie o evento para o broker.",
        "Se o publicador cair após enviar e antes de registrar o progresso, ele pode reenviar. Dê um identificador estável ao evento, prepare consumidores idempotentes e monitore atrasos de publicação.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html"),
    ),
    Topic(
        "distributed-tracing", "observability", "Tracing distribuído",
        "Em qual serviço a compra ficou lenta?",
        "A compra levou 1,4 segundo. O trace liga os spans de cada serviço à operação original e revela onde a maior parte do tempo foi gasta.",
        "Propague o contexto entre serviços, por exemplo com traceparent em HTTP. Use um Trace ID para correlacionar a operação e um Span ID para cada trecho. Em processamento assíncrono, modele a relação causal ao transportar o contexto ou usar links entre spans.",
        "Uma amostra diz o que aconteceu naquela operação. Para saber a frequência do problema, compare com métricas e verifique o efeito do sampling na cobertura.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/context-propagation/"),
    ),
    Topic(
        "transaction-isolation", "consistency", "Isolamento de transações",
        "Dois clientes reservam a última unidade.",
        "As duas transações leem estoque igual a um. Uma atualização condicional ajuda o banco a preservar a condição de que só existe uma unidade para vender.",
        "Faça a checagem e a escrita numa única operação, como UPDATE com estoque > 0, e verifique quantas linhas ela afetou. Para invariantes que atravessam várias linhas, avalie locks, serialização e constraints.",
        "Os níveis de isolamento e suas anomalias dependem do banco. Transações serializáveis podem abortar e exigir retry. Locks pessimistas reduzem concorrência e podem introduzir espera ou deadlock.",
        ("PostgreSQL", "https://www.postgresql.org/docs/current/transaction-iso.html"),
    ),
    Topic(
        "rate-limiting", "resilience", "Rate Limiting",
        "O que acontece quando os tokens acabam?",
        "Um cliente envia uma rajada para uma API. No token bucket, cada pedido consome um token e o balde é reabastecido com o passar do tempo.",
        "Escolha o escopo da cota, como consumidor ou tenant. Defina a taxa de reposição e a capacidade do balde para permitir rajadas curtas. Responda com 429 quando a cota for excedida e comunique a espera quando possível.",
        "O limite de entrada ajuda a dividir a capacidade. Em sistemas replicados, decida como coordenar a cota entre instâncias e o que acontece se o armazenamento dessa cota falhar.",
        ("Azure Well-Architected", "https://learn.microsoft.com/en-us/azure/well-architected/design-guides/throttling"),
    ),
    Topic(
        "backpressure", "resilience", "Backpressure e sobrecarga",
        "A fila encheu. Quem precisa desacelerar?",
        "O produtor envia mais trabalho do que os workers conseguem consumir. Uma fila limitada torna a saturação visível e permite sinalizar para o produtor reduzir o ritmo.",
        "Limite o trabalho pendente e propague o sinal de saturação a montante. Defina se o produtor deve aguardar, reduzir a taxa ou rejeitar trabalho conforme sua prioridade e prazo.",
        "Uma fila maior absorve picos curtos, mas também aumenta a espera. Meça a idade do item mais antigo e isole recursos de fluxos críticos para evitar que um backlog derrube o restante.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/"),
    ),
    Topic(
        "observability", "observability", "Observabilidade",
        "O que a média de latência esconde?",
        "A média parece aceitável, mas parte dos clientes espera vários segundos. Combine métricas, traces e logs para investigar quem foi afetado e por quê.",
        "Comece pelas métricas de taxa, erros e duração. Use histogramas para observar percentis. Consulte traces do recorte afetado e alinhe os logs estruturados com identificadores do trace.",
        "Percentis resumem uma população dentro de uma janela. Evite tirar a média de percentis de instâncias diferentes e reserve rótulos de métricas para dimensões de cardinalidade controlada.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/observability-primer/"),
    ),
    Topic(
        "opentelemetry", "observability", "OpenTelemetry",
        "Como a telemetria chega ao destino?",
        "Um serviço gera sinais com OpenTelemetry. O Collector recebe a telemetria, aplica processamento e exporta cada sinal para o destino escolhido.",
        "Instrumente a aplicação manualmente ou por agente. Use OTLP para enviar sinais a um Collector e defina pipelines com receivers, processors e exporters. Propague o contexto para ligar operações entre serviços.",
        "O Collector também tem limites de memória e de fila. Meça perdas e atrasos na própria telemetria. Controle atributos sensíveis e use sampling conforme as perguntas que precisa responder.",
        ("OpenTelemetry Collector", "https://opentelemetry.io/docs/collector/"),
    ),
    Topic(
        "consistency-models", "consistency", "Modelos de consistência",
        "Por que outra réplica ainda mostra o valor antigo?",
        "Uma gravação chega ao líder e é replicada depois. Uma leitura feita cedo demais numa réplica pode ver o valor anterior.",
        "Escolha a garantia oferecida ao cliente. Para leitura após escrita, por exemplo, direcione a leitura ao nó que confirmou a escrita ou espere a réplica atingir a versão registrada, de acordo com o sistema.",
        "Replicação, particionamento e falhas de rede influenciam a latência e a disponibilidade. Especifique quais leituras podem ficar defasadas e quais decisões precisam de uma garantia mais forte.",
        ("Azure Cosmos DB", "https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels"),
    ),
    Topic(
        "slo-error-budget", "observability", "SLO e Error Budget",
        "A falha está consumindo o orçamento rápido demais?",
        "Uma API tem meta de 99,9% de requisições bem-sucedidas. O orçamento de erro é a fração de 0,1% que pode falhar dentro da janela acordada.",
        "Defina um indicador medido na perspectiva do usuário e uma janela. Com erro observado de 1% para orçamento de 0,1%, o burn rate é de 10× enquanto a taxa se mantiver.",
        "O ritmo de consumo complementa o orçamento restante. Combine janelas curtas e longas para pager e acompanhamento, e cuide dos serviços com pouco volume, nos quais poucos eventos mudam bastante a taxa.",
        ("Google SRE Workbook", "https://sre.google/workbook/alerting-on-slos/"),
    ),
    Topic(
        "cqrs-event-sourcing", "consistency", "CQRS e Event Sourcing",
        "Como reconstruir a leitura a partir do histórico?",
        "No exemplo, os eventos formam a fonte de verdade. Uma projeção mantém um modelo simples para leitura e pode ser reconstruída repetindo o histórico.",
        "CQRS separa os modelos de escrita e leitura. Event Sourcing guarda mudanças como eventos. A animação combina ambos ao reprojetar um pedido depois que o índice de leitura é perdido.",
        "A projeção pode ficar atrasada. Versione eventos e trate consumidores idempotentes. Avalie se a separação e a possibilidade de reconstrução justificam a operação de mais componentes.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing"),
    ),
    Topic(
        "distributed-locks", "consistency", "Locks distribuídos",
        "E se o worker voltar depois de perder o lock?",
        "Um worker pausa e seu lease expira. Outro worker assume. O recurso rejeita a escrita do primeiro quando ela chega com um fencing token antigo.",
        "Associe um token crescente a cada aquisição. O recurso de destino guarda a maior versão observada e rejeita escritas com valores anteriores.",
        "O lease sozinho tem janelas em que um processo atrasado ainda pode agir. O fencing só funciona se o destino realmente validar os tokens e se a origem garantir a sequência crescente.",
        ("Martin Kleppmann", "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html"),
    ),
    Topic(
        "resilience-testing", "resilience", "Testes de resiliência",
        "O serviço se recupera depois de uma falha?",
        "Um teste controlado coloca latência extra na dependência. O objetivo é medir se a aplicação contém o impacto e volta ao estado normal depois.",
        "Meça uma linha de base, declare a hipótese e use falhas com escopo delimitado. Observe latência, erros e ocupação dos workers antes, durante e depois da intervenção.",
        "Um teste de carga ou de indisponibilidade demonstra o comportamento observado nas condições do experimento. Registre a carga, a falha aplicada, as verificações e os critérios de interrupção para repetir o teste.",
        ("Principles of Chaos Engineering", "https://principlesofchaos.org/"),
    ),
    Topic(
        "double-entry-ledger", "consistency", "Ledger de partidas dobradas",
        "Como estornar um pagamento sem apagar o histórico?",
        "Uma plataforma mantém saldos de clientes e lojistas. Ao transferir R$ 100 entre essas duas contas de passivo, registra um débito e um crédito de mesmo valor.",
        "Grave os dois lados na mesma transação. Para estornar, grave a partida inversa e referencie a operação original. O saldo pode ser reconstituído pela sequência de lançamentos.",
        "O equilíbrio entre débitos e créditos detecta lançamentos incompletos. Outras regras, como conciliação externa, validação de moedas e garantias contra duplicidade, também são necessárias.",
        ("TigerBeetle", "https://docs.tigerbeetle.com/coding/financial-accounting/"),
    ),
)
