## O caso concreto

Um serviço processa faturas com vários workers. Só um deve gerar a fatura do cliente 9 por vez, porque duas gerações simultâneas duplicam a cobrança. O worker A adquire o lock, começa o trabalho e sofre uma pausa longa por coleta de lixo. Enquanto A está parado, o lock expira e o worker B o adquire, gera a fatura e termina. Quando A volta, acredita que ainda tem o lock e grava a fatura dele também.

## O problema que o lock distribuído resolve

Um lock distribuído garante exclusão mútua entre processos em máquinas diferentes: só um processo por vez age sobre um recurso. Casos comuns são eleição de líder, processamento de um item por um único worker e gravação exclusiva em um arquivo ou registro.

Dentro de um único processo, um mutex resolve isso. Entre máquinas, o lock precisa de um serviço de coordenação e de um mecanismo de expiração, porque um processo pode morrer segurando o lock.

## Sem o conceito

```java
if (redis.setIfAbsent("lock:fatura:9", "a", Duration.ofSeconds(30))) {
    gerarFatura(9);   // se demorar mais de 30 s, outro worker também entra
    redis.delete("lock:fatura:9");
}
```

O lock expira após 30 segundos. Se o trabalho demora mais, o lock some e outro processo entra enquanto o primeiro ainda age. O `delete` no fim também pode apagar o lock de outro processo.

## Lease

O lock com expiração se chama **lease**: a posse vale até um prazo, e o detentor precisa renová-la para continuar. A renovação ajuda, mas não elimina o problema. O detentor pode ficar parado por mais tempo que o lease, por coleta de lixo, máquina virtual pausada ou rede lenta, e não percebe que perdeu a posse.

Esse é o ponto central: o detentor não consegue saber, em todos os momentos, se ainda tem o lock. Qualquer solução precisa proteger o recurso de escritas atrasadas, não apenas do lock em si.

## Fencing token

Fencing token é um número que cresce a cada aquisição do lock. O detentor envia o token junto com cada escrita, e o recurso de destino guarda o maior token já visto. Uma escrita com token menor é recusada.

```java
// no recurso de destino, de forma atômica junto da escrita
void escrever(long token, Fatura fatura) {
    if (token <= ultimoToken) throw new TokenAntigo(token);
    ultimoToken = token;
    gravar(fatura);
}
```

No caso da fatura, A adquiriu o lock com token 41, B adquiriu com token 42 e gravou. Quando A volta e tenta gravar com 41, o destino recusa, porque já viu 42.

Dois requisitos precisam valer juntos:

- **O token é monotônico.** Coordenadores como ZooKeeper (com o `zxid` das operações) e etcd (com o número de revisão) fornecem números que crescem a cada escrita de posse.
- **O destino valida o token.** Um destino que apenas confia no lock aceita a escrita antiga e o fencing não serve de nada.

## Relógios e pausas

O lease é medido em tempo, e o tempo não é o mesmo em todas as máquinas. Relógios divergem (**clock skew**), e o processo que acha que o lease ainda vale pode estar errado. Além disso, pausas de processo, por coleta de lixo ou por uma máquina virtual suspensa, são imprevisíveis e podem durar mais que qualquer lease razoável.

O resultado é que um lock baseado só em tempo não oferece exclusão mútua garantida. Ele reduz a chance de concorrência, e a segurança vem do fencing no destino. Esse argumento é o núcleo da análise de Martin Kleppmann sobre implementações como o Redlock, que é um dos pontos de discórdia da literatura.

## Alternativas

Antes de usar um lock distribuído, verifique se o recurso oferece algo melhor:

- **Constraint no banco.** Uma chave única, como `UNIQUE (cliente_id, periodo)` na tabela de faturas, impede a segunda geração sem lock externo.
- **Lock consultivo do banco.** Em PostgreSQL, `pg_advisory_lock` cobre o caso em que o recurso é o próprio banco.
- **Idempotência.** Se gerar a fatura duas vezes produz o mesmo resultado, o problema some. Veja a página de Idempotência.
- **Fila por chave.** Um consumidor por chave serializa o trabalho sem coordenação extra.

Escolha pelo recurso, não pelo mecanismo de lock. A pergunta é: o que acontece se duas escritas atrasadas chegarem ao destino?

## Como aplicar

Use o lock apenas como otimização para evitar trabalho duplicado. Para garantir correção, valide o token no recurso ou use uma constraint. Renove o lease em um intervalo bem menor que a expiração, e trate a perda de renovação como falha: o worker deve parar de agir sobre o recurso, não apenas registrar um aviso.

## Limites

- Não há lock distribuído com exclusão perfeita. O que existe é exclusão com proteção no destino.
- Locks longos aumentam a janela em que um detentor atrasado pode agir. Mantenha as seções críticas curtas.
- Testes precisam simular pausas. Injete uma pausa de processo entre a aquisição e a escrita e verifique se o destino recusa o token antigo.

Artigo: Martin Kleppmann, como fazer locking distribuído | https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html
