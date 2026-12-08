## O caso concreto

Um serviço de envio de notificações lê eventos de uma fila e chama um provedor de e-mail. Em um dia de promoção, a fila recebe o dobro da capacidade de processamento. Ninguém percebe por horas: a fila cresce, e o tempo entre o evento e o envio passa de minutos para horas. A memória do consumidor sobe até o processo ser reiniciado pelo orquestrador, e o backlog volta a crescer.

## O problema que backpressure resolve

Um sistema tem uma taxa de chegada e uma taxa de processamento. Quando a chegada é maior que o processamento por tempo suficiente, a diferença precisa ir para algum lugar. Sem controle, ela vai para a memória, para o disco ou para a fila, e a espera cresce sem limite.

Backpressure é o mecanismo que faz a diferença voltar ao produtor: quando o consumidor está saturado, ele sinaliza, e o produtor reduz o ritmo. O sistema fica lento na entrada, em vez de quebrar no meio.

## A relação entre fila e espera

A **Lei de Little** relaciona três grandezas em regime estável: o número médio de itens no sistema (L) é igual à taxa de chegada (λ) multiplicada pelo tempo médio de permanência (W), ou seja, L = λ × W.

Essa relação mostra por que filas grandes são perigosas. Se a fila tem 1.000 itens e o consumidor processa 10 por segundo, um item novo espera cerca de 100 segundos. Com a fila dobrada, a espera dobra, e o cliente que espera pela notificação recebe-a depois que ela já perdeu o sentido.

## Sem o conceito

```java
BlockingQueue<Evento> fila = new LinkedBlockingQueue<>();   // capacidade ilimitada
void receber(Evento e) {
    fila.add(e);     // nunca bloqueia; a memória cresce até o processo cair
}
```

## Com o conceito

```java
BlockingQueue<Evento> fila = new ArrayBlockingQueue<>(100);  // capacidade limitada

void receber(Evento e) throws InterruptedException {
    boolean aceito = fila.offer(e, 200, TimeUnit.MILLISECONDS);  // espera até 200 ms
    if (!aceito) throw new SobrecargaException();                 // sinaliza ao produtor
}
```

A fila limitada torna a saturação visível. O produtor espera até um prazo e, se a vaga não aparece, recebe um sinal. Ele decide: tentar mais tarde, reduzir o ritmo, descartar ou responder com erro.

## Dimensionando a fila

A capacidade deve vir da espera máxima tolerada, não do volume que cabe na memória. A conta é direta: capacidade = espera máxima / tempo de processamento por item.

Hipótese do exemplo: cada notificação leva 10 ms para ser processada, e a espera máxima tolerada é de 1 segundo. A fila pode ter até 100 itens. Acima disso, o item mais antigo já terá passado do prazo antes de começar a ser processado.

Uma fila que segura dez minutos de trabalho pode ser inútil para uma requisição que vence em segundos. Antes de aumentar o buffer, pergunte qual é a validade de cada item.

## Propagar o sinal ao produtor

Backpressure só funciona se o sinal chega ao produtor. Alguns mecanismos:

- **Bloqueio.** A chamada `put` espera até haver espaço. Simples, mas trava a thread do produtor.
- **Rejeição explícita.** O produtor recebe erro e aplica retry com backoff, como na página de Retry.
- **Limite de prefetch.** O consumidor pede ao broker apenas o número de mensagens que consegue processar. Em RabbitMQ, o parâmetro `prefetch`; em Kafka, `max.poll.records`, junto com o controle de quantas mensagens são processadas por vez.
- **Reactive Streams.** Cada consumidor pede (`request(n)`) o que pode processar. O produtor só envia dentro dessa demanda.

## Descarte, prioridade e isolamento

Nem toda carga precisa ser processada. Quando o sistema está saturado, descartar é melhor que processar tudo com atraso:

- **Descarte por prazo.** Trabalho vencido não tem mais utilidade. Descarte-o antes de gastar recurso com ele. Essa é uma forma de **load shedding**.
- **Prioridade.** Eventos críticos, como pagamentos, passam na frente de relatórios e notificações de marketing.
- **Bulkhead.** Separa pools de threads, conexões ou filas por tipo de trabalho. Um backlog de relatórios não deve derrubar o checkout, porque cada um tem seu compartimento.

```java
ExecutorService checkout = Executors.newFixedThreadPool(20);
ExecutorService relatorios = Executors.newFixedThreadPool(4);   // compartimento separado
```

## Pool de conexões

Pools de conexões são backpressure aplicado ao banco. Um pool de 20 conexões limita quantas consultas rodam ao mesmo tempo; as demais esperam. O erro comum é aumentar o pool para "resolver" a espera. Mais conexões que o banco aguenta geram contenção, e a latência piora. O tamanho ideal costuma ser pequeno, na casa das dezenas, e vem de medição.

## Consumidores de eventos

No consumidor, o sinal de saturação aparece como atraso. O **consumer lag** mede quantos eventos estão à espera de processamento. Um lag crescente indica que a taxa de consumo está abaixo da taxa de chegada. A resposta pode ser aumentar o número de consumidores (se a fila tem partições para isso), reduzir a entrada ou descartar eventos vencidos.

## Métricas

Acompanhe quatro números: tamanho da fila, idade do item mais antigo, espera estimada e taxa de descartes. O tamanho sozinho engana: uma fila pequena com itens antigos indica workers presos. A idade do item mais antigo é o alarme mais útil.

## Limites

Buffers absorvem picos curtos. Para sobrecarga sustentada, o buffer só adia o problema e aumenta a espera. Nesse caso, a capacidade precisa crescer, ou a entrada precisa cair. Trate sobrecarga sustentada como problema de capacidade, não de configuração de fila.

Artigo: Amazon Builders’ Library, backlogs de filas | https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/
