## O caso concreto

A equipe de pagamentos acredita que o serviço tolera a lentidão do banco de fraude, porque tem timeouts configurados. Um dia, o banco fica lento por vinte minutos e o checkout para inteiro. O timeout existia, mas estava em 30 segundos, longo demais para o prazo do usuário, e o pool de threads esgotou antes de qualquer timeout disparar. Ninguém havia testado a dependência lenta, só a dependência fora do ar.

## O problema que os testes de resiliência resolvem

Sistemas distribuídos falham de formas que não aparecem em testes unitários nem em funcionamento normal: latência, perda parcial de pacotes, instâncias reiniciando, zonas inteiras fora do ar. A única forma de saber como o sistema se comporta é provocar essas falhas de maneira controlada e medir.

Testes de resiliência respondem a três perguntas: o sistema contém a falha? Ele se recupera depois? Quanto tempo leva? Sem medição, a resposta é uma suposição.

## Tipos de teste

Cada tipo responde a uma pergunta diferente:

- **Teste de carga.** Verifica o comportamento sob a carga esperada no pico. Responde se o sistema aguenta o uso normal com folga.
- **Teste de estresse.** Aumenta a carga além do pico até o sistema falhar. Responde onde está o limite e como ele quebra: degrada com elegância ou derruba tudo.
- **Teste de falha (fault injection).** Introduz uma falha específica: latência, erro, queda de conexão. Responde como o sistema reage àquela falha.
- **Teste de recuperação.** Remove a falha e mede o tempo até o indicador voltar ao normal.

Os quatro se combinam. O mais valioso para resiliência costuma ser o de falha com medição de recuperação.

## Chaos engineering

Chaos engineering é a disciplina de experimentar sobre o sistema em produção ou em um ambiente parecido, com hipótese, escopo limitado e critério de parada. Os princípios, descritos em principlesofchaos.org, pedem que o experimento seja baseado em um comportamento do estado estacionário, que as variáveis do mundo real sejam refletidas, que o raio de impacto seja mínimo e que o experimento possa ser interrompido.

O objetivo não é quebrar por quebrar. É descobrir a diferença entre o que a equipe acredita sobre o sistema e o que ele realmente faz.

## Ficha do experimento

Um experimento bem definido tem uma ficha. Sem ela, o resultado não é reproduzível nem comparável:

| Campo | Exemplo |
| --- | --- |
| Hipótese | Ao retirar a latência extra da dependência, o p95 do checkout volta ao limite de 300 ms em até um minuto |
| Métrica | p95 de `/checkout`, por janela de 10 segundos |
| Carga | 200 requisições por segundo, constante, nos dois testes |
| Escopo | Dependência de fraude, em 10% das instâncias |
| Duração | Linha de base de 5 minutos, falha de 5 minutos, recuperação de 5 minutos |
| Critério de parada | Taxa de erro acima de 2% por 1 minuto |
| Resultado | O p95 voltou ao limite em 58 segundos; hipótese confirmada nessa carga |

A hipótese precisa ser falsificável. "O sistema é resiliente" não é hipótese. "O p95 volta ao limite em um minuto" é, porque um número pode confirmá-la ou refutá-la.

## Linha de base e intervenção

O experimento tem três fases. Primeiro, meça a linha de base: o comportamento do sistema sem falha, sob a mesma carga do teste. Depois, marque o início da intervenção e aplique a falha. Por fim, retire a falha e acompanhe a recuperação até o indicador voltar ao limite definido.

Sem linha de base, não há como saber se o p95 de 400 ms durante a falha é grave. Se o normal já é 380 ms, a falha quase não afetou o serviço. Sem marcar o fim da intervenção, não há como medir o tempo de recuperação.

## Sem o conceito e com o conceito: dependência lenta

Injete 800 ms de latência na dependência de fraude. Compare dois comportamentos:

```java
// sem timeout adequado: a thread espera a dependência por 30 s
Resultado r = fraudeClient.verificar(pedido);

// com timeout compatível com o prazo do usuário
Resultado r = fraudeClient.verificar(pedido, Duration.ofMillis(300))
    .orElse(Resultado.revisaoManual(pedido));
```

No primeiro caso, cada requisição ocupa uma thread por 30 segundos. Com 200 requisições por segundo, o pool de threads de 100 se esgota em meio segundo, e o checkout para inteiro. No segundo, a requisição falha em 300 ms e libera a thread. O teste mostra a diferença sem precisar de um incidente real.

Esse experimento também mostra por que timeouts precisam caber no prazo do usuário, como discutido na página de Retry.

## Injeção de falhas

Ferramentas como o Toxiproxy ficam entre o serviço e a dependência e injetam falhas: latência, queda de conexão, largura de banda limitada. A aplicação não muda; o proxy simula o problema de rede.

```
toxiproxy-cli toxic add -t latency -a latency=800 pagamento-fraude
```

O comando adiciona 800 ms de latência ao proxy `pagamento-fraude`. Para remover a falha, delete o toxic. A simplicidade é o ponto: o experimento pode ser repetido por qualquer pessoa da equipe, com o mesmo resultado.

## Objetivos de recuperação: RTO e RPO

Dois objetivos definem o que a recuperação precisa garantir:

- **RTO (Recovery Time Objective).** Quanto tempo o serviço pode ficar indisponível antes de voltar. Mede a espera.
- **RPO (Recovery Point Objective).** Quantos dados podem ser perdidos, medido em tempo. Um RPO de 5 minutos significa que, na pior hipótese, os últimos 5 minutos de escritas se perdem.

Tolerância a falhas é a capacidade de continuar operando com componentes quebrados. Alta disponibilidade é a redundância que mantém o serviço no ar. Recuperação de desastres é o plano para voltar depois de uma perda grande, com backups e procedimento de restauração.

Um ponto único de falha (SPOF) é um componente cuja falha derruba o sistema. O teste de falha costuma revelar SPOFs que a arquitetura documentada não mostra.

## Redundância: Multi-AZ e Multi-Region

Redundância tem escalas diferentes:

- **Multi-AZ.** Réplicas em zonas de disponibilidade diferentes dentro da mesma região. Protege contra a falha de um data center, com latência baixa entre as zonas.
- **Multi-Region.** Réplicas em regiões geográficas diferentes. Protege contra a falha de uma região inteira, com custo de latência e de consistência, como discutido na página de Modelos de consistência.

Um teste de falha de zona e um teste de dependência lenta pedem objetivos de recuperação diferentes. A falha de zona exige failover, com RTO medido em minutos e RPO definido pela replicação. A dependência lenta pede timeout e degradação, com RTO de segundos.

## O que o teste permite concluir

Um experimento responde para as condições que testou. Se o teste foi feito a 200 requisições por segundo, não se conclui nada sobre 2.000. Se a falha durou cinco minutos, não se conclui nada sobre uma falha de uma hora.

Registre carga, falha, duração e critérios para que outra pessoa consiga repetir o teste. Um resultado que não pode ser repetido é uma anedota.

## Como começar sem risco

Comece com um raio de impacto pequeno: uma fração das instâncias, em horário de pouca carga, com um botão de parada preparado e alguém observando as métricas. Aumente o escopo só quando o comportamento for previsível. Documente cada experimento e transforme as descobertas em correções, testes automatizados ou alarmes.

Artigo: Princípios de Chaos Engineering | https://principlesofchaos.org/
