## O caso concreto

Um estoque tem uma única unidade de um produto. Dois clientes clicam em "comprar" no mesmo instante. Ambas as requisições leem `unidades = 1`, ambas verificam que há estoque, e ambas gravam `unidades = 0` e criam uma reserva. Duas pessoas receberam a mesma unidade.

O erro não está no código de cada requisição, que parece correto isoladamente. Está na intercalação das duas: a leitura de uma acontece antes da escrita da outra.

## O problema que o isolamento resolve

Quando transações rodam ao mesmo tempo, o banco precisa decidir o que cada uma enxerga do trabalho das outras. Essa decisão define as anomalias possíveis. As propriedades ACID descrevem a garantia:

- **Atomicidade.** A transação inteira acontece ou nenhuma parte acontece.
- **Consistência.** A transação leva o banco de um estado válido a outro estado válido, respeitando as constraints.
- **Isolamento.** Transações concorrentes se comportam como se rodassem uma após a outra, até o grau definido pelo nível de isolamento.
- **Durabilidade.** Um commit confirmado sobrevive a uma queda.

Esta página trata do isolamento. Os outros três são necessários, mas não resolvem a disputa pela última unidade sozinhos.

## Race condition e check-then-act

O padrão do caso é um **check-then-act**: ler um valor, decidir com base nele e escrever depois. Entre a leitura e a escrita, outra transação pode mudar o valor. Isso é uma **race condition** no nível do banco.

## Sem o conceito

```java
int unidades = estoque.lerUnidades(produtoId);   // lê 1
if (unidades > 0) {
    estoque.atualizarUnidades(produtoId, unidades - 1);  // grava 0 mesmo se outra transação já gravou
    reservas.criar(pedidoId, produtoId);
}
```

Se as duas requisições leem antes de qualquer escrita, as duas passam pela verificação.

## Com o conceito

```java
int linhas = jdbc.update(
    "UPDATE estoque SET unidades = unidades - 1 WHERE produto_id = ? AND unidades > 0",
    produtoId);
if (linhas == 0) throw new SemEstoque();   // perdeu a disputa
reservas.criar(pedidoId, produtoId);
```

A condição `unidades > 0` faz parte da escrita. O banco executa a verificação e a atualização juntas, sob um lock de linha. A segunda transação espera a primeira terminar, reavalia a condição sobre o valor já atualizado, e afeta zero linhas. A aplicação sabe que perdeu pelo número de linhas afetadas, não por uma leitura anterior.

## Anomalias

Anomalias são fenômenos que um nível de isolamento pode permitir. Cada uma tem um exemplo concreto:

| Anomalia | O que acontece | Exemplo |
| --- | --- | --- |
| Dirty read | Lê dado de transação não confirmada | Ver um estoque reduzido que depois sofre rollback |
| Non-repeatable read | A mesma linha muda entre duas leituras da mesma transação | Preço lido duas vezes com valores diferentes |
| Phantom read | Novas linhas aparecem em uma consulta repetida | Contagem de plantonistas muda no meio da transação |
| Lost update | Uma escrita sobrescreve outra feita a partir de leitura antiga | Dois clientes somam saldo a partir do mesmo valor |
| Write skew | Duas transações escrevem linhas diferentes sob um invariante comum | Dois plantonistas saem e o plantão fica vazio |

## Níveis de isolamento

O padrão SQL define quatro níveis, do mais fraco ao mais forte:

- **Read uncommitted.** Permite dirty read. Não é usado em sistemas de negócio.
- **Read committed.** Só lê dados confirmados. Permite non-repeatable read e phantom read.
- **Repeatable read.** Cada transação enxerga um snapshot estável do início. Permite write skew.
- **Serializable.** O resultado é equivalente a alguma execução serial das transações.

No PostgreSQL, o comportamento é específico:

- **Read uncommitted** se comporta como read committed; dirty read não ocorre.
- **Read committed** é o padrão. Cada comando enxerga os dados confirmados até seu início.
- **Repeatable read** usa um snapshot da transação. Não há phantom read, mas write skew é possível. Quando duas transações atualizam a mesma linha, a segunda falha com erro de serialização.
- **Serializable** detecta dependências perigosas e aborta uma das transações com SQLSTATE `40001`. A aplicação deve repetir a transação inteira.

## Locks pessimistas e otimistas

**Pessimista.** A transação trava a linha antes de ler e modificar:

```sql
BEGIN;
SELECT unidades FROM estoque WHERE produto_id = 7 FOR UPDATE;  -- trava a linha
UPDATE estoque SET unidades = unidades - 1 WHERE produto_id = 7;
COMMIT;
```

A segunda transação espera o `COMMIT` da primeira. É simples e seguro, mas reduz a concorrência e pode causar **deadlock**, quando duas transações esperam uma pela outra. Para evitar isso, trave os recursos sempre na mesma ordem.

**Otimista.** Nenhum lock é mantido. Uma coluna de versão detecta conflitos no momento da escrita:

```sql
UPDATE pedidos SET status = 'PAGO', versao = versao + 1
WHERE id = 42 AND versao = 3;   -- zero linhas = alguém escreveu antes
```

Se zero linhas forem afetadas, a aplicação relê o registro e tenta de novo. Funciona bem quando conflitos são raros. Com muitos conflitos, as repetições consomem mais recurso que o lock pessimista consumiria.

## Constraints e serializable

Constraints como `CHECK (unidades >= 0)` são a última linha de defesa. Elas não substituem o isolamento, mas impedem estados impossíveis mesmo quando o código tem um erro.

Para invariantes que atravessam várias linhas, como o plantão do exemplo, `SERIALIZABLE` é a ferramenta natural, com retry da transação inteira quando o banco aborta. Se o retry for impraticável, use um lock explícito em uma linha que represente o invariante, como uma linha de controle do plantão.

## Limites

- O isolamento tem custo de concorrência e, em alguns níveis, de abortos. Escolha o nível pelo invariante, não pelo padrão do framework.
- Uma transação longa mantém locks e snapshots por mais tempo, prejudicando outras. Mantenha transações curtas e não chame serviços externos dentro delas.
- O comportamento varia entre bancos. Os exemplos usam PostgreSQL; em outros bancos, confirme as anomalias permitidas no manual.

Artigo: PostgreSQL, isolamento de transações | https://www.postgresql.org/docs/current/transaction-iso.html
