from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    title: str
    detail: str
    states: tuple[str, str, str] = ("", "", "")
    edge: tuple[int, int] | None = None
    tone: str = "flow"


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
    actors: tuple[str, str, str]
    steps: tuple[Step, ...]


TOPICS = (
    Topic(
        "idempotency", "consistency", "Idempotência",
        "Uma segunda tentativa pode cobrar duas vezes?",
        "A API processa o pagamento, mas o cliente recebe um timeout. Repetir a operação com a mesma chave permite recuperar o resultado da primeira tentativa sem aplicar outra cobrança.",
        "Gere uma chave por intenção de pagamento e reutilize o valor nos retries. A API delimita o escopo da chave, verifica o payload e persiste o resultado associado. Para consumir eventos, um registro de mensagens processadas pode cumprir papel semelhante.",
        "Trate requisições concorrentes com a mesma chave, defina por quanto tempo o resultado será retido e coordene o registro da chave com o efeito da operação. Quando a cobrança acontece em um provedor externo, use a idempotência oferecida por ele e planeje a reconciliação.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/"),
        ("Cliente", "API", "Cobrança"),
        (
            Step("Primeira tentativa", "O cliente envia a solicitação de pagamento. Um dos fluxos inclui pag-7f3a."),
            Step("Cobrança registrada", "A cobrança #01 é registrada nos dois cenários."),
            Step("Resposta perdida", "A confirmação não chega ao cliente, que ainda não sabe se o pagamento passou."),
            Step("Retry", "O cliente envia o mesmo pagamento. No fluxo com chave, envia pag-7f3a novamente."),
            Step("Resultado", "Sem deduplicação surge a cobrança #02. Com a chave, a API recupera a cobrança #01."),
        ),
    ),
    Topic(
        "retry-backoff", "resilience", "Retry, timeout e backoff",
        "O que acontece quando todo mundo tenta de novo?",
        "Três clientes recebem uma falha transitória ao mesmo tempo. Veja como atrasos diferentes espalham os retries, dando à API espaço para se recuperar.",
        "Use timeout por tentativa, um prazo total e um limite de tentativas. Aumente o intervalo com backoff exponencial e sorteie um atraso com jitter. Defina uma camada responsável pelo retry para evitar multiplicação entre serviços.",
        "Só repita falhas elegíveis enquanto houver tempo no prazo total. Operações com efeitos colaterais precisam de idempotência ou de outro mecanismo que torne a repetição segura.",
        ("AWS Well-Architected", "https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html"),
        ("Clientes A/B/C", "Agenda de retry", "API"),
        (
            Step("Falha transitória", "Os três clientes recebem 503 no mesmo instante.", ("A, B, C", "Agendar retry", "503"), (2, 0), "warn"),
            Step("Retry sincronizado", "Sem jitter, todos voltam em 200 ms. A dependência recebe outra rajada.", ("A, B, C", "200 / 200 / 200 ms", "Rajada"), (1, 2), "warn"),
            Step("Intervalos diferentes", "Com jitter, as próximas tentativas ganham atrasos distintos.", ("A, B, C", "85 / 147 / 220 ms", "Recuperando"), (0, 1)),
            Step("Tráfego espaçado", "As tentativas chegam em momentos diferentes, dentro do prazo total.", ("A → B → C", "Prazo respeitado", "Sem rajada"), (1, 2), "success"),
        ),
    ),
    Topic(
        "circuit-breaker", "resilience", "Circuit Breaker",
        "Como conter a falha de uma dependência?",
        "Uma API de pagamentos começa a falhar. O circuito interrompe chamadas condenadas e autoriza um teste controlado quando há chance de recuperação.",
        "Em estado fechado, meça falhas e chamadas lentas numa janela. Ao cruzar o limite, abra o circuito e falhe rapidamente ou use fallback. Em meio aberto, deixe passar poucas chamadas de teste.",
        "O circuito protege capacidade e reduz espera em cascata. Ajuste janelas e limites por dependência, monitore aberturas e só escolha fallback quando a semântica do fluxo permitir.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker"),
        ("Cliente", "Circuito", "Dependência"),
        (
            Step("Fechado", "O circuito repassa chamadas e contabiliza falhas.", ("Chamada", "Fechado", "Recebe"), (1, 2)),
            Step("Aberto", "A taxa de falhas supera o limite. Novas chamadas são recusadas pelo circuito.", ("Falha rápida", "Aberto", "Em recuperação"), (1, 0), "warn"),
            Step("Meio aberto", "Após a espera, uma chamada de teste verifica se o serviço respondeu.", ("Aguarda", "Meio aberto", "Recebe teste"), (1, 2)),
            Step("Fechado novamente", "O teste passa e o tráfego normal volta a fluir.", ("Resposta", "Fechado", "Saudável"), (1, 2), "success"),
        ),
    ),
    Topic(
        "saga-pattern", "consistency", "Saga Pattern",
        "Quem libera o estoque quando o pagamento falha?",
        "Pedidos, estoque e pagamentos usam bancos próprios. Uma saga organiza as transações locais e executa ações compensatórias quando uma etapa posterior falha.",
        "Em orquestração, um coordenador guarda o estado e decide o próximo comando. Em coreografia, serviços reagem aos eventos uns dos outros. O fluxo ilustrado usa um orquestrador para recuperar a reserva.",
        "Compensações são operações de negócio que também podem falhar. Torne-as idempotentes, persista o progresso e trate estados intermediários. Uma compensação pode cancelar uma reserva sem apagar seu histórico.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga.html"),
        ("Pedidos", "Estoque", "Pagamentos"),
        (
            Step("Item reservado", "O orquestrador pede a reserva e o estoque confirma.", ("Pedido aberto", "1 reservado", "Aguardando"), (0, 1)),
            Step("Cobrança falha", "O provedor recusa o pagamento. A reserva já foi confirmada.", ("Falha recebida", "1 reservado", "Recusado"), (2, 0), "warn"),
            Step("Compensação", "O orquestrador envia o comando para liberar a unidade.", ("Libere a reserva", "Libera 1", "Recusado"), (0, 1)),
            Step("Pedido cancelado", "A unidade volta ao estoque e o pedido fica cancelado.", ("Cancelado", "1 disponível", "Sem cobrança"), (1, 0), "success"),
        ),
    ),
    Topic(
        "transactional-outbox", "consistency", "Transactional Outbox",
        "O pedido foi salvo. E se o envio falhar?",
        "O serviço precisa gravar um pedido e publicar um evento. A outbox permite recuperar a publicação mesmo quando o processo cai logo depois do commit.",
        "Na mesma transação do banco, grave a entidade e a linha de outbox. Use um publicador que leia a outbox por polling ou CDC e envie o evento para o broker.",
        "Se o publicador cair após enviar e antes de registrar o progresso, ele pode reenviar. Dê um identificador estável ao evento, prepare consumidores idempotentes e monitore atrasos de publicação.",
        ("AWS Cloud Design Patterns", "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html"),
        ("Pedidos", "Banco e outbox", "Broker"),
        (
            Step("Um único commit", "O banco grava o pedido e o evento pendente na mesma transação.", ("Pedido #42", "Pedido + evento", "Aguardando"), (0, 1)),
            Step("Processo cai", "A publicação ainda não aconteceu. A linha permanece no banco.", ("Indisponível", "Evento pendente", "Sem evento"), tone="warn"),
            Step("Publicador retoma", "O publicador lê a outbox e envia PedidoCriado.", ("Publicador ativo", "Evento recuperado", "PedidoCriado"), (1, 2)),
            Step("Entrega rastreável", "O broker confirma. Se houver reenvio, o ID do evento permanece igual.", ("Progresso salvo", "ID evt-42", "Evento aceito"), (2, 1), "success"),
        ),
    ),
    Topic(
        "distributed-tracing", "observability", "Tracing distribuído",
        "Em qual serviço a compra ficou lenta?",
        "A compra levou 1,4 segundo. O trace liga os spans de cada serviço à operação original e revela onde a maior parte do tempo foi gasta.",
        "Propague o contexto entre serviços, por exemplo com traceparent em HTTP. Use um Trace ID para correlacionar a operação e um Span ID para cada trecho. Em processamento assíncrono, modele a relação causal ao transportar o contexto ou usar links entre spans.",
        "Uma amostra diz o que aconteceu naquela operação. Para saber a frequência do problema, compare com métricas e verifique o efeito do sampling na cobertura.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/context-propagation/"),
        ("Gateway", "Pedidos", "Banco"),
        (
            Step("Uma operação", "O gateway inicia o trace da compra.", ("Trace t-42", "Aguardando", "Aguardando"), (0, 1)),
            Step("Contexto propagado", "Pedidos cria um span filho e marca o início da consulta.", ("Span gateway", "Span pedidos", "Consulta"), (1, 2)),
            Step("Span lento", "A consulta usa 1,2 s dos 1,4 s observados no gateway.", ("Total 1,4 s", "Aguarda banco", "1,2 s"), (2, 1), "warn"),
            Step("Ponto de investigação", "O trace aponta para a consulta. Os spans de ponta a ponta continuam correlacionados.", ("Trace t-42", "Chamada ligada", "Gargalo visível"), (1, 0), "success"),
        ),
    ),
    Topic(
        "transaction-isolation", "consistency", "Isolamento de transações",
        "Dois clientes reservam a última unidade.",
        "As duas transações leem estoque igual a um. Uma atualização condicional ajuda o banco a preservar a condição de que só existe uma unidade para vender.",
        "Faça a checagem e a escrita numa única operação, como UPDATE com estoque > 0, e verifique quantas linhas ela afetou. Para invariantes que atravessam várias linhas, avalie locks, serialização e constraints.",
        "Os níveis de isolamento e suas anomalias dependem do banco. Transações serializáveis podem abortar e exigir retry. Locks pessimistas reduzem concorrência e podem introduzir espera ou deadlock.",
        ("PostgreSQL", "https://www.postgresql.org/docs/current/transaction-iso.html"),
        ("Transação A", "Estoque", "Transação B"),
        (
            Step("Leitura concorrente", "As duas transações observam a última unidade disponível.", ("Lê 1", "1 unidade", "Lê 1"), (1, 2)),
            Step("Primeira atualização", "A confirma o decremento condicionado à existência de estoque.", ("Reserva", "1 → 0", "Aguarda"), (0, 1)),
            Step("Condição reavaliada", "A atualização de B encontra estoque zero e afeta zero linhas.", ("Confirmada", "0 unidades", "0 linhas"), (2, 1), "warn"),
            Step("Sem venda duplicada", "B recebe indisponibilidade. Só uma reserva foi criada.", ("Reserva aceita", "0 unidades", "Sem estoque"), (1, 2), "success"),
        ),
    ),
    Topic(
        "rate-limiting", "resilience", "Rate Limiting",
        "O que acontece quando os tokens acabam?",
        "Um cliente envia uma rajada para uma API. No token bucket, cada pedido consome um token e o balde é reabastecido com o passar do tempo.",
        "Escolha o escopo da cota, como consumidor ou tenant. Defina a taxa de reposição e a capacidade do balde para permitir rajadas curtas. Responda com 429 quando a cota for excedida e comunique a espera quando possível.",
        "O limite de entrada ajuda a dividir a capacidade. Em sistemas replicados, decida como coordenar a cota entre instâncias e o que acontece se o armazenamento dessa cota falhar.",
        ("Azure Well-Architected", "https://learn.microsoft.com/en-us/azure/well-architected/design-guides/throttling"),
        ("Cliente", "Token bucket", "API"),
        (
            Step("Balde cheio", "A política começa com capacidade para três chamadas.", ("Rajada", "3 tokens", "Pronta"), (0, 1)),
            Step("Rajada admitida", "As três primeiras solicitações passam e esgotam o balde.", ("3 chamadas", "0 tokens", "3 aceitas"), (1, 2)),
            Step("Cota excedida", "A próxima tentativa recebe HTTP 429.", ("Recebe 429", "0 tokens", "Protegida"), (1, 0), "warn"),
            Step("Reposição", "Depois que um token é reposto, uma nova chamada pode passar.", ("Nova chamada", "1 → 0 token", "Aceita"), (1, 2), "success"),
        ),
    ),
    Topic(
        "backpressure", "resilience", "Backpressure e sobrecarga",
        "A fila encheu. Quem precisa desacelerar?",
        "O produtor envia mais trabalho do que os workers conseguem consumir. Uma fila limitada torna a saturação visível e permite sinalizar para o produtor reduzir o ritmo.",
        "Limite o trabalho pendente e propague o sinal de saturação a montante. Defina se o produtor deve aguardar, reduzir a taxa ou rejeitar trabalho conforme sua prioridade e prazo.",
        "Uma fila maior absorve picos curtos, mas também aumenta a espera. Meça a idade do item mais antigo e isole recursos de fluxos críticos para evitar que um backlog derrube o restante.",
        ("Amazon Builders’ Library", "https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/"),
        ("Produtor", "Fila", "Workers"),
        (
            Step("Produção acelerada", "Chegam 100 trabalhos por segundo. Os workers concluem 60 por segundo.", ("100/s", "Crescendo", "60/s"), (0, 1)),
            Step("Fila saturada", "A fila atinge o limite definido para trabalho pendente.", ("100/s", "Cheia", "60/s"), (0, 1), "warn"),
            Step("Sinal de pressão", "A fila pede ao produtor para desacelerar. Os workers continuam drenando.", ("Reduz envio", "Limite atingido", "60/s"), (1, 0)),
            Step("Recuperação", "Com a entrada abaixo da saída, o backlog diminui.", ("40/s", "Diminuindo", "60/s"), (1, 2), "success"),
        ),
    ),
    Topic(
        "observability", "observability", "Observabilidade",
        "O que a média de latência esconde?",
        "A média parece aceitável, mas parte dos clientes espera vários segundos. Combine métricas, traces e logs para investigar quem foi afetado e por quê.",
        "Comece pelas métricas de taxa, erros e duração. Use histogramas para observar percentis. Consulte traces do recorte afetado e alinhe os logs estruturados com identificadores do trace.",
        "Percentis resumem uma população dentro de uma janela. Evite tirar a média de percentis de instâncias diferentes e reserve rótulos de métricas para dimensões de cardinalidade controlada.",
        ("OpenTelemetry", "https://opentelemetry.io/docs/concepts/observability-primer/"),
        ("Métricas", "Traces", "Logs"),
        (
            Step("Média discreta", "A média está em 240 ms e oculta o grupo mais lento.", ("Média 240 ms", "Amostras", "Amostras")),
            Step("Cauda visível", "O p99 sobe para 3 s. Há requisições esperando muito mais que a média.", ("p99 de 3 s", "Filtrar lentos", "Recorte aberto"), (0, 1), "warn"),
            Step("Dependência lenta", "Os traces lentos têm spans demorados na API externa.", ("Mesmo recorte", "API externa", "Buscar Trace ID"), (1, 2)),
            Step("Evidências reunidas", "Logs correlacionados apontam timeout nessa dependência.", ("Impacto medido", "Span ligado", "Timeout"), (2, 1), "success"),
        ),
    ),
    Topic(
        "opentelemetry", "observability", "OpenTelemetry",
        "Como a telemetria chega ao destino?",
        "Um serviço gera sinais com OpenTelemetry. O Collector recebe a telemetria, aplica processamento e exporta cada sinal para o destino escolhido.",
        "Instrumente a aplicação manualmente ou por agente. Use OTLP para enviar sinais a um Collector e defina pipelines com receivers, processors e exporters. Propague o contexto para ligar operações entre serviços.",
        "O Collector também tem limites de memória e de fila. Meça perdas e atrasos na própria telemetria. Controle atributos sensíveis e use sampling conforme as perguntas que precisa responder.",
        ("OpenTelemetry Collector", "https://opentelemetry.io/docs/collector/"),
        ("Aplicação", "Collector", "Destinos"),
        (
            Step("Instrumentação", "A aplicação emite spans, métricas e logs.", ("SDK ou agente", "Receivers", "Aguardando")),
            Step("Transporte OTLP", "O Collector recebe os sinais enviados pelo serviço.", ("Envia OTLP", "Recebe OTLP", "Aguardando"), (0, 1)),
            Step("Processamento", "Processors agrupam sinais e podem remover atributos sensíveis.", ("Produz dados", "Filtra e agrupa", "Aguardando")),
            Step("Exportação", "Exporters entregam cada sinal ao destino configurado.", ("Serviço ativo", "Exporta", "Traces / métricas"), (1, 2), "success"),
        ),
    ),
    Topic(
        "consistency-models", "consistency", "Modelos de consistência",
        "Por que outra réplica ainda mostra o valor antigo?",
        "Uma gravação chega ao líder e é replicada depois. Uma leitura feita cedo demais numa réplica pode ver o valor anterior.",
        "Escolha a garantia oferecida ao cliente. Para leitura após escrita, por exemplo, direcione a leitura ao nó que confirmou a escrita ou espere a réplica atingir a versão registrada, de acordo com o sistema.",
        "Replicação, particionamento e falhas de rede influenciam a latência e a disponibilidade. Especifique quais leituras podem ficar defasadas e quais decisões precisam de uma garantia mais forte.",
        ("Azure Cosmos DB", "https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels"),
        ("Cliente", "Líder", "Réplica"),
        (
            Step("Antes da atualização", "Os dois nós apresentam a versão 1.", ("Lê v1", "Versão 1", "Versão 1"), (2, 0)),
            Step("Escrita confirmada", "O líder grava a versão 2. A replicação ainda está em andamento.", ("Escreve v2", "Versão 2", "Versão 1"), (0, 1)),
            Step("Leitura defasada", "A leitura é atendida pela réplica antes da nova versão chegar.", ("Recebe v1", "Versão 2", "Versão 1"), (2, 0), "warn"),
            Step("Convergência", "A réplica aplica a mudança e passa a expor a versão 2.", ("Pode ler v2", "Versão 2", "Versão 2"), (1, 2), "success"),
        ),
    ),
    Topic(
        "slo-error-budget", "observability", "SLO e Error Budget",
        "A falha está consumindo o orçamento rápido demais?",
        "Uma API tem meta de 99,9% de requisições bem-sucedidas. O orçamento de erro é a fração de 0,1% que pode falhar dentro da janela acordada.",
        "Defina um indicador medido na perspectiva do usuário e uma janela. Com erro observado de 1% para orçamento de 0,1%, o burn rate é de 10× enquanto a taxa se mantiver.",
        "O ritmo de consumo complementa o orçamento restante. Combine janelas curtas e longas para pager e acompanhamento, e cuide dos serviços com pouco volume, nos quais poucos eventos mudam bastante a taxa.",
        ("Google SRE Workbook", "https://sre.google/workbook/alerting-on-slos/"),
        ("Indicador", "Orçamento", "Alerta"),
        (
            Step("Meta definida", "SLO de 99,9% de sucesso permite 0,1% de falhas na janela.", ("SLO 99,9%", "0,1% falhas", "Em espera"), (0, 1)),
            Step("Incidente", "A taxa observada sobe para 1% de falhas.", ("1% de falhas", "Consumo acelera", "Mede janelas"), (0, 1), "warn"),
            Step("Burn rate de 10×", "A razão entre 1% e 0,1% revela o ritmo de consumo.", ("1% observado", "10× o permitido", "Avalia impacto"), (1, 2), "warn"),
            Step("Resposta", "O alerta considera o tempo de persistência e aciona a política de resposta.", ("Taxa medida", "Orçamento visível", "Aciona equipe"), (1, 2), "success"),
        ),
    ),
    Topic(
        "cqrs-event-sourcing", "consistency", "CQRS e Event Sourcing",
        "Como reconstruir a leitura a partir do histórico?",
        "No exemplo, os eventos formam a fonte de verdade. Uma projeção mantém um modelo simples para leitura e pode ser reconstruída repetindo o histórico.",
        "CQRS separa os modelos de escrita e leitura. Event Sourcing guarda mudanças como eventos. A animação combina ambos ao reprojetar um pedido depois que o índice de leitura é perdido.",
        "A projeção pode ficar atrasada. Versione eventos e trate consumidores idempotentes. Avalie se a separação e a possibilidade de reconstrução justificam a operação de mais componentes.",
        ("Azure Architecture Center", "https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing"),
        ("Comandos", "Histórico", "Projeção"),
        (
            Step("Pedido criado", "A escrita acrescenta PedidoCriado ao histórico.", ("Criar pedido", "PedidoCriado", "Novo pedido"), (0, 1)),
            Step("Pagamento registrado", "PagamentoAprovado é anexado e a visão reflete a mudança.", ("Confirmar", "2 eventos", "Pago"), (1, 2)),
            Step("Projeção perdida", "O índice de leitura some. Os eventos continuam disponíveis.", ("Escrita ativa", "2 preservados", "Vazia"), tone="warn"),
            Step("Reprocessamento", "O consumidor reaplica os eventos e reconstrói o estado Pago.", ("Escrita ativa", "Reenvia 2", "Pago novamente"), (1, 2), "success"),
        ),
    ),
    Topic(
        "distributed-locks", "consistency", "Locks distribuídos",
        "E se o worker voltar depois de perder o lock?",
        "Um worker pausa e seu lease expira. Outro worker assume. O recurso rejeita a escrita do primeiro quando ela chega com um fencing token antigo.",
        "Associe um token crescente a cada aquisição. O recurso de destino guarda a maior versão observada e rejeita escritas com valores anteriores.",
        "O lease sozinho tem janelas em que um processo atrasado ainda pode agir. O fencing só funciona se o destino realmente validar os tokens e se a origem garantir a sequência crescente.",
        ("Martin Kleppmann", "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html"),
        ("Worker A", "Recurso", "Worker B"),
        (
            Step("A adquire o lease", "O primeiro worker pode escrever com o token 41.", ("Token 41", "Aceita 41", "Aguarda"), (0, 1)),
            Step("Lease expira", "A fica pausado. B adquire o próximo token, 42.", ("Pausado", "Último 41", "Token 42"), tone="warn"),
            Step("B escreve", "O recurso aceita a escrita de B e registra o token 42.", ("Pausado", "Aceita 42", "Escreve 42"), (2, 1)),
            Step("Escrita antiga rejeitada", "A retoma e tenta usar 41. O recurso já viu 42 e recusa.", ("Escreve 41", "Rejeita 41", "42 válido"), (1, 0), "success"),
        ),
    ),
    Topic(
        "resilience-testing", "resilience", "Testes de resiliência",
        "O serviço se recupera depois de uma falha?",
        "Um teste controlado coloca latência extra na dependência. O objetivo é medir se a aplicação contém o impacto e volta ao estado normal depois.",
        "Meça uma linha de base, declare a hipótese e use falhas com escopo delimitado. Observe latência, erros e ocupação dos workers antes, durante e depois da intervenção.",
        "Um teste de carga ou de indisponibilidade demonstra o comportamento observado nas condições do experimento. Registre a carga, a falha aplicada, as verificações e os critérios de interrupção para repetir o teste.",
        ("Principles of Chaos Engineering", "https://principlesofchaos.org/"),
        ("Carga de teste", "Aplicação", "Dependência"),
        (
            Step("Linha de base", "A equipe mede comportamento saudável sob carga conhecida.", ("100 req/s", "p95 170 ms", "Normal"), (0, 1)),
            Step("Latência injetada", "A dependência passa a adicionar dois segundos de espera.", ("Carga fixa", "Timeout ativo", "+2 s"), (1, 2), "warn"),
            Step("Contenção", "Time-outs liberam workers. A equipe mede o impacto no SLO.", ("Erros medidos", "Workers livres", "Ainda lenta"), (1, 0)),
            Step("Recuperação medida", "A injeção é removida e o p95 volta perto da linha de base.", ("100 req/s", "p95 180 ms", "Normal"), (2, 1), "success"),
        ),
    ),
    Topic(
        "double-entry-ledger", "consistency", "Ledger de partidas dobradas",
        "Como estornar um pagamento sem apagar o histórico?",
        "Uma plataforma mantém saldos de clientes e lojistas. Ao transferir R$ 100 entre essas duas contas de passivo, registra um débito e um crédito de mesmo valor.",
        "Grave os dois lados na mesma transação. Para estornar, grave a partida inversa e referencie a operação original. O saldo pode ser reconstituído pela sequência de lançamentos.",
        "O equilíbrio entre débitos e créditos detecta lançamentos incompletos. Outras regras, como conciliação externa, validação de moedas e garantias contra duplicidade, também são necessárias.",
        ("TigerBeetle", "https://docs.tigerbeetle.com/coding/financial-accounting/"),
        ("Saldo cliente", "Ledger", "Saldo lojista"),
        (
            Step("Antes da compra", "A plataforma tem R$ 100 de obrigação com o cliente e R$ 0 com o lojista.", ("R$ 100", "Estado inicial", "R$ 0")),
            Step("Partida do pagamento", "Débito de R$ 100 no passivo do cliente e crédito de R$ 100 no do lojista.", ("Débito R$ 100", "Partida #01", "Crédito R$ 100"), (0, 2)),
            Step("Estorno", "A plataforma registra os lançamentos inversos e referencia a partida original.", ("Crédito R$ 100", "Partida #02", "Débito R$ 100"), (2, 0)),
            Step("Histórico preservado", "Os saldos voltam ao ponto inicial, com as duas partidas no ledger.", ("R$ 100", "2 partidas", "R$ 0"), (1, 0), "success"),
        ),
    ),
)
