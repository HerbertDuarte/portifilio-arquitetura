## O caso concreto

No checkout, Pedidos, Estoque e Pagamentos têm bancos próprios. O pedido 42 precisa reservar uma unidade, cobrar o cliente e confirmar a venda. O estoque reserva a unidade, mas o pagamento é recusado. A reserva continua presa: nenhum passo desfaz o que o estoque já confirmou, e a unidade fica indisponível para outros clientes.

## O problema que a saga resolve

Uma operação de negócio que atravessa serviços não pode ser uma transação de banco comum, porque cada serviço tem seu próprio banco. O problema tem três partes:

- **Atomicidade.** Ou todas as etapas acontecem, ou nenhuma. Sem isso, o estado fica pela metade.
- **Falhas parciais.** Uma etapa confirma e a seguinte falha. O sistema precisa de uma forma de desfazer ou concluir o que já foi feito.
- **Estados intermediários visíveis.** Entre uma etapa e outra, o sistema existe em um estado que não é final, e a equipe precisa saber lidar com isso.

## Sem o conceito

```java
@Transactional  // só existe dentro de um único banco
public void finalizarCheckout(Pedido pedido) {
    estoque.reservar(pedido.getItens());      // outro serviço, outro banco
    pagamentos.cobrar(pedido.getTotal());     // se falhar aqui...
    pedido.confirmar();                       // ...a reserva já ficou presa
}
```

A anotação `@Transactional` não envolve chamadas HTTP a outros serviços. Se a cobrança falha, o código não tem como desfazer a reserva.

## Com o conceito

```java
public void finalizarCheckout(Pedido pedido) {
    pedido.registrar(EstadoPedido.RESERVA_PENDENTE);
    String reservaId = estoque.reservar(pedido.getItens());       // etapa 1, commit local
    try {
        pagamentos.cobrar(pedido.getTotal());                      // etapa 2, commit local
        pedido.registrar(EstadoPedido.CONFIRMADO);
    } catch (PagamentoRecusado e) {
        pedido.registrar(EstadoPedido.CANCELANDO);
        estoque.liberar(reservaId);                                // compensação
        pedido.registrar(EstadoPedido.CANCELADO);
    }
}
```

Cada chamada é um commit local no serviço dono do dado. A compensação `liberar` é uma nova operação de negócio, que aparece no histórico como um evento próprio.

## Por que não usar 2PC

O two-phase commit (2PC) coordena um commit atômico entre bancos. Primeiro, cada participante prepara a transação e trava os recursos; depois, o coordenador decide commitar ou abortar. Ele garante atomicidade, mas tem custos:

- Os recursos ficam travados durante a fase de preparação, esperando a decisão do coordenador.
- Se o coordenador cai nesse ponto, os participantes ficam bloqueados sem saber o desfecho.
- Nem todos os serviços suportam o protocolo, e muitos sistemas modernos não o expõem.

A saga troca essa atomicidade por commits locais e compensações. O preço é aceitar estados intermediários e garantir que cada compensação possa ser executada com segurança.

## Orquestração e coreografia

Há duas formas de coordenar a saga:

| Pergunta | Orquestração | Coreografia |
| --- | --- | --- |
| Onde está a próxima ação? | No estado e nas regras do coordenador | Nas assinaturas de eventos de cada serviço |
| Onde investigar um pedido preso? | No registro da saga e no último comando | No histórico correlacionado de eventos |
| Quem controla prazo e recuperação? | O coordenador aplica o prazo ao processo | Cada serviço aplica políticas locais |
| Quando faz sentido? | Processos com ramificações e necessidade de visão global | Fluxos pequenos, em que os eventos pertencem ao domínio de cada serviço |

Na orquestração, um componente persiste o estado da saga e envia o comando seguinte. Se ele reinicia, lê o estado e continua de onde parou. Sem essa persistência, o reinício repete a reserva, como mostra o vídeo de orquestração.

Na coreografia, não existe coordenador. Pedidos publica `PedidoCriado`, Estoque reage e publica `EstoqueReservado`, e assim por diante. O fluxo emerge das reações, o que dá autonomia aos serviços e torna o fluxo completo difícil de ver em um lugar só.

## Compensações

Compensação é a ação que desfaz um efeito já confirmado. Ela não apaga o histórico; cria um novo efeito que referencia o original.

| Efeito já confirmado | Ação compensatória | Quem executa | Evidência |
| --- | --- | --- | --- |
| Reserva de estoque | Liberar as unidades | Estoque, por comando da saga | Evento `EstoqueLiberado` com o ID da compensação |
| Cobrança aprovada | Estorno | Pagamentos, pela regra do meio de pagamento | Registro de estorno que referencia a cobrança |
| Pedido confirmado | Cancelamento | Pedidos | Estado `CANCELADO` após a confirmação dos efeitos anteriores |

Nem toda ação tem compensação perfeita. Um e-mail enviado não pode ser desenviado; a alternativa é uma mensagem de correção. Por isso, o fluxo deve enviar notificações externas só no final, depois que os efeitos reversíveis foram confirmados.

## Recusa e timeout não são o mesmo caso

Uma recusa de pagamento é um resultado definitivo: compense. Um timeout tem resultado desconhecido: o pagamento pode ter passado. Antes de compensar, consulte o status ou repita a operação com a mesma chave, como na página de Idempotência. Compensar uma cobrança que existe gera um estorno desnecessário e uma experiência ruim para o cliente.

## Publicação e entrega

Os eventos da saga precisam ser publicados de forma durável, o que se resolve com Transactional Outbox: o evento é gravado na mesma transação que muda o estado. Os consumidores precisam aceitar entrega repetida e eventos fora de ordem, o que se resolve com Idempotência e versões por entidade.

## Limites e sinais de produção

A saga não garante isolamento: entre uma etapa e a compensação, outro processo pode ler a reserva pendente. Modele estados intermediários de forma explícita (`RESERVA_PENDENTE`, `CANCELANDO`) para que consultas e telas tratem esses estados como parte do fluxo.

Acompanhe pedidos por estado e pela idade do estado atual, compensações em tentativa, reservas abertas além do prazo esperado e consumidores atrasados. Um pedido preso em `CANCELANDO` por mais tempo que o prazo é um alarme, não um detalhe.

Artigo: Artigo sobre orquestração | https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html
Artigo: Artigo sobre coreografia | https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-choreography.html
