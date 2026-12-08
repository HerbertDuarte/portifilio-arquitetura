## O caso concreto

Um cliente envia `POST /pagamentos` para cobrar R$ 120 de um pedido. A API processa a cobrança, mas a resposta se perde na rede e o cliente recebe um timeout. Sem saber se o pagamento passou, ele repete a requisição. Sem nenhuma proteção, o pedido é cobrado duas vezes.

Idempotência é a propriedade que impede esse efeito: executar a mesma operação uma ou várias vezes, com os mesmos dados, deixa o sistema no mesmo estado que uma execução única.

## Idempotência é sobre o efeito

Uma operação é idempotente quando repeti-la não muda o resultado do efeito. Definir o saldo como 100 é idempotente: repetir a ação deixa o saldo em 100. Somar 10 ao saldo não é: cada repetição soma de novo.

O HTTP já classifica alguns métodos. `GET`, `PUT` e `DELETE` são idempotentes pela especificação; `POST` não é. Mas a classificação do método não basta, porque o efeito real depende da implementação. Uma segunda chamada pode devolver outra resposta, como `201 Created` na primeira vez e `200 OK` na seguinte, sem alterar o estado.

Operações que somam, enviam e-mails ou cobram dinheiro precisam de um mecanismo explícito. O mais usado é a **chave de idempotência**.

## O problema que a idempotência resolve

- **Retry seguro.** Sem idempotência, repetir uma operação com efeito colateral é um risco. Com ela, a repetição vira uma ferramenta.
- **Entrega repetida.** Redes, brokers e processos que caem produzem duplicatas. O sistema deve tratá-las como normais.
- **Efeito único.** A operação deve produzir o efeito uma vez, mesmo que a resposta ao cliente seja entregue várias vezes.

## Sem o conceito e com o conceito

Sem a chave, cada tentativa é uma intenção nova para a API:

```java
@PostMapping("/pagamentos")
public Cobranca cobrar(@RequestBody Pedido pedido) {
    return provedor.cobrar(pedido.getValor());   // repetir o POST cobra de novo
}
```

Com a chave, o servidor lembra o que já fez para aquela intenção:

```java
@PostMapping("/pagamentos")
public ResponseEntity<Cobranca> cobrar(@RequestHeader("Idempotency-Key") String chave,
                                       @RequestBody Pedido pedido) {
    return registroChaves.executarUma(chave, hash(pedido), () ->
        ResponseEntity.ok(provedor.cobrar(pedido.getValor())));   // repetir devolve o resultado guardado
}
```

O cliente envia a mesma `Idempotency-Key` em cada tentativa. A primeira cobra; as seguintes devolvem o resultado da primeira. O método `executarUma` é o registro de chaves descrito a seguir.

## Chave de idempotência

A chave é um identificador gerado pelo cliente para uma intenção, por exemplo um UUID criado no momento em que a cobrança é decidida. Três regras definem seu uso:

- **Escopo.** A chave vale para um par cliente e operação. A mesma string enviada para outro endpoint ou por outro cliente não colide.
- **Estabilidade.** Todas as tentativas de uma mesma intenção reutilizam a chave. Gerar uma chave nova a cada retry anula a proteção.
- **Retenção.** A API guarda o resultado por um período. No exemplo, hipótese de 24 horas. Depois disso, uma repetição com a mesma chave é tratada como intenção nova.

Além da chave, a API guarda um hash do payload. Se a mesma chave voltar com outro valor, a resposta correta é um erro explícito, como `422`. Devolver o resultado antigo para um pedido diferente seria um erro silencioso.

## Requisições concorrentes

Dois retries podem chegar ao mesmo tempo, antes que a primeira tentativa termine. A solução usa uma restrição de unicidade na tabela de chaves: quem consegue inserir a chave executa a operação, e as outras esperam, consultam o estado ou recebem o resultado já registrado.

```
def cobrar(chave, payload):
    registro, criado = chaves.inserir_se_nao_existe(chave, hash(payload), status='processando')
    if not criado:
        if registro.hash != hash(payload): return erro(422)
        if registro.status == 'processando': return erro(409, retry_apos=1)
        return registro.resposta
    cobranca = provedor.cobrar(payload, idempotency_key=chave)
    registro.concluir(resposta=cobranca)
    return cobranca
```

O trecho mostra a ordem das decisões. Ele não deve ser copiado para produção: manter uma transação aberta durante uma chamada lenta ao provedor prende recursos do banco. O padrão de produção usa um estado intermediário, gravado antes da chamada, e um processo de recuperação que conclui os registros pendentes.

## Falhas depois do efeito externo

Se o processo cai depois que o provedor cobrou e antes de gravar `concluído`, o registro fica em `processando` indefinidamente. A recuperação faz três coisas: consulta o provedor pela mesma chave, conclui o registro com a resposta real e só então libera o resultado ao cliente.

Quando o provedor oferece idempotência própria, a mesma chave deve ser enviada a ele. Quando não oferece, a equipe precisa de reconciliação periódica: comparar as cobranças pendentes com o extrato do provedor e resolver as divergências.

## Mensagens repetidas: deduplicação e Inbox

Filas e brokers costumam entregar cada mensagem pelo menos uma vez. O consumidor precisa tratar repetições como normais. A técnica equivalente à chave é a **deduplicação** pelo identificador da mensagem, implementada com uma tabela de mensagens processadas, chamada **Transactional Inbox**:

```
BEGIN;
INSERT INTO inbox (id) VALUES ('evt-42');          -- falha se evt-42 já foi processado
UPDATE pedidos SET status = 'PAGO' WHERE id = 42;
COMMIT;
```

Se a inserção falha por chave duplicada, a transação inteira é desfeita e o efeito não se repete. O registro do ID e o efeito de negócio precisam estar na mesma transação; senão um crash entre os dois passos reintroduz a duplicidade ou perde o efeito.

Essa é a metade consumidora do problema. A metade produtora, que garante que cada evento seja publicado e tenha um ID estável, é a Transactional Outbox.

## Limites e custos

- A chave não corrige uma regra de negócio errada. Ela garante que a mesma intenção não seja aplicada duas vezes.
- Uma chave reutilizada com payload diferente deve ser recusada, não tratada como retry.
- Retenção curta demais deixa retries tardios sem proteção; retenção longa demais enche a tabela de chaves. Defina a política com base no maior atraso possível de um retry.
- Efeitos externos sem idempotência própria exigem reconciliação, e a janela de inconsistência precisa ser aceita pelo negócio.
- Cada chave ocupa armazenamento e consulta. Indexe a coluna da chave e limpe os registros expirados.

Artigo: Amazon Builders’ Library, retries seguros com APIs idempotentes | https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/
