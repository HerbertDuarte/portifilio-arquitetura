## O caso concreto

O serviço de pedidos grava o pedido 42 no banco e publica o evento `PedidoCriado` no broker, para que estoque e notificações reajam. O processo cai logo depois do commit do banco, antes da publicação. Resultado: o pedido existe, mas nenhum outro serviço sabe dele. O estoque não reserva, o cliente não recebe a confirmação, e nada no sistema acusa o problema.

## O problema que a outbox resolve

Gravar no banco e publicar no broker são duas escritas em sistemas diferentes. Não há transação que as englobe. Isso gera o problema do **dual write**: qualquer ordem falha.

- **Gravar e depois publicar.** Se a publicação falha ou o processo cai, o pedido existe sem evento. A perda é silenciosa.
- **Publicar e depois gravar.** Se a gravação falha, o evento existe sem pedido. Outros serviços reagem a algo que não aconteceu.

Tentar tratar cada erro com um `try/catch` não resolve, porque a queda do processo acontece entre as duas escritas, sem chance de tratamento.

## Sem o conceito

```java
@Transactional
public void criarPedido(Pedido pedido) {
    pedidosRepository.save(pedido);                  // commit acontece aqui, ao sair do método
    broker.publicar("PedidoCriado", pedido.toJson()); // se o processo cair antes, o evento se perde
}
```

Mesmo com `@Transactional`, o envio ao broker acontece fora da transação do banco. Uma queda entre as duas linhas perde o evento sem deixar rastro.

## Com o conceito

```java
@Transactional
public void criarPedido(Pedido pedido) {
    pedidosRepository.save(pedido);
    outboxRepository.save(new EventoOutbox(
        UUID.randomUUID(),            // ID estável do evento
        "pedido:" + pedido.getId(),   // agregado
        "PedidoCriado",
        pedido.toJson(),
        Instant.now(),
        null                          // publicado_em nulo = pendente
    ));
}   // pedido e evento são gravados no mesmo commit, ou nenhum dos dois
```

O evento vira mais uma linha no mesmo banco, e a transação garante que ele existe se e somente se o pedido existe. Um publicador separado lê as linhas pendentes e envia cada uma ao broker.

## Esquema mínimo

```sql
CREATE TABLE outbox (
  id           uuid PRIMARY KEY,   -- ID estável; o consumidor usa para deduplicar
  agregado     text NOT NULL,      -- ex.: pedido:42; define a chave de partição
  tipo         text NOT NULL,      -- ex.: PedidoCriado
  payload      jsonb NOT NULL,
  criado_em    timestamptz NOT NULL DEFAULT now(),
  publicado_em timestamptz         -- NULL = pendente
);
```

O `id` é o que permite deduplicar. Se o publicador enviar o mesmo evento duas vezes, o consumidor reconhece o mesmo `id` e não repete o efeito.

## Como o publicador lê a outbox

Há duas formas principais de ler as linhas pendentes:

| Aspecto | Polling | CDC (Change Data Capture) |
| --- | --- | --- |
| Como funciona | Consulta periódica das linhas com `publicado_em` nulo | Lê o log de transações do banco e emite cada inserção |
| Atraso | Limitado pelo intervalo de consulta | Próximo do tempo de commit |
| Complexidade | Simples, mas exige controle de concorrência entre workers | Exige conector e acesso ao log de replicação |
| Monitoramento | Idade do evento pendente mais antigo | Atraso de replicação do conector |

O polling costuma bastar para volumes moderados e é mais fácil de explicar em incidentes. Para vários workers consultando a mesma tabela, use `SELECT ... FOR UPDATE SKIP LOCKED` para que cada worker pegue linhas diferentes:

```sql
SELECT id, tipo, payload FROM outbox
WHERE publicado_em IS NULL
ORDER BY criado_em
LIMIT 100
FOR UPDATE SKIP LOCKED;
```

## Publicação repetida

O publicador pode enviar o evento e cair antes de marcar `publicado_em`. Quando voltar, reenvia. O broker recebe o mesmo `id` duas vezes, e isso é aceitável desde que o consumidor seja idempotente. Essa é a parte que a outbox não resolve sozinha: ela garante entrega pelo menos uma vez, não exatamente uma vez.

## O consumidor e a Inbox

O consumidor grava o `id` do evento em uma tabela de processados, na mesma transação do efeito de negócio. Uma entrega repetida encontra o `id` e não repete o efeito. O detalhe está na página de Idempotência, em Transactional Inbox.

## Ordem por entidade

Eventos de uma mesma entidade podem chegar fora de ordem. Criar e cancelar o mesmo pedido gera dois eventos; se o cancelamento chega primeiro, o consumidor precisa saber que o `PedidoCriado` é antigo.

A solução usa uma versão por entidade. Cada evento carrega o número da versão do agregado. O consumidor aplica o evento só se a versão for maior que a última aplicada.

```java
int ultima = estados.versaoAtual(pedidoId);
if (evento.versao() <= ultima) return;   // antigo ou repetido: ignorar
if (evento.versao() > ultima + 1) {
    aguardarOuBuscarVersaoFaltante(pedidoId, ultima + 1);
}
estados.aplicar(evento);
```

Uma chave de partição pelo agregado ajuda: o broker mantém a ordem dentro de uma partição, e todos os eventos de um pedido vão para a mesma partição. A ordem entre pedidos diferentes continua não garantida, e isso normalmente é aceitável.

## Retenção e monitoramento

Linhas publicadas ocupam espaço. Remova-as depois de um período de retenção. Hipótese do exemplo: o broker mantém os eventos por 7 dias para reprocessamento, e a outbox guarda só o que foi publicado nas últimas 24 horas.

Acompanhe a idade do evento pendente mais antigo, a taxa de reenvios e o tamanho da tabela. A idade crescente indica que o publicador parou, mesmo com o banco saudável. Esse alarme é mais útil que a contagem de linhas pendentes, porque uma fila grande mas recente pode ser normal em pico.

## Limites

- A outbox não elimina a necessidade de consumidores idempotentes.
- Ela aumenta a carga do banco: cada evento é uma escrita extra e uma leitura do publicador.
- O atraso entre commit e publicação é aceito pelo sistema. Se o consumidor precisa de resposta imediata, a outbox não é a ferramenta certa para esse trecho.

Artigo: AWS Cloud Design Patterns, Transactional Outbox | https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html
