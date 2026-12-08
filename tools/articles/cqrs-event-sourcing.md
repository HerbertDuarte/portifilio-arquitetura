## O caso concreto

Um e-commerce tem uma tela de administração que lista pedidos com filtros, totais agregados e status de pagamento. A consulta junta cinco tabelas e leva 4 segundos com um milhão de pedidos. Ao mesmo tempo, o fluxo de criação e pagamento de pedidos precisa de transações rápidas e regras de validação. Os dois usos disputam o mesmo modelo de dados, e nenhum dos dois é atendido bem.

## O problema que CQRS resolve

Um modelo de dados desenhado para escrever com regras de negócio raramente serve bem para ler em telas com filtros e agregações. Na tabela normalizada, cada leitura faz junções caras. Desnormalizar para ler complica as escritas, porque cada mudança precisa atualizar várias linhas em sincronia.

**CQRS** (Command Query Responsibility Segregation) separa o modelo de escrita do de leitura. O modelo de escrita valida comandos e grava fatos. O de leitura é uma projeção, desenhada para as consultas da tela, alimentada pelas mudanças do modelo de escrita.

## Sem o conceito

```java
public PedidoDetalhe listar(FiltroPedido filtro) {
    return jdbc.query("""
        SELECT p.id, c.nome, SUM(i.preco * i.qtd), pg.status
        FROM pedidos p JOIN clientes c ON c.id = p.cliente_id
        JOIN itens i ON i.pedido_id = p.id
        JOIN pagamentos pg ON pg.pedido_id = p.id
        WHERE p.status = ? GROUP BY p.id, c.nome, pg.status""", filtro.status());
    // a mesma tabela que recebe escritas transacionais é agregada a cada tela
}
```

## Com o conceito

```java
// Lado da escrita: valida e grava o fato
public void pagar(PedidoId id, Pagamento pagamento) {
    Pedido pedido = pedidos.carregar(id);
    pedido.pagar(pagamento);                 // regra de negócio
    pedidos.salvar(pedido);                  // grava o evento PagamentoAprovado
}

// Lado da leitura: a projeção já tem a resposta pronta
public List<LinhaPainel> listar(FiltroPedido filtro) {
    return painelRepository.buscar(filtro);  // tabela desnormalizada, sem junções
}
```

A projeção `painel_pedidos` é atualizada a partir dos eventos. A tela lê uma tabela pronta, e a escrita não paga o custo da consulta.

## Event Sourcing: o estado vem dos eventos

Event Sourcing guarda cada mudança como um evento imutável. O estado atual do pedido é o resultado de aplicar todos os seus eventos em ordem:

```
PedidoCriado(42, cliente=7, itens=[...])
PagamentoAprovado(42, valor=120.00)
PedidoEnviado(42, transportadora="X")
```

Nenhuma linha é sobrescrita. O histórico responde a perguntas que um estado atual não responde: quando o pagamento foi aprovado, quantas vezes o pedido mudou de status, quem fez cada alteração.

Em um sistema com tabela de estado comum, a mesma pergunta exige um log de auditoria separado, que pode divergir do estado. Com event sourcing, o histórico é a fonte da verdade e o estado é derivado dele.

## As duas decisões são independentes

CQRS e event sourcing resolvem problemas diferentes e não dependem um do outro:

- CQRS funciona com um banco relacional comum: a projeção é uma tabela atualizada por triggers ou por um processo de sincronização.
- Event sourcing funciona sem CQRS: o estado é calculado a partir dos eventos a cada leitura, o que é lento para muitos eventos e costuma exigir snapshots.

Combinadas, elas se reforçam: o histórico de eventos alimenta as projeções de leitura, e as projeções podem ser reconstruídas do zero quando a estrutura de consulta muda.

## Versões e ordem

Cada agregado (o pedido 42, por exemplo) tem uma sequência de versões. A ordem é garantida dentro do agregado, não entre agregados diferentes. A gravação usa controle otimista: o append informa a versão esperada e falha se outra escrita chegou antes.

```java
// falha se a versão atual do pedido-42 não for 3
eventos.append("pedido-42", 3, List.of(new PagamentoAprovado(42, 120.00)));
```

Quando dois comandos tentam gravar o mesmo agregado ao mesmo tempo, o segundo recebe um conflito de versão. A aplicação relê o agregado, revalida a regra e tenta de novo, o mesmo padrão do controle otimista de concorrência.

Eventos também evoluem. Um evento `PagamentoAprovado` da versão 1 pode não ter o campo `meio`, que a versão 2 acrescenta. Versione o tipo do evento e converta os antigos na leitura, com um conversor ou upcaster. Reescrever o histórico para o formato novo é uma operação de alto risco, e raramente é necessária.

## Projeções e replay

Uma projeção é uma leitura derivada dos eventos. Para cada projeção, o sistema guarda um **checkpoint**: até qual posição do histórico já foi processado. Isso permite retomar depois de uma falha sem reprocessar tudo.

Para reconstruir uma projeção:

1. Crie a projeção nova em uma tabela separada.
2. Reaplique os eventos desde o início ou a partir de um checkpoint.
3. Acompanhe o atraso em relação ao último evento.
4. Troque a leitura para a projeção nova quando ela estiver atualizada.

O replay não deve repetir efeitos externos. Reprocessar `PagamentoAprovado` ao reconstruir a projeção não pode disparar outra cobrança nem outro e-mail. Os handlers de efeitos externos precisam ser desligados no modo de replay, e os de projeção rodam normalmente.

## Consistência e leitura atrasada

A projeção é eventualmente consistente. Um cliente que acabou de pagar pode ver o pedido ainda como pendente por alguns instantes. A solução é a mesma da página de Modelos de consistência: leitura após escrita, ou a tela mostra o estado do comando até a projeção alcançar o evento.

## Custos

- Mais componentes para operar: o modelo de escrita, o histórico, as projeções e o processo de sincronização.
- Leituras eventualmente atrasadas, que precisam ser explicadas na interface.
- Esquemas de evento a versionar com disciplina, para que o histórico antigo continue legível por anos.
- Reconstruções custam tempo e recursos proporcionais ao tamanho do histórico.

Avalie se os benefícios justificam esses custos. Auditoria completa, reconstrução de projeções e escala de leitura independente são bons motivos. Um CRUD simples não precisa de nada disso.

## Conciliação

Compare periodicamente a projeção com o histórico de eventos. Uma projeção que diverge do histórico indica um bug no processamento ou um checkpoint mal avançado. Uma consulta de conferência, que recalcula os totais a partir dos eventos e compara com a tabela, detecta o problema antes de o cliente reclamar.

Artigo: Microsoft Learn, padrão CQRS | https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs
Artigo: Microsoft Learn, padrão Event Sourcing | https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing
