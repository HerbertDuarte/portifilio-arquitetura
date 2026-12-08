## O caso concreto

Uma API pública de consulta de CEP recebe uma integração que dispara 5.000 requisições em um segundo, por um erro de laço infinito. A capacidade da API é de 500 requisições por segundo. Sem limite, as 4.500 excedentes saturam os servidores e degradam o serviço para todos os clientes, inclusive os que se comportam bem.

## O problema que o rate limiting resolve

Um recurso compartilhado tem capacidade finita. Sem controle na entrada, um cliente que exagera consome a capacidade de todos. O rate limiting define quanto cada identidade pode consumir em um intervalo e rejeita, ou adia, o excedente antes que ele chegue ao serviço.

Os objetivos típicos são três:

- **Proteger a capacidade total** contra picos e falhas de clientes.
- **Garantir justiça** entre clientes, para que um não consuma a cota de outro.
- **Dar um sinal claro** ao cliente, para que ele reduza o ritmo sem adivinhar.

## Sem o conceito

```java
@GetMapping("/cep/{cep}")
public Endereco consultar(@PathVariable String cep) {
    return cepService.buscar(cep);   // aceita tudo, até o servidor saturar
}
```

## Com o conceito

```java
@GetMapping("/cep/{cep}")
public ResponseEntity<?> consultar(@PathVariable String cep, @RequestHeader("X-Api-Key") String chave) {
    if (!limitador.permitir(chave)) {
        return ResponseEntity.status(429)
            .header("Retry-After", "1")
            .body(Map.of("erro", "limite de requisições excedido"));
    }
    return ResponseEntity.ok(cepService.buscar(cep));
}
```

O limitador responde com `429 Too Many Requests` e informa, por `Retry-After`, quando tentar de novo. O cliente que faz laço infinito recebe a recusa imediata e o serviço não gasta recursos com ela.

## Token bucket

O token bucket é o algoritmo mais usado. Um balde tem capacidade para um número máximo de tokens e recebe tokens a uma taxa constante. Cada requisição consome um token; sem token, a requisição é rejeitada.

Com capacidade de três tokens e reposição de um token por segundo, uma rajada de seis requisições em um instante tem o seguinte resultado: as três primeiras passam, e as três seguintes recebem 429. Um segundo depois, chega um token, e a próxima requisição passa.

```java
class TokenBucket {
    private final long capacidade;
    private final double taxaPorSegundo;
    private double tokens;
    private long ultimaRecarga;

    synchronized boolean permitir() {
        long agora = System.nanoTime();
        tokens = Math.min(capacidade,
            tokens + (agora - ultimaRecarga) / 1e9 * taxaPorSegundo);
        ultimaRecarga = agora;
        if (tokens >= 1) { tokens -= 1; return true; }
        return false;
    }
}
```

A capacidade define a rajada tolerada. A taxa define a média de longo prazo. São dois números independentes: um balde grande com reposição lenta aceita picos e limita a média.

## Leaky bucket

O leaky bucket funciona como um balde com furo: as requisições entram em uma fila de capacidade limitada e saem a uma taxa constante. Se a fila enche, o excedente é descartado.

A diferença prática é a saída. O token bucket deixa passar rajadas até a capacidade, e a saída é irregular. O leaky bucket suaviza o tráfego, e a saída é constante, o que é útil para proteger uma dependência que não aceita picos.

| Aspecto | Token bucket | Leaky bucket |
| --- | --- | --- |
| Rajadas | Permite até a capacidade | Não permite; a fila absorve a diferença |
| Saída | Irregular, dentro da capacidade | Constante, na taxa de vazamento |
| Excedente | Recebe 429 imediatamente | Espera na fila ou é descartado quando ela enche |
| Uso típico | Cota na entrada de uma API | Suavizar o envio a uma dependência |

Os dois algoritmos são variações do mesmo problema. Em entradas de API, o token bucket costuma ser o mais natural; para cadência de saída, o leaky bucket.

## Janela fixa e janela deslizante

Duas alternativas mais simples aparecem com frequência:

- **Janela fixa.** Conta requisições em intervalos fixos, por exemplo por minuto. Problema: 100 requisições no fim de um minuto e 100 no início do seguinte passam, 200 em poucos segundos, mesmo com limite de 100 por minuto.
- **Janela deslizante.** Conta as requisições dos últimos 60 segundos, a cada instante. Corrige o problema da fronteira, ao custo de guardar mais dados.

## Cotas por identidade e coordenação

Escolha o escopo da cota: por chave de API, por tenant, por rota ou pelo cliente inteiro. Cotas por identidade tornam o limite justo entre clientes; cotas globais protegem a capacidade total. Muitas APIs combinam os dois.

Em várias instâncias do serviço, há duas opções:

- **Baldes locais.** Cada instância mantém seu balde. É rápido, mas cada uma recebe apenas uma fração da cota. Se o balanceador espalha o cliente em três instâncias, o limite efetivo pode triplicar.
- **Armazenamento central.** Um Redis, por exemplo, guarda o estado dos baldes. Coordena a cota com precisão, com latência extra e um ponto de falha.

Defina o comportamento quando o armazenamento central falha. Liberar o tráfego (fail open) mantém o serviço disponível, mas sem proteção. Bloquear (fail closed) protege a capacidade, mas derruba o serviço por causa do limitador. A escolha depende de qual dos dois riscos é maior para o negócio.

## Como o cliente deve reagir

O 429 com `Retry-After` é a instrução. O cliente deve esperar o tempo indicado e, se não houver indicação, aplicar backoff com jitter, como na página de Retry. Sem jitter, todos os clientes bloqueados voltam no mesmo instante, e o limite é atingido de novo.

## Limites da técnica

Limitar a entrada reduz a carga, mas não resolve uma fila interna que satura por causa de um consumidor lento. Nesse caso, o problema é de backpressure: é preciso reduzir a produção de trabalho, não apenas a admissão. A página de Backpressure trata desse caso.

Hipótese do exemplo: a capacidade do serviço é de 500 requisições por segundo, e a cota por cliente é de 50 por segundo com rajada de 100. Nessa configuração, um cliente pode consumir a rajada inteira, mas nunca mais de 50 por segundo em média.

Artigo: Guia da Microsoft sobre throttling | https://learn.microsoft.com/en-us/azure/well-architected/design-guides/throttling
