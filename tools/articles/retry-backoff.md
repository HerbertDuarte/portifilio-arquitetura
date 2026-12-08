## O caso concreto

Uma API de pagamentos fica indisponível por três segundos. Três clientes recebem `503` no mesmo instante. Se cada um repetir imediatamente, a API recebe três requisições no primeiro segundo de recuperação, mas também as tentativas de todos os outros clientes que falharam no mesmo intervalo. O que deveria ser uma recuperação suave vira um pico que derruba o serviço outra vez.

Retry é a repetição de uma operação que falhou. Bem usado, recupera falhas transitórias sem ação humana. Mal usado, multiplica a carga exatamente quando a dependência está mais frágil.

## Falhas transitórias e permanentes

A primeira decisão é se a falha merece nova tentativa. Ela depende do contrato da dependência:

- **Transitórias.** Timeouts, conexões recusadas, `503`, `429` e `500` causados por sobrecarga. Uma nova tentativa pode ter sucesso.
- **Permanentes.** `400` por validação, `404`, `401` e erros de regra de negócio. Repetir a mesma entrada produz o mesmo erro.

O `429` com cabeçalho `Retry-After` é um caso especial: a própria dependência informa quando tentar de novo, e o cliente deve respeitar essa indicação.

## O problema que o retry resolve

- **Falhas transitórias.** Um pacote perdido, um pico de carga ou uma reinicialização duram segundos. Uma nova tentativa, feita com cuidado, resolve sem intervenção humana.
- **Falhas de rede.** Conexões caem e são refeitas. Repetir a chamada é a única forma de o cliente saber o resultado sem consultar o servidor.
- **Janela de recuperação.** Um serviço que volta depois de três segundos precisa que alguém espere três segundos antes de tentar de novo.

O problema do retry é o inverso: ele pode piorar a falha. As seções seguintes tratam das regras que evitam isso.

## Sem o conceito e com o conceito

Sem política de retry, qualquer falha transitória vira erro para o usuário:

```java
public Cobranca cobrar(Pedido pedido) {
    return pagamentosClient.cobrar(pedido);   // um 503 de um segundo vira erro na tela
}
```

Uma repetição ingênua, sem espera, multiplica o problema:

```java
public Cobranca cobrar(Pedido pedido) {
    for (int i = 0; i < 3; i++) {
        try { return pagamentosClient.cobrar(pedido); }
        catch (ErroTransitorio e) { /* repete imediatamente */ }
    }
    throw new FalhaDefinitiva();   // três chamadas no mesmo instante, para a dependência já frágil
}
```

Com timeout por tentativa, backoff com jitter e prazo total, a mesma intenção ganha controle:

```java
public Cobranca cobrar(Pedido pedido, Instant prazoFim) throws InterruptedException {
    for (int tentativa = 1; tentativa <= 3; tentativa++) {
        Duration restante = Duration.between(Instant.now(), prazoFim);
        if (restante.isNegative() || restante.isZero()) throw new PrazoEsgotado();
        try {
            Duration timeout = Duration.ofMillis(250).compareTo(restante) < 0 ? Duration.ofMillis(250) : restante;
            return pagamentosClient.cobrar(pedido, timeout);
        } catch (ErroTransitorio e) {
            long teto = Math.min(200, 100L * (1L << (tentativa - 1)));
            long espera = ThreadLocalRandom.current().nextLong(teto + 1);   // full jitter
            if (espera >= Duration.between(Instant.now(), prazoFim).toMillis()) throw e;
            Thread.sleep(espera);
        }
    }
    throw new FalhaDefinitiva();
}
```

O exemplo só repete erros transitórios, respeita o prazo, espera um tempo aleatório e desiste quando a próxima espera não cabe no prazo. A operação precisa ser idempotente para essa repetição ser segura.

## Timeout, deadline e propagação

Um **timeout** limita quanto o cliente espera por uma tentativa. Um **deadline** (prazo total) limita quanto tempo a operação inteira pode levar, somando tentativas e esperas. Os dois são necessários:

- Sem timeout, uma tentativa pode ficar presa para sempre e nunca liberar a vaga para a próxima.
- Sem deadline, três tentativas de 250 ms com esperas de 100 ms e 200 ms já ocupam quase um segundo, e o cliente não sabe mais quando desistir.

O deadline deve ser propagado. Se o gateway concede 1.000 ms ao checkout, o serviço de estoque recebe o tempo restante, não um timeout fixo de 2 s. Assim, uma cadeia de chamadas não gasta mais tempo do que o usuário espera.

A tabela mostra o caso do exemplo, com prazo total de 1.000 ms, timeout de 250 ms e até três tentativas:

| Trecho | Tempo acumulado |
| --- | --- |
| Primeira tentativa usa todo o seu timeout | 0 a 250 ms |
| Espera de 100 ms | 250 a 350 ms |
| Segunda tentativa usa todo o seu timeout | 350 a 600 ms |
| Espera de 200 ms | 600 a 800 ms |
| Terceira tentativa cabe com até 200 ms | 800 a 1.000 ms |

Escolha o timeout a partir da distribuição de latência da dependência. Se o p99 da dependência é de 180 ms, um timeout de 250 ms cobre a maioria das respostas sem esperar demais. Timeouts muito curtos transformam respostas lentas em falhas e geram retries desnecessários.

## Backoff exponencial

Backoff aumenta a espera entre tentativas. No modelo exponencial, a espera dobra a cada repetição até um teto. Com base de 100 ms, as esperas são 100 ms, 200 ms, 400 ms e assim por diante, limitadas pelo teto.

O backoff sozinho não resolve a sincronização. Se os três clientes do início falharam juntos, eles continuam voltando juntos, só que mais tarde.

## Jitter

Jitter adiciona aleatoriedade à espera. **Full jitter** sorteia um valor entre zero e o teto calculado pelo backoff. No exemplo, sorteios de 24 ms, 96 ms e 164 ms ficam sob um teto de 200 ms, e as três tentativas chegam em instantes diferentes.

O jitter não elimina colisões: dois clientes podem sortear valores próximos. Ele reduz a probabilidade de chegadas simultâneas e espalha a carga no tempo. Por isso é um mecanismo estatístico, e sua eficácia se mede pelo histograma de chegadas, não por uma regra.

Três fenômenos aparecem sem jitter:

- **Retry storm.** Os retries de um incidente geram mais carga do que a falha original.
- **Thundering herd.** Muitos clientes acordam ao mesmo tempo, por exemplo quando um cache expira ou uma dependência volta.
- **Sincronização acidental.** Clientes com a mesma política e o mesmo início se alinham sem que ninguém perceba.

## Quem repete e quantas vezes

Retries se multiplicam entre camadas. Se o gateway tenta três vezes, o serviço tenta três vezes, e o driver do banco tenta três vezes, uma falha no banco gera até 27 chamadas. Por isso, a política deve viver em uma camada só, ou um **orçamento de retry** deve limitar a fração de requisições que podem ser repetidas, por exemplo 10% do tráfego em uma janela.

SDKs, proxies e bibliotecas de cliente costumam repetir por conta própria. Antes de configurar retry na aplicação, verifique o que a biblioteca já faz.

## Retry só com idempotência

Repetir uma operação com efeito colateral só é seguro se ela for idempotente. Um `POST /pagamentos` sem chave, repetido após timeout, pode cobrar duas vezes. Um retry seguro depende de idempotência, como na página de Idempotência.

## Como aplicar

```
def chamar(req, prazo_fim):
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        restante = prazo_fim - agora()
        if restante <= 0: raise PrazoEsgotado()
        try:
            return dependencia.chamar(req, timeout=min(TIMEOUT, restante))
        except ErroTransitorio:
            if tentativa == MAX_TENTATIVAS or not seguro_repetir(req): raise
            espera = jitter(min(TETO, BASE * 2 ** (tentativa - 1)))
            if espera >= prazo_fim - agora(): raise
            dormir(espera)
```

Em bibliotecas Java, como o Resilience4j, a mesma política se expressa com `maxAttempts`, um intervalo exponencial e a lista de exceções que contam como transitórias. O essencial não muda: a biblioteca não sabe se a operação é segura, essa decisão é da aplicação.

## Limites e sinais de produção

Repetir não cura uma dependência que está fora do ar. Quando a falha persiste, combine retry com um Circuit Breaker, que para de chamar a dependência enquanto ela não se recupera.

Acompanhe quatro números: tentativas por requisição, fração de sucessos obtidos após retry, latência final observada pelo cliente e a proporção de requisições que consumiram o orçamento de retry. Se as tentativas dobram enquanto o sucesso não aumenta, a política está gerando carga sem benefício.

Artigo: AWS Well-Architected, retries com limite | https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html
Artigo: Timeouts, retries e backoff com jitter | https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
