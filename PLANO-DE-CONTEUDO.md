# Plano de aprofundamento dos 17 temas

O [catálogo](CATALOGO.md) define os assuntos e as rotas do portfólio. Este plano define o que aprofundar em cada página, quais cenas aproveitar e onde produzir mais vídeos. A revisão começa por Saga e Retry. Cada tema continua tendo sua própria rota, com os vídeos reunidos no artigo.

## Como organizar os artigos e vídeos

- Abrir com um caso concreto e uma pergunta que a pessoa consiga responder depois de ver a cena. Quando houver vários vídeos, apresentar um índice com links para as seções da página.
- Dar a cada vídeo uma pergunta e um resultado verificável. Fixar atores, rótulos e caminhos e usar o movimento para mostrar a mudança. Escolher painéis empilhados ou em colunas pelo espaço que o diagrama pede. Em comparações, manter os mesmos dados, atores e relógio quando isso permitir isolar a diferença.
- Usar o texto para explicar a regra, a garantia oferecida, o que acontece em caso de falha e o custo operacional. Nos assuntos mais densos, incluir tabelas de decisão, linhas do tempo com números e pseudocódigo quando ajudarem a aplicar o conceito.
- Em páginas com vários vídeos, mostrar o vídeo de entrada no card do catálogo. Sob cada vídeo, incluir a descrição da cena e os downloads em GIF e MP4 com nomes próprios, como **saga-orquestracao.gif**. Manter reprodução e pausa simples e respeitar a preferência de movimento reduzido.
- Quando o resultado depender de uma hipótese, colocá-la junto ao exemplo. Casos comuns incluem janela de deduplicação, tráfego constante para calcular consumo de orçamento e capacidade de processamento ao comparar rajadas. Identificar as referências externas pelo rótulo **Artigo:**.

## Ordem de revisão

| Leva | Temas | Foco |
| --- | --- | --- |
| 1 | Saga Pattern e Retry, timeout e backoff | Desenvolver séries com perguntas independentes e um cenário comum de checkout. |
| 2 | Idempotência, Transactional Outbox, Circuit Breaker, Isolamento de transações, Rate Limiting e Backpressure | Consolidar as garantias usadas nas primeiras séries e tratar falhas parciais, concorrência e sobrecarga. |
| 3 | Tracing distribuído, Observabilidade, OpenTelemetry, SLO e Error Budget e Testes de resiliência | Acompanhar o checkout da investigação ao teste de recuperação. |
| 4 | Modelos de consistência, CQRS e Event Sourcing, Locks distribuídos e Ledger de partidas dobradas | Aprofundar decisões de armazenamento, coordenação e histórico. |

## Saga Pattern

**Quatro vídeos** em */saga-pattern/*.

O checkout usa Pedidos, Estoque e Pagamentos, cada um com seu próprio banco. O pedido 42 consome uma unidade. O estoque confirma a reserva, o pagamento recebe uma recusa definitiva e o pedido só termina cancelado depois da confirmação de que a unidade foi liberada. Esse contrato de negócio é igual nos vídeos de orquestração e coreografia.

O artigo também mostra o caminho de sucesso. Com pagamento confirmado, a reserva segue para atendimento e o pedido passa a **CONFIRMADO**. Se um problema surgir depois da cobrança, o fluxo pode precisar de um estorno, com regras e prazos diferentes da liberação de estoque. Uma tabela deve relacionar o efeito já confirmado, a ação compensatória, quem a executa e a evidência de que ela foi concluída.

| Vídeo | O que aparece na cena | O que a página explica |
| --- | --- | --- |
| 1. Por que existe uma Saga | Aproveitar a comparação atual. Mostrar os commits locais, a recusa do pagamento e a unidade que continua reservada em um fluxo. No outro, o estoque volta após a compensação. Fixar os contadores de reserva e o estado final do pedido. | Uma Saga encadeia operações de negócio que podem ficar visíveis em momentos diferentes. A compensação cria um novo efeito e preserva o histórico. Uma reserva pode permanecer registrada como liberada. |
| 2. Saga Orchestration · Orquestração | Dar uma trilha ao orquestrador. Mostrar **ReservarEstoque**, **EstoqueReservado**, **CobrarPagamento**, **PagamentoRecusado**, **LiberarEstoque** e **EstoqueLiberado**. A trilha avança de reserva pendente a pagamento pendente e depois a cancelamento concluído. | O orquestrador decide o próximo comando ao observar o resultado da ação anterior. Explicar estado persistente, sagaId, recuperação após reinício, prazos por etapa e reenvio com identificador estável. Um componente lógico pode coordenar o processo com execução replicada. |
| 3. Saga Choreography · Coreografia | Pedidos publica **PedidoCriado**. Estoque reage e publica **EstoqueReservado**. Pagamentos publica **PagamentoRecusado**. Estoque reage e publica **EstoqueLiberado**. Pedidos observa a recusa e a liberação e atualiza seu estado. | Cada serviço tem regras para reagir aos fatos que recebe. Mostrar quem publica, quem consome, qual entidade muda e qual ID correlaciona o processo. Discutir dependências entre eventos, ciclos, versões de esquema e investigação de fluxos pendentes. |
| 4. Quando a compensação falha | A recusa chega, a primeira tentativa de liberação expira e o pedido fica em **CANCELANDO**. A nova tentativa reaproveita o ID da compensação. Com a confirmação da liberação, o contador de reservas chega a zero e o pedido passa a **CANCELADO**. | Diferenciar nova tentativa de compensação e revisão manual quando o orçamento se esgota. Mostrar o impacto de confirmar o cancelamento cedo demais e como observar pedidos presos e reprocessá-los com segurança. |

**Tabela de decisão do artigo**

| Pergunta | Orquestração | Coreografia |
| --- | --- | --- |
| Onde se encontra a próxima ação? | No estado e nas regras do processo coordenado. | Nas assinaturas de eventos e nas regras de cada participante. |
| Onde investigar um pedido preso? | No registro da Saga e no último comando ou resposta. | No histórico correlacionado de eventos e no progresso dos consumidores. |
| Quem controla o prazo e a recuperação? | O coordenador pode aplicar um prazo ao processo. Os participantes tratam suas falhas locais. | Os participantes aplicam políticas locais. O desenho precisa indicar quem detecta e trata pedidos atrasados. |
| Em que caso faz sentido? | Processos com várias ramificações que precisam de visibilidade do estado global e histórico de decisões. | Fluxos menores em que os eventos pertencem naturalmente ao domínio de cada serviço e as dependências são manejáveis. |

O texto deve diferenciar recusa de pagamento e timeout com resultado desconhecido. No segundo caso, mostrar consulta de status ou retry idempotente antes de concluir que a cobrança falhou. Incluir entrega repetida, eventos fora de ordem e concorrência pela última unidade. Explicar commits locais e estados intermediários. Dar contexto sobre 2PC para situar o tipo de garantia oferecida. Relacionar publicação durável a Outbox e deduplicação a Idempotência. [Artigo sobre orquestração](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html) · [Artigo sobre coreografia](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-choreography.html)

**Resultado esperado.** O leitor consegue dizer quem toma a decisão em cada estilo, por que o pedido pode ficar em cancelamento pendente e o que acontece se a compensação falhar.

## Retry, timeout e backoff

**Cinco vídeos** em */retry-backoff/*.

Usar um checkout com prazo total de 1.000 ms, até três tentativas e timeout de 250 ms por tentativa. Para o exemplo de backoff exponencial, usar esperas de 100 ms e 200 ms. No experimento com jitter, manter a mesma carga inicial, capacidade do servidor e janela de observação.

| Vídeo | O que aparece na cena | O que a página explica |
| --- | --- | --- |
| 1. Timeout por tentativa e prazo total | Duas linhas do tempo com a mesma resposta lenta. Em uma, cada chamada olha o seu timeout. Na outra, um limite visível encerra a operação no prazo total. Indicar quando o cliente deixa de esperar. | O timeout local limita a espera por uma tentativa. O prazo total inclui tentativas e backoff. O servidor ainda pode concluir o efeito depois que o cliente desistiu. Explicar propagação de prazo e cancelamento. |
| 2. Quando vale repetir | Comparar indisponibilidade transitória seguida de sucesso com uma requisição rejeitada por validação. Usar a ligação com Idempotência para tratar timeout no pagamento. | A elegibilidade segue o contrato da dependência. Incluir 503 transitório e 429 sob limite, prazo e instrução de espera quando fornecida. Um erro de validação exige corrigir a entrada. Mostrar qual camada decide repetir e como ela sabe se a operação é segura. |
| 3. Backoff exponencial com limite | Comparar tentativas imediatas com esperas de 100 ms e 200 ms. Fixar o eixo e marcar o prazo total. | Mostrar o crescimento da espera e o teto. Explicar a diferença entre limitar intervalo, quantidade de tentativas e duração total. Mostrar como repetições imediatas podem prolongar uma saturação. |
| 4. Jitter e sincronização | Aproveitar a cena dos três clientes. De um lado, os retries voltam juntos. Do outro, chegam em momentos diferentes. O contador mostra atendimentos naquela janela. | Full jitter sorteia um atraso entre zero e o teto calculado pelo backoff. Usar um sorteio ilustrativo de 24, 96 e 164 ms sob teto de 200 ms. Explicar que colisões continuam possíveis e como a comparação isola a distribuição de chegadas. |
| 5. Amplificação entre camadas | Três camadas podem fazer até três tentativas totais cada. O serviço mais profundo recebe até 27 chamadas no pior caso. Em outro fluxo, uma única camada é responsável pelo retry. | Explicar multiplicação de tentativas e retries implícitos em SDKs e proxies. Mostrar como um orçamento limita carga adicional e quando combinar a política com Circuit Breaker. |

| Trecho | Tempo acumulado |
| --- | --- |
| Primeira tentativa usa todo o seu timeout | 0 a 250 ms |
| Espera de 100 ms | 250 a 350 ms |
| Segunda tentativa usa todo o seu timeout | 350 a 600 ms |
| Espera de 200 ms | 600 a 800 ms |
| A terceira tentativa cabe com até 200 ms de espera | 800 a 1.000 ms |

O artigo deve explicar como escolher timeouts a partir da distribuição de latência da dependência, margem de rede e meta do chamador. Incluir pseudocódigo que verifica falha elegível, limite de tentativas e tempo restante para backoff e nova chamada. Mostrar a terceira tentativa com timeout reduzido ou a decisão de encerrar. Incluir os sinais para revisar a política em produção, como tentativas por solicitação, sucesso após retry e latência final. [Artigo sobre timeouts, retries e jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · [Guia da AWS sobre limites de retry](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html)

**Resultado esperado.** O leitor consegue prever quantas tentativas cabem em um prazo, distinguir backoff de jitter e reconhecer quando outra tentativa aumenta a sobrecarga.

## Consistência, concorrência e histórico

### Idempotência · /idempotency/

- **Vídeo principal.** O vídeo aprovado de uma e duas cobranças abre a página. Explicar qual intenção a chave pag-7f3a identifica e por quanto tempo o contrato da API considera aquela chave válida.
- **Complemento visual, se necessário.** Duas requisições concorrentes têm a mesma chave. Uma registra a execução e a outra aguarda, consulta o estado ou recebe a resposta prevista pelo contrato. Separar o efeito de negócio da resposta que o cliente recebe em cada tentativa.
- **Artigo.** Cobrir escopo da chave, divergência de payload, registro atômico da chave e do efeito local e falhas depois do envio a um provedor externo. Introduzir Inbox para deduplicação no consumidor e explicar quando consultar o provedor ou reconciliar. [Artigo sobre retries idempotentes](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

### Transactional Outbox · /transactional-outbox/

- **Vídeo 1 · Dual write.** Reaproveitar a queda após o commit. Com Outbox, pedido e evento pendente foram gravados na mesma transação. O publicador encontra o evento depois da retomada.
- **Vídeo 2 · Entrega repetida.** O broker aceita evt-42, o publicador cai antes de registrar a confirmação e o mesmo ID sai novamente. A deduplicação do consumidor mantém um único efeito.
- **Vídeo 3 · Ordem por entidade.** Criar e cancelar o mesmo pedido e simular chegada invertida. Mostrar versão por entidade e uma estratégia compatível com o broker. Explicar quando a chave de partição ajuda e o que o consumidor faz com uma lacuna de versão.
- **Artigo.** Comparar polling e CDC em atraso, complexidade e monitoramento. Incluir schema mínimo, retenção, idade do pendente mais antigo e vínculo com Inbox. [Artigo sobre Transactional Outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### Isolamento de transações · /transaction-isolation/

- **Vídeo 1 · A última unidade.** Explicitar que os dois clientes leem a mesma quantidade antes de escrever. Com uma atualização condicional, o segundo cliente descobre que perdeu a disputa ao verificar quantas linhas foram alteradas.
- **Vídeo 2 · Regra em várias linhas.** Usar duas linhas alteradas concorrentemente sob um invariante em comum. Visualizar a anomalia e o fluxo serializável em que um aborto exige repetir a transação inteira.
- **Vídeo 3 · Locks e versões.** Comparar uma transação em espera por lock pessimista com uma escrita que detecta conflito por versão otimista.
- **Artigo.** Usar PostgreSQL nos exemplos e explicitar os snapshots de cada caso. Incluir tabela de anomalias para dirty read, phantom read e lost update, e delimitar o papel de constraints, níveis de isolamento, locks e retry. [Isolamento de transações no PostgreSQL](https://www.postgresql.org/docs/current/transaction-iso.html)

### Modelos de consistência · /consistency-models/

- **Vídeo 1 · Leitura após escrita.** Usar líder e réplica retornando versões diferentes. Comparar aceitar v1 e aplicar uma garantia de leitura após a escrita de v2.
- **Vídeo 2 · Partição.** Aplicar a mesma falha de rede em dois fluxos. Mostrar quando uma região recusa a operação para manter uma garantia e quando atende sob uma política que admite divergência e recuperação posterior.
- **Vídeo 3 · Decisão de produto.** Comparar leitura de saldo e leitura de recomendações. Mostrar quando um valor desatualizado faz o usuário tomar uma decisão incorreta e quanto custa oferecer a garantia mais forte.
- **Artigo.** Explicar linearizabilidade, consistência eventual e garantias de sessão. Situar CAP durante uma partição. Conectar replicação, quórum e atraso à garantia concreta de cada sistema. [Níveis de consistência do Cosmos DB](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels)

### CQRS e Event Sourcing · /cqrs-event-sourcing/

- **Vídeo 1 · CQRS.** O modelo de escrita valida um pedido e o modelo de leitura entrega um painel pronto. Começar com modelos distintos no mesmo banco para mostrar qual decisão CQRS resolve.
- **Vídeo 2 · Estado a partir dos eventos.** Acompanhar o pedido de vazio a pago pelo histórico. Distinguir estado atual e fonte autoritativa do histórico em exemplos que chegam ao mesmo resultado.
- **Vídeo 3 · Replay de projeção.** Aproveitar a perda do índice da cena atual. Reaplicar eventos em uma projeção nova com checkpoint, acompanhar o atraso e fazer a troca quando a leitura estiver atualizada.
- **Artigo.** Explicar CQRS e Event Sourcing como decisões independentes que podem ser combinadas. Cobrir versão do evento, ordem por agregado, concorrência no append e replay isolado de efeitos externos, como e-mails ou cobranças. [Artigo sobre CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs) · [Artigo sobre Event Sourcing](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)

### Locks distribuídos · /distributed-locks/

- **Vídeo principal.** Aproveitar A com token 41 e B com token 42. Fixar a linha do tempo para visualizar aquisição, pausa, expiração do lease e retomada de A. Mostrar a recusa da escrita antiga no destino que valida o token.
- **Complemento.** Destacar a validação atômica junto da escrita. Comparar um destino que guarda a versão mais alta já observada com uma integração que aceitaria a ação tardia.
- **Artigo.** Tratar renovação, pausas longas, atraso de rede, diferenças entre relógios e alternativas como constraint local, idempotência ou fila por chave, dependendo do recurso. [Artigo sobre locks distribuídos e fencing](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)

### Ledger de partidas dobradas · /double-entry-ledger/

- **Vídeo 1 · Partida balanceada.** Transferir R$ 100 entre dois saldos de passivo da plataforma. O débito reduz a obrigação com o cliente e o crédito aumenta a obrigação com o lojista. Mostrar as duas pernas juntas.
- **Vídeo 2 · Estorno.** Exibir os lançamentos originais e a partida inversa com referência à primeira. Os saldos voltam ao início e as duas partidas ficam no histórico.
- **Vídeo 3 · Reconciliação.** Colocar lançamentos internos e eventos do provedor em trilhas com o mesmo relógio. Destacar uma divergência que exige investigação e acompanhamento.
- **Artigo.** Usar uma tabela com contas, débitos, créditos e referências em vez de esconder as partidas por trás do saldo. Explicar equilíbrio por moeda, atomicidade e IDs estáveis e distinguir projeção de saldo de histórico. [Contabilidade financeira no TigerBeetle](https://docs.tigerbeetle.com/coding/financial-accounting/)

## Resiliência e capacidade

### Circuit Breaker · /circuit-breaker/

- **Vídeo 1 · Máquina de estados.** Aproveitar a cena atual e explicitar fechado, aberto e meio aberto. Marcar quais chamadas chegam à dependência e quando o circuito deixa passar a sondagem.
- **Vídeo 2 · Recuperação parcial.** Comparar uma reabertura que libera uma rajada com sondagens limitadas. Mostrar o retorno ao estado aberto quando o teste falha.
- **Artigo.** Explicar janela, volume mínimo, classes de erro, tempo de espera, limite de sondagens e fallback de negócio. Conectar a política com retry e deadline e mostrar quais métricas revelam aberturas excessivas. [Artigo sobre Circuit Breaker](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)

### Rate Limiting · /rate-limiting/

- **Vídeo principal.** Acrescentar reposição ao token bucket atual. Com a mesma entrada, mostrar quais pacotes consomem tokens, quais recebem 429 e quais voltam a passar quando a cota se recupera.
- **Artigo.** Trabalhar com um balde inicialmente cheio de três tokens e reposição de um token por segundo. Explicar capacidade de rajada, taxa média, cota por tenant, coordenação entre instâncias e aviso de espera. Usar uma figura estática para comparar leaky bucket se ajudar a explicar a cadência.
- **Revisão.** Conferir a contagem ao longo do tempo e a diferença entre limitar admissão na entrada e reduzir produção quando uma fila interna satura. [Guia da Microsoft sobre throttling](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/throttling)

### Backpressure e sobrecarga · /backpressure/

- **Vídeo 1 · Fila enchendo.** Aproveitar o produtor e os workers da cena atual. Mostrar o trabalho aguardando no produtor, o consumidor drenando a fila e a volta gradual do envio.
- **Vídeo 2 · O que fazer sob saturação.** Comparar espera limitada pelo prazo e descarte de trabalho que já perdeu sua utilidade. Preservar um fluxo prioritário para mostrar o papel do isolamento de recursos.
- **Artigo.** Explicar tamanho, idade e espera estimada na fila. Distinguir picos curtos de sobrecarga sustentada, detalhar o efeito de buffers maiores e relacionar backpressure a load shedding, bulkhead e rate limiting. [Artigo sobre backlogs de filas](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/)

### Testes de resiliência · /resilience-testing/

- **Vídeo principal.** Manter a mesma falha de latência nas duas variantes. Acrescentar linha de base e marcar começo e fim da intervenção. Mostrar o tempo de retorno ao limite definido.
- **Artigo.** Incluir uma ficha com hipótese, métrica, carga, escopo, duração, critério de parada e resultado. Usar como hipótese que, ao retirar a falha, o p95 volta ao limite em até um minuto. Explicar o que as condições testadas permitem concluir.
- **Complemento visual, se necessário.** Comparar uma dependência lenta e uma falha de zona para discutir objetivos de recuperação distintos. [Princípios de Chaos Engineering](https://principlesofchaos.org/)

## Observabilidade e confiabilidade

### Tracing distribuído · /distributed-tracing/

- **Vídeo 1 · Diagnóstico síncrono.** Preservar o checkout de 1,4 s e o span do banco de 1,2 s. Acrescentar chamadas sobrepostas e marcar o caminho que bloqueia a resposta em um eixo comum.
- **Vídeo 2 · Tempo de fila.** Mostrar produtor, fila e consumidor. Distinguir o tempo da espera e o do processamento. Explicar propagação de contexto e links entre spans quando a topologia exigir.
- **Artigo.** Definir trace, span, relação de pai e filho e cabeçalho traceparent. Mostrar por que somar spans sobrepostos pode superar a duração real e como identificar lacunas de instrumentação. [Propagação de contexto no OpenTelemetry](https://opentelemetry.io/docs/concepts/context-propagation/)

### Observabilidade · /observability/

- **Vídeo 1 · Média e cauda.** Usar a amostra de 98 respostas de 180 ms e duas de 3 s. Mostrar média de 236,4 ms e p99 de 3 s pelo método do posto mais próximo, com a mesma escala.
- **Vídeo 2 · Da métrica à investigação.** Começar pelo p99 alto numa rota, abrir um trace representativo e conectar o span lento aos logs da dependência. Manter à vista a janela, a rota e o ID da operação.
- **Artigo.** Explicar o que taxa, erros, duração, traces e logs respondem. Detalhar histogramas, cardinalidade e escolha do recorte. Incluir um exemplo em que a métrica agregada esconde uma rota afetada. [Introdução à observabilidade no OpenTelemetry](https://opentelemetry.io/docs/concepts/observability-primer/)

### OpenTelemetry · /opentelemetry/

- **Vídeo 1 · Onde o sinal nasce.** Mostrar a aplicação produzindo uma métrica e um span. Identificar API, SDK e instrumentação automática em ações concretas.
- **Vídeo 2 · Collector e OTLP.** Aproximar a cena atual de um pipeline real. Mostrar receiver, processor e exporter e o que ocorre quando o destino fica indisponível e a fila cresce.
- **Vídeo 3 · Sampling e volume.** Comparar uma decisão no início do trace com uma decisão depois de observar seus spans. Mostrar o que cada política faz com um trace de falha ou alta latência.
- **Artigo.** Explicar instrumentação, transporte, processamento e armazenamento. Incluir propagação de contexto, atributos, remoção de dados sensíveis, filas, memória e monitoramento de perdas no pipeline. [Documentação do Collector](https://opentelemetry.io/docs/collector/) · [Documentação sobre sampling](https://opentelemetry.io/docs/concepts/sampling/)

### SLO e Error Budget · /slo-error-budget/

- **Vídeo 1 · Meta e orçamento.** Usar meta de sucesso de 99,9% e uma janela com um milhão de requisições elegíveis. O contador mostra até mil falhas toleradas. Indicar quais requisições entram no indicador.
- **Vídeo 2 · Velocidade de consumo.** Aproveitar 0,1% e 1% de erro sob a mesma taxa de requisições. Mostrar 1× e 10× e como o orçamento evolui enquanto as condições se mantêm.
- **Vídeo 3 · Alertas por janelas.** Comparar pico isolado e falha persistente. Fazer as janelas curta e longa avançarem no mesmo eixo para mostrar a diferença nas decisões de alerta.
- **Artigo.** Distinguir SLI, SLO e SLA. Calcular orçamento restante e burn rate separadamente. Apresentar volume mínimo, ação esperada da equipe e o que revisar ao transportar os parâmetros para outro serviço. [Artigo do Google SRE sobre alertas por SLO](https://sre.google/workbook/alerting-on-slos/)

## Critérios para concluir cada ajuste

1. Conferir se cada vídeo responde a uma pergunta e se a próxima pergunta ficou em uma nova seção ou numa figura de apoio.
2. Calcular os resultados antes de renderizar e conferir se as ações visíveis levam ao resultado sob as hipóteses escritas.
3. Testar a leitura no celular, em silêncio e com o vídeo pausado. Conferir texto acessível, ordem dos vídeos e legibilidade do quadro de prévia.
4. Verificar os links do artigo, os MP4s e GIFs, a prévia do catálogo e a navegação entre temas. Conferir se cada download corresponde ao vídeo descrito.
