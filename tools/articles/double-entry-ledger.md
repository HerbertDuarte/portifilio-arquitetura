## O caso concreto

Uma plataforma de marketplace recebe R$ 100 de um cliente e repassa ao lojista. Depois, o pagamento é estornado. Se o sistema guarda apenas o saldo de cada conta e sobrescreve os valores, o estorno apaga o rastro: não há como saber que o pagamento existiu, quanto foi, nem se o estorno foi feito em duplicidade. A auditoria e a conciliação com o banco ficam impossíveis.

## O problema que o ledger resolve

Saldo é uma foto do momento. Ele diz quanto há em uma conta, mas não diz como chegou ali. Três problemas aparecem quando só o saldo existe:

- **Auditoria.** Não há histórico de movimentações confiável.
- **Erros silenciosos.** Uma atualização que grava só um lado do movimento deixa o sistema inconsistente, e nada acusa.
- **Duplicidade.** Repetir uma operação altera o saldo de novo, sem que ninguém perceba.

O ledger de partidas dobradas resolve os três. Cada movimento é registrado como uma partida com pelo menos dois lançamentos, um débito e um crédito de mesmo valor, e o saldo é derivado da soma de lançamentos.

## Sem o conceito

```java
// sobrescreve o saldo; nenhum histórico, nenhum equilíbrio verificado
saldoCliente = saldoCliente - 100;
saldoLojista = saldoLojista + 100;
```

Se a segunda linha falha, o cliente já foi debitado e o lojista não recebeu. Se o estorno roda duas vezes, o saldo muda duas vezes.

## Com o conceito

```java
// as duas pernas na mesma transação, com a mesma referência
ledger.transferir(
    Partida.id("pagamento:42")                    // ID estável da operação
        .moeda("BRL")
        .valor(100.00)
        .debito("cliente:7:passivo")              // obrigação com o cliente diminui
        .credito("lojista:3:passivo")             // obrigação com o lojista aumenta
        .build());
```

A função grava os dois lançamentos atomicamente e verifica que débitos e créditos somam o mesmo valor por moeda. Se qualquer parte falha, nada é gravado.

## Partidas

Uma partida registra o mesmo valor em duas contas. Hipótese do exemplo: um cliente paga R$ 100 a um lojista por meio da plataforma. A plataforma guarda duas obrigações: uma com o cliente, que tem saldo a receber, e outra com o lojista, que tem valor a repassar.

| Conta | Débito | Crédito | Referência |
| --- | --- | --- | --- |
| Obrigação com o cliente | R$ 100 | — | P-1 |
| Obrigação com o lojista | — | R$ 100 | P-1 |
| Total da partida | R$ 100 | R$ 100 | Equilibrada |

Débito e crédito são convenções de lado, não de sinal. Em contas de passivo, o crédito aumenta o saldo; o débito o reduz. Em contas de ativo, a regra se inverte. O importante é que a soma dos dois lados seja zero.

## Equilíbrio como invariante

O equilíbrio é a regra que o ledger verifica sempre: em cada moeda, a soma de todos os débitos é igual à soma de todos os créditos. Ele detecta lançamentos incompletos, valores digitados errado e contas que não existem. Não detecta erros que mantêm o equilíbrio, como um débito e um crédito na conta errada, por isso o equilíbrio é necessário, mas não suficiente.

## Estorno sem apagar o histórico

Para estornar, grave uma nova partida com os lados invertidos e uma referência à original. Nenhum lançamento antigo é editado.

| Partida | Conta | Débito | Crédito | Referência |
| --- | --- | --- | --- | --- |
| P-1 | Obrigação com o cliente | R$ 100 | — | Pagamento |
| P-1 | Obrigação com o lojista | — | R$ 100 | Pagamento |
| R-1 | Obrigação com o lojista | R$ 100 | — | Estorno de P-1 |
| R-1 | Obrigação com o cliente | — | R$ 100 | Estorno de P-1 |

Os saldos voltam ao ponto inicial e o histórico mostra as duas partidas. O saldo é uma projeção; a verdade está nas partidas. Se o estorno for repetido, o ID `R-1` já existe e a segunda tentativa é reconhecida, como em qualquer operação idempotente.

## Atomicidade e IDs estáveis

As duas pernas de uma partida são gravadas na mesma transação do banco. Use IDs estáveis para cada partida, derivados da operação de negócio, como `pagamento:42` para o pagamento do pedido 42. Se a requisição for repetida, o ledger encontra o ID e não cria um lançamento novo.

Use tipos monetários exatos, como inteiros em centavos ou `NUMERIC` no banco. Ponto flutuante acumula erros de arredondamento que quebram o equilíbrio.

## Saldo como projeção

O saldo de cada conta é a soma dos lançamentos. Para evitar somar o histórico inteiro a cada consulta, mantenha um saldo materializado, atualizado na mesma transação de cada partida. Esse saldo é uma projeção: se divergir da soma dos lançamentos, a soma prevalece e o saldo é recalculado.

## Pendente e liquidado

Pagamentos costumam ter estados: autorizado, pendente e liquidado. O ledger pode representar o estado de cada partida explicitamente, com o valor "pendente" separado do valor "liquidado". Assim, um estorno de uma partida ainda pendente não precisa ser tratado como estorno de dinheiro já recebido.

## Reconciliação

Reconciliação compara os lançamentos internos com os eventos de liquidação do provedor, pela referência externa. Diferenças típicas são:

- **Lançamento ausente.** O provedor liquidou e o ledger não tem a partida. Investigue se a notificação foi perdida.
- **Valor divergente.** O provedor liquidou R$ 98 e o ledger registrou R$ 100. Pode ser taxa, estorno parcial ou erro de integração.
- **Defasagem de data.** O provedor liquida em D+1; compare pelo dia de liquidação, não pelo dia da operação.

Hipótese do exemplo: o provedor liquida em D+1, e a divergência de R$ 2 precisa de investigação antes de qualquer ajuste. Nunca edite a partida original. Corrija com uma nova partida que referencia a divergência.

## Limites

- O ledger verifica equilíbrio, não correção de negócio. Um lançamento que cobra a taxa errada continua equilibrado.
- Um histórico imutável cresce sem parar. Defina retenção e arquivamento com cuidado, porque o histórico financeiro tem prazos legais.
- Reconciliar exige que o provedor ofereça eventos ou relatórios consultáveis. Sem isso, a conciliação vira trabalho manual.

Artigo: TigerBeetle, contabilidade financeira | https://docs.tigerbeetle.com/coding/financial-accounting/
