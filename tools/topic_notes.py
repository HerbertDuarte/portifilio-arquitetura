"""Explanations of the scenes and practical details for the topic articles."""

NOTES = {
    "idempotency": (
        "A primeira cobrança acontece nos dois fluxos. A resposta se perde e os dois clientes tentam de novo. No painel com chave, pag-7f3a volta no retry. A API encontra a cobrança #01 no registro e a devolve. O contador só chega a dois no fluxo sem deduplicação.",
        "Uma chave costuma ser única no escopo do cliente e da operação. Uma restrição única ajuda a arbitrar tentativas concorrentes. Se a chave reaparecer com outro payload, devolva um erro explícito. Se a primeira tentativa ainda estiver em andamento, documente se o cliente deve esperar, consultar o status ou repetir mais tarde.",
    ),
    "retry-backoff": (
        "Os mesmos três clientes encontram uma API que, após uma falha, consegue atender uma solicitação por vez. No primeiro painel, os retries voltam em bloco e disputam a vaga. No segundo, o jitter separa as chegadas. O contador mostra o que foi atendido dentro da mesma janela do exemplo.",
        "Uma política com full jitter sorteia uma espera entre zero e o teto daquela tentativa. O teto cresce exponencialmente até um limite. Antes de dormir, confira o prazo restante e, quando aplicável, respeite Retry-After. Reserve o retry para falhas conhecidas e acompanhe tentativas extras como parte da carga total.",
    ),
    "circuit-breaker": (
        "As mesmas chamadas chegam aos dois painéis. Sem circuito, todas seguem para a dependência instável. No painel inferior, após as falhas iniciais, o circuito recusa chamadas localmente. Depois da espera, uma sondagem bem-sucedida libera o tráfego. O contador mede chamadas que realmente tocaram a dependência.",
        "Configure a janela de medição e o volume mínimo por dependência. Um circuito que abre por duas falhas em duas chamadas é sensível a ruído em serviços de baixo tráfego. Separe erros de negócio de falhas de infraestrutura e limite sondagens em meio aberto para evitar outra rajada durante a recuperação.",
    ),
    "saga-pattern": (
        "Nos dois painéis, a unidade é reservada antes da cobrança. Como o pagamento é recusado, o estoque fica preso no fluxo sem compensação. A saga orquestrada envia a liberação ao estoque e devolve o contador de reservas pendentes a zero.",
        "Persista a etapa da saga antes de prosseguir e associe comandos a um identificador de operação. Modele a compensação conforme a regra de negócio. Uma reserva pode ser liberada e uma cobrança já confirmada pode exigir estorno, ambos com histórico e política própria de retry.",
    ),
    "transactional-outbox": (
        "Nos dois painéis, o pedido é gravado. O processo cai antes da primeira publicação. No fluxo com outbox, o commit também deixou o registro do evento no banco. Após a retomada, o publicador encontra o registro pendente e o broker recebe evt-42.",
        "Num publicador por polling, escolha um mecanismo de concorrência para impedir dois workers de disputar registros e acompanhe a idade do evento pendente mais antigo. Com CDC, monitore o atraso de replicação. Use o ID do evento para absorver reenvios e preserve ordem por entidade quando o consumidor depender dela.",
    ),
    "distributed-tracing": (
        "A duração externa é 1,4 s nos dois painéis. A primeira visualização mede só o Gateway. No trace completo, os spans compartilham o mesmo eixo de tempo, e a consulta ao banco ocupa 1,2 s dentro da requisição.",
        "O tempo de um span pai inclui períodos usados por seus filhos. Em chamadas paralelas, some apenas a união dos intervalos se estiver estimando tempo de espera. Para descobrir o caminho crítico, procure as dependências que realmente bloqueiam o retorno e correlacione o trace lento com o volume e a latência da mesma janela.",
    ),
    "transaction-isolation": (
        "Os clientes A e B tentam reservar a última unidade. Na checagem separada, duas leituras antigas levam a duas confirmações. No fluxo condicionado, a segunda atualização chega depois que o estoque foi consumido e afeta zero linhas.",
        "Para um único item, uma operação como UPDATE estoque SET unidades = unidades - 1 WHERE id = ? AND unidades > 0 combina a guarda e a escrita. Se a confirmação envolver outras tabelas, mantenha as mudanças na mesma transação e verifique se o isolamento permite o invariante escolhido. Simule concorrência real no teste.",
    ),
    "rate-limiting": (
        "Seis pedidos chegam em uma rajada. O fluxo superior encaminha os seis à API. No exemplo de token bucket, há três tokens e o restante da rajada chega antes da reposição. Os três excedentes recebem 429 na entrada.",
        "Dimensione a capacidade do balde a partir da rajada que o serviço tolera. A taxa de reposição determina o ritmo médio de longo prazo. Aplique cotas por identidade quando a justiça for importante e trate o atraso sugerido ao cliente de forma compatível com backoff e jitter.",
    ),
    "backpressure": (
        "Os dois produtores têm oito trabalhos e os workers processam no mesmo ritmo. A fila sem controle acumula pendências. A fila limitada sinaliza pressão ao produtor, que segura o restante e libera novos trabalhos conforme a fila drena.",
        "Defina a capacidade da fila em função do tempo máximo de espera. Um buffer que segura dez minutos de trabalho pode ser inútil para uma requisição que vence em segundos. Monitore o tamanho e a idade da fila e propague a redução de ritmo ao produtor antes de abrir mais concorrência.",
    ),
    "observability": (
        "A amostra ilustrativa tem 98 respostas de 180 ms e duas de 3 s. A média fica em 236 ms, enquanto o p99 pelo método do posto mais próximo está em 3 s. Os dois painéis usam a mesma escala para mostrar quanta informação é perdida ao resumir a latência pela média.",
        "Métricas ajudam a identificar a janela e a rota afetadas. Use exemplares ou IDs de trace para encontrar requisições representativas e consulte logs estruturados para recuperar o evento que causou o atraso. Em histogramas agregados, preserve a distribuição antes de calcular novamente percentis.",
    ),
    "opentelemetry": (
        "A aplicação produz os mesmos sinais nos dois painéis. O envio direto acopla a configuração de saída ao serviço. Com Collector, os sinais entram por OTLP, passam pelo processamento e saem para os destinos configurados. As cores acompanham os sinais nos dois caminhos.",
        "Em uma arquitetura com agente e gateway, use o agente para coletar próximo da aplicação e o gateway para políticas compartilhadas. Dimensione fila, memória e limites de batch a partir do volume. Tenha um plano para quando o destino ficar indisponível e monitore descartes do próprio pipeline.",
    ),
    "consistency-models": (
        "O cliente grava v2 no líder em ambos os painéis. Antes da replicação, a leitura na réplica retorna v1. A leitura no líder retorna v2 nesse exemplo. A chegada tardia da versão nova à réplica mostra a convergência.",
        "A garantia de leitura após escrita pode ser aplicada por sessão ou por operação. Alternativas incluem ler no líder, propagar uma versão mínima ou aguardar a réplica alcançar a posição da escrita. Defina o que fazer quando essa espera exceder o prazo da requisição.",
    ),
    "slo-error-budget": (
        "A meta de sucesso de 99,9% é a mesma. Em um painel o erro observado é 0,1%, o ritmo permitido pelo orçamento. No outro, os erros chegam a 1%. Com volume igual nos dois fluxos, a barra avança dez vezes mais rápido no segundo.",
        "Modele a fração de orçamento gasta como o número de falhas na janela de avaliação dividido pelo número de falhas toleradas na janela do SLO. O burn rate ajuda a decidir a urgência. Em períodos de pouca demanda, examine quantas requisições representam aquela taxa antes de acionar equipe.",
    ),
    "cqrs-event-sourcing": (
        "A visão de leitura é apagada nos dois cenários. No exemplo sem histórico, o índice perdido não dá informação para recuperar o pedido. No outro, a projeção reaplica PedidoCriado e PagamentoAprovado e volta à versão Pago.",
        "Planeje a reconstrução criando uma nova projeção a partir de um checkpoint e trocando a leitura quando ela alcançar o fluxo principal. Controle versões de eventos e mantenha operações de replay isoladas de efeitos externos como enviar e-mail ou cobrar novamente.",
    ),
    "distributed-locks": (
        "A usa token 41 e pausa. B assume com token 42 e escreve. Quando A volta, a escrita atrasada substitui o valor no fluxo sem fencing. No outro, o destino já viu 42 e recusa o comando de A, que leva 41.",
        "A comparação de versões precisa ocorrer atomicamente junto da escrita, por exemplo por uma condição de atualização no armazenamento. Renovações de lease ajudam na operação, mas uma pausa de processo ou atraso de rede pode ultrapassar a expiração. Teste esse atraso com escrita real no destino.",
    ),
    "resilience-testing": (
        "A dependência recebe a mesma latência extra nos dois painéis. Sem um timeout compatível com o prazo, os workers ficam presos à espera. No segundo fluxo, as requisições retornam falha mais cedo e liberam capacidade. O pico de workers ocupados é uma medida ilustrativa do experimento.",
        "Escolha uma hipótese mensurável, como voltar ao p95 de referência em um minuto após retirar a falha. Compare sob a mesma carga, registre duração e intensidade da intervenção e defina como interromper o teste se a saturação ultrapassar o limite seguro.",
    ),
    "double-entry-ledger": (
        "O pagamento transfere R$ 100 do saldo do cliente ao do lojista. No primeiro exemplo, os saldos são sobrescritos no estorno e rastro do pagamento se perde. No ledger, o estorno cria uma segunda partida com os lados inversos e referencia a primeira. O saldo final é o mesmo, mas o histórico pode ser auditado.",
        "Valide a soma dos débitos e créditos por moeda e registre as partidas como uma unidade. Use identificadores estáveis para evitar duplicar lançamentos. Para reconciliar com um provedor de pagamento, mantenha a referência externa e compare os eventos de liquidação e estorno sem editar a partida original.",
    ),
}
