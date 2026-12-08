## O caso concreto

Um cliente atualiza o endereço de entrega. A escrita vai para o líder, que confirma. Logo depois, a tela de pedidos lê o endereço de uma réplica e mostra o antigo, porque a replicação ainda não chegou. O cliente acha que a alteração foi perdida e a refaz. Nada se perdeu: a réplica apenas não tinha recebido a escrita.

## O problema que os modelos de consistência resolvem

Quando um dado existe em várias cópias, leitores e escritores podem ver versões diferentes ao mesmo tempo. O modelo de consistência é o contrato que descreve quais versões um leitor pode ver. Sem esse contrato, cada equipe assume uma garantia diferente e os bugs aparecem só em produção.

Há duas perguntas a responder para cada dado: quão atual a leitura precisa ser, e o que o sistema faz quando não consegue garantir essa atualidade.

## Linearizabilidade e consistência forte

Linearizabilidade é a garantia mais forte para um objeto isolado. Cada operação parece acontecer em um instante único entre seu início e seu fim, e esses instantes respeitam a ordem real. Se uma escrita terminou antes de uma leitura começar, a leitura vê a escrita.

Consistência forte, no sentido usado na prática, é a combinação de linearizabilidade com replicação síncrona: a escrita só é confirmada quando as réplicas necessárias já a têm. O custo é latência e disponibilidade, porque a escrita depende de confirmações de outros nós.

## Consistência eventual

Na consistência eventual, se as escritas param, as réplicas convergem para o mesmo valor depois de um tempo. Durante a convergência, leituras diferentes podem devolver valores diferentes. É a garantia mais fraca que ainda merece o nome de consistência, e é suficiente para dados como contagem de curtidas ou lista de recomendações.

## Garantias de sessão

Entre a linearizabilidade e a eventual há garantias que valem para uma sessão de um cliente:

- **Leitura após escrita.** Depois de escrever, o cliente lê a própria escrita ou um valor mais novo.
- **Leituras monotônicas.** Depois de ver uma versão, o cliente nunca mais vê uma versão anterior.
- **Consistência de prefixo.** Se uma sequência de escritas foi vista em ordem, nenhuma leitura mostra uma escrita sem as anteriores.

Essas garantias resolvem a maior parte dos problemas de tela. O caso do endereço é leitura após escrita: basta que a sessão leia do líder ou espere a réplica alcançar a versão escrita.

## Sem o conceito

```java
enderecos.atualizar(clienteId, novoEndereco);        // escreve no líder
Endereco atual = replicaLeitura.buscar(clienteId);   // lê de uma réplica atrasada
// mostra o endereço antigo
```

## Com o conceito: leitura após escrita

```java
long versao = enderecos.atualizarRetornandoVersao(clienteId, novoEndereco); // ex.: versão 17
Endereco atual = replicaLeitura.buscarAtePelo(clienteId, versao, Duration.ofMillis(500));
// se a réplica não chegou à versão 17 em 500 ms, lê do líder ou responde "processando"
```

A escrita devolve uma posição (versão ou token de sessão), e a leitura só é aceita quando a réplica alcança essa posição. Alternativa mais simples: ler do líder durante uma janela após a escrita.

## CAP e PACELC

O teorema CAP descreve uma escolha que aparece durante uma **partição** de rede, quando nós não conseguem se falar. Nesse momento, um sistema escolhe entre:

- **Consistência:** recusar operações que não podem ser confirmadas com a garantia prometida;
- **Disponibilidade:** responder com dados possivelmente antigos.

CAP não diz nada sobre o funcionamento normal. Por isso existe PACELC: em caso de partição (P), escolha entre disponibilidade (A) e consistência (C); senão (E), escolha entre latência (L) e consistência (C). A segunda parte é o trade-off do dia a dia: uma leitura consistente costuma ser mais lenta.

## Replicação síncrona e assíncrona

Em replicação com líder, o líder recebe as escritas e envia o registro de mudanças às réplicas:

- **Síncrona.** O líder só confirma a escrita depois que pelo menos uma réplica a gravou. Nenhum dado confirmado se perde com a queda do líder, mas a escrita é mais lenta e uma réplica lenta bloqueia todas.
- **Assíncrona.** O líder confirma sem esperar. É rápida, mas pode perder escritas confirmadas se o líder cair antes de replicá-las.

## Quóruns

Em replicação sem líder fixo, uma escrita é confirmada quando W de N réplicas a recebem, e uma leitura consulta R réplicas. Se W + R > N, toda leitura cruza ao menos uma réplica que tem a escrita mais recente. Com N = 3, W = 2 e R = 2, isso vale.

Quórum não é linearizabilidade por si só. Concorrência, falhas e relógios podem ainda produzir leituras fora de ordem. O quórum dá uma sobreposição, e o restante da garantia precisa de mecanismos adicionais.

Hipótese do exemplo: atraso típico de replicação de 200 ms. Uma leitura 50 ms depois de uma escrita pode ver o valor antigo em qualquer réplica que ainda não recebeu a escrita.

## Consenso, Raft e Paxos

Consenso é o problema de fazer um grupo de nós concordar com um único valor, mesmo com falhas. É a base para eleger um líder de forma segura e manter um log replicado. Raft e Paxos são algoritmos de consenso. Raft é mais fácil de explicar e é usado por etcd e Consul; Paxos é mais antigo e é a base de vários sistemas internos de grandes empresas.

Para o restante desta página, o ponto importante é que consenso resolve a escolha de líder e a ordem das escritas, e por isso evita split brain.

## Split brain

Split brain acontece quando uma partição faz dois nós acreditarem que são o líder. Ambos aceitam escritas, e os dados divergem. A defesa padrão é exigir **maioria**: um líder só age se alcança mais da metade dos nós. Em um cluster de cinco nós partido em dois grupos, de dois e de três nós, só o grupo de três tem maioria. Ele pode eleger líder e aceitar escritas; o grupo de dois recusa as duas coisas até a rede voltar.

## Decidir por caso

| Dado | Garantia sugerida | Motivo |
| --- | --- | --- |
| Saldo para aprovar uma compra | Leitura após escrita ou leitura no líder | Um valor antigo causa decisão errada |
| Lista de recomendações | Eventual | Um valor antigo não muda a decisão do usuário |
| Estado de um pedido exibido ao cliente | Sessão, com leituras monotônicas | O cliente não deve ver o pedido voltar a um estado anterior |

Garantias mais fortes custam latência e disponibilidade. A escolha é de produto: pergunte qual decisão o dado alimenta e o que acontece se essa decisão for tomada com um valor antigo.

## Limites

- Consistência forte em todos os dados é cara. Aplique-a onde o dado sustenta uma decisão irreversível.
- Garantias de sessão não protegem leituras de outros clientes. Um cliente pode ver um valor antigo que outro acabou de alterar.
- Teste o comportamento sob partição, não só em funcionamento normal. A maioria dos problemas aparece nesse cenário.

Artigo: Azure Cosmos DB, níveis de consistência | https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels
