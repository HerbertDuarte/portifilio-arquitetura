"""Shared-clock comparisons for the topic videos."""

from dataclasses import dataclass
from itertools import chain


@dataclass(frozen=True)
class Motion:
    start: float
    end: float
    origin: int
    destination: int
    label: str = ""
    tone: str = "flow"
    offset: int = 0
    reach: float = 1


@dataclass(frozen=True)
class Flow:
    title: str
    nodes: tuple[str, str, str]
    metric: str
    readings: tuple[tuple[float, str], ...]
    motions: tuple[Motion, ...]


@dataclass(frozen=True)
class Bar:
    label: str
    left: float
    right: float
    tone: str = "flow"


@dataclass(frozen=True)
class Chart:
    title: str
    bars: tuple[Bar, ...]
    axis: tuple[str, str, str]
    metric: str
    result: str
    proportional: bool = False


@dataclass(frozen=True)
class Comparison:
    title: str
    subtitle: str
    panels: tuple[Flow | Chart, Flow | Chart]
    cover: float = 7.3
    side_by_side: bool = False


M = Motion
F = Flow
C = Comparison


def packets(times, origin, destination, *, duration=.68, tone="flow", label="", offset=0, reach=1):
    return tuple(M(t, t + duration, origin, destination, label, tone, offset, reach) for t in times)


def burst(times, positions, *, accepted):
    return tuple(
        M(t, t + .85, 0, 1, str(i % 3 + 1), "ok" if i in accepted else "warn", (i % 3 - 1) * positions, 1 if i in accepted else .83)
        for i, t in enumerate(times)
    )


RETRY_BAD = burst((.55, .55, .55, 2.6, 2.6, 2.6, 5.15, 5.15), 24, accepted={3, 6})
RETRY_GOOD = burst((.55, .55, .55, 2.6, 3.5, 4.42), 24, accepted={3, 4, 5})
BREAKER_IN = packets((.52, 1.48, 2.58, 3.52, 5.02, 6.3), 0, 1, duration=.65)
SAGA_FAILURE = (M(.42, 1.55, 0, 1, "Reserva"), M(1.8, 2.82, 0, 2, "Cobrança", offset=-27), M(2.91, 3.92, 2, 0, "Recusa", "warn", 25))
STOCK_READS = (M(.6, 1.5, 1, 0, "1 un.", offset=-18), M(.6, 1.5, 1, 2, "1 un.", offset=-18))
SAME_EDGE = ("Clientes", "API", "Atendidas")
OTEL_SIGNALS = ((.65, "Traces", "flow", -25), (1.05, "Métricas", "ok", 0), (1.46, "Logs", "trace", 25))


SCENES = {
    "retry-jitter": C("Retry com backoff", "O mesmo grupo de clientes tenta de novo.", (
        F("Sem jitter", SAME_EDGE, "Atendidas na janela", ((0,"0 / 3"),(4.12,"1 / 3"),(6.67,"2 / 3")), RETRY_BAD + packets((3.45, 6),1,2,tone="ok")),
        F("Com jitter", SAME_EDGE, "Atendidas na janela", ((0,"0 / 3"),(4.12,"1 / 3"),(5.02,"2 / 3"),(5.94,"3 / 3")), RETRY_GOOD + packets((3.45, 4.35, 5.27),1,2,tone="ok")),
    ), 5.4),
    "circuit-maquina-estados": C("Circuit Breaker", "A dependência recebe o mesmo pico de falhas.", (
        F("Sem circuito", ("Clientes","API","Dependência"), "Chamadas à dependência", ((0,"0"),(1.82,"1"),(2.78,"2"),(3.88,"3"),(4.82,"4"),(6.32,"5"),(7.6,"6")), BREAKER_IN + packets((1.17,2.13,3.23,4.17),1,2,tone="warn",label="503") + packets((5.67,6.95),1,2,tone="ok")),
        F("Com circuito", ("Clientes","Circuito","Dependência"), "Chamadas à dependência", ((0,"0"),(1.82,"1"),(2.78,"2"),(6.32,"3"),(7.6,"4")), BREAKER_IN + packets((1.17,2.13),1,2,tone="warn",label="503") + packets((3.23,4.17),1,0,tone="warn",label="Aberto",offset=25) + (M(5.67,6.32,1,2,"Teste","ok"), M(6.95,7.6,1,2,"","ok"))),
    ), 4.47, side_by_side=True),
    "saga-por-que": C("Saga Pattern", "O pagamento falha depois da reserva de estoque.", (
        F("Sem compensação", ("Pedidos","Estoque","Pagamento"), "Reservas pendentes", ((0,"0"),(1.55,"1")), SAGA_FAILURE),
        F("Com compensação", ("Pedidos","Estoque","Pagamento"), "Reservas pendentes", ((0,"0"),(1.55,"1"),(6.38,"0")), SAGA_FAILURE + (M(4.9,6.38,0,1,"Libera","ok"), M(6.42,7.19,1,0,"Confirmado","ok",25))),
    ), 6.74, side_by_side=True),
    "outbox-dual-write": C("Transactional Outbox", "O processo cai logo depois de gravar o pedido.", (
        F("Gravação e envio separados", ("Pedidos","Banco","Broker"), "Eventos publicados", ((0,"0"),), (M(.6,1.68,0,1,"Pedido #42"), M(2.2,3.35,1,2,"Interrompido","warn",0,.51))),
        F("Pedido e evento no mesmo commit", ("Pedidos","Banco","Broker"), "Eventos publicados", ((0,"0"),(6.95,"1")), (M(.6,1.68,0,1,"Pedido + evento"), M(2.2,3.35,1,2,"Interrompido","warn",0,.51), M(5.18,6.95,1,2,"evt-42","ok"))),
    ), 7.18, side_by_side=True),
    "tracing-diagnostico-sincrono": C("Tracing distribuído", "A mesma compra demora 1,4 segundo.", (
        Chart("Só a duração externa", (Bar("Gateway",0,1), Bar("Pedidos",0,0), Bar("Banco",0,0)), ("0 ms","700 ms","1.400 ms"), "Tempo total", "1,4 s"),
        Chart("Spans ligados pelo trace", (Bar("Gateway",0,1), Bar("Pedidos",.06,.96,"trace"), Bar("Banco",.10,.957,"warn")), ("0 ms","700 ms","1.400 ms"), "Tempo no banco", "1,2 s"),
    )),
    "isolamento-ultima-unidade": C("Isolamento de transações", "Duas pessoas tentam reservar a última unidade.", (
        F("Checagem separada da escrita", ("Cliente A","Estoque","Cliente B"), "Reservas confirmadas", ((0,"0"),(4.8,"1"),(6.8,"2")), STOCK_READS + (M(3.4,4.8,0,1,"Reserva A"), M(5.1,6.8,2,1,"Reserva B","warn"))),
        F("Atualização condicional", ("Cliente A","Estoque","Cliente B"), "Reservas confirmadas", ((0,"0"),(4.8,"1")), STOCK_READS + (M(3.4,4.8,0,1,"Reserva A","ok"), M(5.1,6.8,2,1,"Reserva B"), M(6.82,7.64,1,2,"0 linhas","warn",25))),
    ), 7.14, side_by_side=True),
    "rate-limiting-reposicao": C("Rate Limiting", "Seis pedidos chegam antes da reposição dos tokens.", (
        F("Sem limite na entrada", ("Clientes","Entrada","API"), "Encaminhadas à API", ((0,"0"),(2.01,"1"),(2.23,"2"),(2.45,"3"),(2.67,"4"),(2.89,"5"),(3.11,"6")), packets((.65,.87,1.09,1.31,1.53,1.75),0,1) + packets((1.33,1.55,1.77,1.99,2.21,2.43),1,2)),
        F("Token bucket com reposição", ("Clientes","Balde","API"), "Encaminhadas à API", ((0,"0"),(2.01,"1"),(2.23,"2"),(2.45,"3"),(4.98,"4"),(5.98,"5")), packets((.65,.87,1.09,1.31,1.53,1.75),0,1) + packets((1.33,1.55,1.77),1,2,tone="ok") + packets((1.99,2.21,2.43),1,0,tone="warn",label="429",offset=31) + packets((3.6,4.6,4.8),0,1) + packets((4.3,5.3),1,2,tone="ok") + packets((5.5,),1,0,tone="warn",label="429",offset=31)),
    ), 2.94),
    "backpressure-fila-enchendo": C("Backpressure", "O produtor envia mais rápido que os workers.", (
        F("Fila sem controle de entrada", ("Produtor","Fila","Workers"), "Trabalhos na fila", ((0,"0"),(1.1,"1"),(1.34,"2"),(1.58,"3"),(1.82,"4"),(2.06,"5"),(2.3,"6"),(2.54,"7"),(2.78,"8"),(3.35,"7"),(4.58,"6"),(5.8,"5"),(7.02,"4")), packets((.42,.66,.9,1.14,1.38,1.62,1.86,2.1),0,1) + packets((3.35,4.58,5.8,7.02),1,2)),
        F("Fila limitada e sinal de pressão", ("Produtor","Fila","Workers"), "Trabalhos na fila", ((0,"0"),(1.1,"1"),(1.34,"2"),(1.58,"3"),(3.35,"2"),(4.25,"3"),(4.58,"2"),(5.52,"3"),(5.8,"2"),(6.72,"3"),(7.02,"2")), packets((.42,.66,.9,3.57,4.84,6.04),0,1) + packets((3.35,4.58,5.8,7.02),1,2,tone="ok") + (M(1.62,2.65,1,0,"Desacelera","warn",24),)),
    ), 3.1),
    "observability-media-cauda": C("Observabilidade", "A média pode esconder requisições bem mais lentas.", (
        Chart("Olhando só a média", (Bar("Média",0,236.4/3000),), ("0 ms","1.500 ms","3.000 ms"), "Latência média", "236,4 ms"),
        Chart("Olhando a cauda da latência", (Bar("p50",0,.06), Bar("p95",0,.06,"trace"), Bar("p99",0,1,"warn")), ("0 ms","1.500 ms","3.000 ms"), "Latência p99", "3.000 ms"),
    )),
    "consistency-leitura-apos-escrita": C("Modelos de consistência", "A réplica ainda não recebeu a versão nova.", (
        F("Leitura na réplica", ("Cliente","Líder","Réplica"), "Versão devolvida", ((0,"—"),(5.02,"v1")), (M(.62,1.9,0,1,"Grava v2"), M(2.3,3.56,0,2,"Lê",offset=-26), M(3.63,5.02,2,0,"v1","warn",27), M(5.42,7.05,1,2,"v2","trace"))),
        F("Leitura no líder", ("Cliente","Líder","Réplica"), "Versão devolvida", ((0,"—"),(5.02,"v2")), (M(.62,1.9,0,1,"Grava v2"), M(2.3,3.56,0,1,"Lê",offset=-26), M(3.63,5.02,1,0,"v2","ok",27), M(5.42,7.05,1,2,"v2","trace"))),
    ), 5.86, side_by_side=True),
    "slo-velocidade": C("SLO e Error Budget", "Quanto mais rápido o orçamento é consumido?", (
        Chart("Erro observado de 0,1%", (Bar("Consumo",0,.1,"flow"),), ("0×","5×","10×"), "Burn rate", "1×", proportional=True),
        Chart("Erro observado de 1%", (Bar("Consumo",0,1,"warn"),), ("0×","5×","10×"), "Burn rate", "10×", proportional=True),
    )),
    "cqrs-replay-projecao": C("CQRS e Event Sourcing", "A projeção de leitura é perdida nos dois fluxos.", (
        F("Sem histórico disponível", ("Pedidos","Eventos","Projeção"), "Estado na leitura", ((0,"Pago"),(2.4,"Indisponível")), (M(.5,1.7,0,2,"Pago",offset=-27), M(3.2,4.36,1,2,"Sem histórico","warn",0,.62))),
        F("Com eventos preservados", ("Pedidos","Eventos","Projeção"), "Estado na leitura", ((0,"Pago"),(2.4,"Indisponível"),(7.15,"Pago")), (M(.5,1.7,0,1,"Pago"), M(4.35,5.65,1,2,"PedidoCriado","trace"), M(5.9,7.15,1,2,"Pagamento","ok"))),
    ), 7.34),
    "locks-token-atrasado": C("Locks distribuídos", "O worker atrasado volta depois de perder o lease.", (
        F("Sem validar o token", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.98,"A"),(4.6,"B"),(6.75,"A")), (M(.65,1.98,0,1,"41"), M(3.24,4.6,2,1,"42","ok"), M(5.33,6.75,0,1,"41","warn"))),
        F("Com fencing token", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.98,"A"),(4.6,"B")), (M(.65,1.98,0,1,"41"), M(3.24,4.6,2,1,"42","ok"), M(5.33,6.75,0,1,"41"), M(6.78,7.68,1,0,"Recusado","warn",24))),
    ), 7.12, side_by_side=True),
    "ledger-estorno": C("Ledger de partidas dobradas", "O mesmo pagamento de R$ 100 é estornado.", (
        F("Sobrescrevendo os saldos", ("Cliente","Saldo","Lojista"), "Partidas preservadas", ((0,"0"),), (M(.6,2.3,0,2,"R$ 100",offset=-26), M(4.7,6.45,2,0,"Estorno","warn",26))),
        F("Com partidas balanceadas", ("Cliente","Ledger","Lojista"), "Partidas preservadas", ((0,"0"),(2.86,"1"),(7.1,"2")), (M(.6,1.68,0,1,"Débito"), M(1.78,2.86,1,2,"Crédito","ok"), M(4.7,5.82,2,1,"Débito","trace"), M(5.98,7.1,1,0,"Crédito","ok"))),
    ), 7.34, side_by_side=True),
    "idempotency-concorrencia": C("Chaves concorrentes", "Duas requisições chegam com a mesma chave ao mesmo tempo.", (
        F("Sem registro da chave", ("Requisições","API","Cobranças"), "Cobranças criadas", ((0,"0"),(2.1,"1"),(2.4,"2")), packets((.6,.9),0,1,label="pag-7f3a") + (M(1.4,2.1,1,2,"Cobra","warn"), M(1.7,2.4,1,2,"Cobra","warn"))),
        F("Chave registrada antes do efeito", ("Requisições","API","Cobranças"), "Cobranças criadas", ((0,"0"),(1.98,"1")), packets((.6,.9),0,1,label="pag-7f3a") + (M(1.3,1.98,1,2,"Cobra","ok"), M(1.6,2.4,1,0,"Aguarda","trace",26), M(2.6,3.3,1,0,"Mesmo resultado","ok",-26))),
    ), 6.8),
    "saga-orquestracao": C("Saga orquestrada", "O orquestrador guarda o estado e envia o próximo comando.", (
        F("Com estado persistido", ("Pedidos","Estoque","Pagamento"), "Estado da saga", ((0,"Reserva pendente"),(2.3,"Pagamento pendente"),(4.9,"Cancelando"),(7.4,"Cancelado")), (
            M(.5,1.3,0,1,"ReservarEstoque",offset=-26), M(1.5,2.3,1,0,"EstoqueReservado","ok",26),
            M(2.7,3.7,0,2,"CobrarPagamento",offset=-26), M(3.9,4.9,2,0,"PagamentoRecusado","warn",26),
            M(5.2,6.2,0,1,"LiberarEstoque","ok",-26), M(6.4,7.4,1,0,"EstoqueLiberado","ok",26))),
        F("Após reinício sem estado", ("Pedidos","Estoque","Pagamento"), "Estado da saga", ((0,"Reserva pendente"),(2.3,"Pagamento pendente"),(4.9,"Recusado"),(6.2,"Reserva repetida")), (
            M(.5,1.3,0,1,"ReservarEstoque",offset=-26), M(1.5,2.3,1,0,"EstoqueReservado","ok",26),
            M(2.7,3.7,0,2,"CobrarPagamento",offset=-26), M(3.9,4.9,2,0,"PagamentoRecusado","warn",26),
            M(5.2,6.2,0,1,"ReservarEstoque","warn",-26))),
    ), 6.9),
    "saga-coreografia": C("Saga coreografada", "Cada serviço reage aos eventos que recebe.", (
        F("Eventos entre serviços", ("Pedidos","Estoque","Pagamento"), "Eventos publicados", ((0,"0"),(1.2,"1"),(2.2,"2"),(3.5,"3"),(3.7,"4"),(4.6,"5")), (
            M(.5,1.2,0,1,"PedidoCriado",offset=-26), M(1.5,2.2,1,2,"EstoqueReservado","ok",-26),
            M(2.7,3.5,2,1,"PagamentoRecusado","warn",26), M(2.7,3.7,2,0,"Recusado","warn",-26),
            M(3.8,4.6,1,0,"EstoqueLiberado","ok",26))),
        Chart("Entregas consumidas", (Bar("Pedidos",0,.4,"flow"), Bar("Estoque",0,.4,"trace"), Bar("Pagamento",0,.2,"ok")), ("0","2,5","5"), "Entregas consumidas", "5 de 5"),
    ), 6.9),
    "saga-compensacao": C("Compensação que falha", "A primeira tentativa de liberar o estoque expira.", (
        F("Nova tentativa com o mesmo ID", ("Pedidos","Estoque","Pagamento"), "Estado do pedido", ((0,"Cancelando"),(6.9,"Cancelado")), (
            M(1.6,2.6,2,0,"Recusa","warn",26), M(3.0,4.0,0,1,"Libera","warn",-26,.5),
            M(4.8,5.8,0,1,"Libera · mesmo ID","ok",-26), M(6.0,6.9,1,0,"Liberado","ok",26))),
        F("Confirmação antecipada", ("Pedidos","Estoque","Pagamento"), "Estado do pedido", ((0,"Cancelando"),(2.8,"Cancelado")), (
            M(1.6,2.6,2,0,"Recusa","warn",26), M(3.0,4.0,0,1,"Libera","warn",-26,.5))),
    ), 6.9),
    "retry-timeout-prazo": C("Timeout e prazo total", "A mesma resposta lenta, com e sem limite total.", (
        Chart("Sem prazo total", (Bar("Tentativa 1",0,250/1050,"flow"), Bar("Tentativa 2",350/1050,600/1050,"flow"), Bar("Tentativa 3",800/1050,1,"warn")), ("0 ms","525 ms","1.050 ms"), "Espera até o último timeout", "1.050 ms"),
        Chart("Com prazo de 1.000 ms", (Bar("Tentativa 1",0,250/1050,"flow"), Bar("Tentativa 2",350/1050,600/1050,"flow"), Bar("Tentativa 3",800/1050,1000/1050,"warn")), ("0 ms","525 ms","1.050 ms"), "Cliente deixa de esperar", "1.000 ms"),
    ), 6.5),
    "retry-quando-repetir": C("Quando repetir", "Uma falha transitória se resolve; um erro de validação não.", (
        F("Falha transitória", ("Cliente","Serviço","Dependência"), "Resposta", ((0,"—"),(5.9,"200 OK")), (
            M(.5,1.18,0,1,"Pedido",offset=-26), M(1.25,1.93,1,2,"Pedido",offset=-26), M(2.0,2.68,2,1,"503","warn",26),
            M(3.0,3.68,0,1,"Repete","ok",-26), M(3.75,4.43,1,2,"Pedido",offset=-26), M(4.5,5.18,2,1,"200","ok",26), M(5.3,5.9,1,0,"200","ok",-26))),
        F("Erro de validação", ("Cliente","Serviço","Dependência"), "Resposta", ((0,"—"),(2.1,"400 · corrigir")), (
            M(.5,1.18,0,1,"Pedido",offset=-26), M(1.25,2.1,1,0,"400","warn",26))),
    ), 6.9),
    "retry-backoff-exponencial": C("Backoff com limite", "Repetições imediatas e espera crescente no mesmo eixo.", (
        Chart("Tentativas imediatas", (Bar("Tentativa 1",0,.25,"warn"), Bar("Tentativa 2",.25,.5,"warn"), Bar("Tentativa 3",.5,.75,"warn")), ("0 ms","500 ms","1.000 ms"), "Até a última tentativa", "750 ms"),
        Chart("Backoff de 100 ms e 200 ms", (Bar("Tentativa 1",0,.25,"flow"), Bar("Tentativa 2",.35,.6,"flow"), Bar("Tentativa 3",.8,1.0,"ok")), ("0 ms","500 ms","1.000 ms"), "Até a última tentativa", "1.000 ms"),
    ), 6.5),
    "retry-amplificacao": C("Retry em camadas", "Cada camada que repete multiplica as chamadas ao banco.", (
        F("Retry em cada camada", ("Gateway","Serviço","Banco"), "Chamadas ao banco", ((0,"0"),(2.3,"9"),(3.1,"18"),(3.9,"27")), packets((.5,.9,1.3),0,1,label="×3") + packets((1.7,2.5,3.3),1,2,duration=.6,tone="warn",label="×9")),
        F("Retry só no serviço", ("Gateway","Serviço","Banco"), "Chamadas ao banco", ((0,"0"),(1.8,"3")), packets((.5,),0,1,label="×1") + packets((1.2,),1,2,duration=.6,tone="warn",label="×3")),
    ), 6.9),
    "outbox-entrega-repetida": C("Entrega repetida", "O mesmo evento chega duas vezes ao consumidor.", (
        F("Sem deduplicação", ("Publicador","Broker","Consumidor"), "Efeitos aplicados", ((0,"0"),(2.3,"1"),(4.7,"2")), (
            M(.5,1.3,0,1,"evt-42",offset=-26), M(1.4,2.3,1,2,"evt-42","ok",-26),
            M(2.6,3.6,0,1,"Reenvio","warn",26), M(3.7,4.7,1,2,"evt-42","warn",-26))),
        F("Com Inbox no consumidor", ("Publicador","Broker","Consumidor"), "Efeitos aplicados", ((0,"0"),(2.3,"1")), (
            M(.5,1.3,0,1,"evt-42",offset=-26), M(1.4,2.3,1,2,"evt-42","ok",-26),
            M(2.6,3.6,0,1,"Reenvio","warn",26), M(3.7,4.7,1,2,"Já visto","ok",-26))),
    ), 6.9),
    "outbox-ordem-entidade": C("Ordem por entidade", "Uma versão antiga chega depois da nova.", (
        F("Sem versão por entidade", ("Publicador","Broker","Consumidor"), "Estado do pedido", ((0,"—"),(2.4,"Cancelado"),(4.9,"Criado")), (
            M(.5,4.9,0,2,"v1 Criado",offset=-26), M(1.0,2.4,0,2,"v2 Cancelado","ok",26))),
        F("Com versão por entidade", ("Publicador","Broker","Consumidor"), "Estado do pedido", ((0,"—"),(2.4,"Cancelado")), (
            M(.5,4.9,0,2,"v1 Criado","warn",-26), M(1.0,2.4,0,2,"v2 Cancelado","ok",26))),
    ), 6.9),
    "isolamento-regra-multilinha": C("Regra em várias linhas", "Dois plantonistas saem ao mesmo tempo.", (
        F("Snapshot separado", ("Transação A","Plantão","Transação B"), "Plantonistas de plantão", ((0,"2"),(2.6,"0")), (
            M(1.9,2.6,0,1,"Sai","warn",-26), M(2.0,2.7,2,1,"Sai","warn",26))),
        F("Serializável com repetição", ("Transação A","Plantão","Transação B"), "Plantonistas de plantão", ((0,"2"),(2.6,"1")), (
            M(1.9,2.6,0,1,"Sai","ok",-26), M(2.0,2.7,2,1,"Aborta","warn",26,.6), M(3.3,4.1,2,1,"Relê e fica","ok",26))),
    ), 6.9),
    "isolamento-locks-versoes": C("Lock e versão", "Um espera o lock; o outro detecta o conflito ao escrever.", (
        F("Lock pessimista", ("Transação A","Linha","Transação B"), "Transações em espera", ((0,"0"),(1.2,"1"),(5.2,"0")), (
            M(.5,1.3,0,1,"Trava",offset=-26), M(1.2,5.2,2,1,"Espera","trace",26), M(4.4,5.2,0,1,"Commit","ok",-26))),
        F("Versão otimista", ("Transação A","Linha","Transação B"), "Conflitos detectados", ((0,"0"),(3.6,"1")), (
            M(.5,1.3,0,1,"Lê v3",offset=-26), M(.7,1.5,2,1,"Lê v3",offset=26),
            M(1.9,2.6,0,1,"Grava v4","ok",-26), M(2.5,3.6,2,1,"v3: falha","warn",26),
            M(4.0,4.8,2,1,"Relê v4","trace",26), M(5.0,5.8,2,1,"Grava v5","ok",-26))),
    ), 6.9),
    "consistency-particao": C("Partição de rede", "A mesma falha, duas políticas diferentes.", (
        F("Garantia forte", ("Cliente","Região A","Região B"), "Resposta ao cliente", ((0,"—"),(3.9,"Indisponível")), (
            M(.5,1.3,0,1,"Escreve v2",offset=-26), M(1.5,2.6,1,2,"Replica","warn",24,.5), M(3.1,3.9,1,0,"Recusa","warn",-26))),
        F("Disponibilidade com divergência", ("Cliente","Região A","Região B"), "Resposta ao cliente", ((0,"—"),(3.9,"v1 na Região B"),(7.0,"v2 convergiu")), (
            M(.5,1.3,0,1,"Escreve v2",offset=-26), M(1.5,2.6,1,2,"Replica","warn",24,.5), M(3.1,3.9,2,0,"Lê v1","warn",-26), M(6.0,7.0,1,2,"Converge v2","ok",24))),
    ), 6.9),
    "consistency-decisao-produto": C("Saldo e recomendação", "O mesmo atraso tem custos diferentes para cada leitura.", (
        F("Saldo lido na réplica", ("Cliente","Réplica","Líder"), "Decisão do usuário", ((0,"—"),(2.1,"Aprovada"),(5.6,"Recusada")), (
            M(.5,1.3,0,1,"Consulta",offset=-26), M(1.4,2.1,1,0,"R$ 500","warn",26), M(3.0,4.3,0,2,"Confirma","flow",-26), M(4.5,5.6,2,0,"R$ 120","ok",26))),
        F("Recomendações na réplica", ("Cliente","Réplica","Líder"), "Decisão do usuário", ((0,"—"),(2.1,"Aceitável")), (
            M(.5,1.3,0,1,"Consulta",offset=-26), M(1.4,2.1,1,0,"Itens v1","ok",26))),
    ), 6.9),
    "cqrs-modelos-distintos": C("Modelos de escrita e leitura", "A consulta do painel disputa o mesmo modelo da escrita.", (
        F("Mesmo modelo", ("Pedido","Modelo","Painel"), "Latência da escrita", ((0,"40 ms"),(4.3,"2.700 ms")), (
            M(1.3,3.7,2,1,"Consulta pesada","trace",-26), M(1.6,4.3,0,1,"Grava","warn",26))),
        F("Modelos separados", ("Pedido","Modelo","Painel"), "Latência da escrita", ((0,"40 ms"),), (
            M(.5,1.3,0,1,"Grava","ok",-26), M(1.5,2.5,1,2,"Projeta","flow",26), M(3.0,3.8,2,0,"Consulta","ok",-26))),
    ), 6.9),
    "cqrs-estado-eventos": C("Estado a partir de eventos", "O mesmo pedido chega a Pago por dois caminhos.", (
        F("Estado atual sobrescrito", ("Pedido","Eventos","Estado"), "Estado na tabela", ((0,"Vazio"),(2.4,"Pago")), (M(.5,2.2,0,2,"Pago","ok",-26),)),
        F("Histórico de eventos", ("Pedido","Eventos","Estado"), "Estado derivado", ((0,"Vazio"),(1.5,"Criado"),(3.3,"Pago")), (
            M(.5,1.4,0,1,"PedidoCriado","ok",-26), M(2.0,3.1,1,2,"PagamentoAprovado","ok",26))),
    ), 6.9),
    "locks-escrita-condicional": C("Validação junto da escrita", "A checagem precisa acontecer no mesmo passo da escrita.", (
        F("Checagem antes da escrita", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.4,"Checa ok"),(4.6,"42"),(6.75,"41")), (
            M(.6,1.4,0,1,"Checa",offset=-26), M(3.24,4.6,2,1,"42","ok",26), M(5.33,6.75,0,1,"41","warn",-26))),
        F("Condição na escrita", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.4,"Checa ok"),(4.6,"42")), (
            M(.6,1.4,0,1,"Checa",offset=-26), M(3.24,4.6,2,1,"42","ok",26), M(5.33,6.2,0,1,"41 se > 42","warn",-26,.6), M(6.2,6.9,1,0,"0 linhas","warn",24))),
    ), 6.9),
    "ledger-partida-balanceada": C("Partida balanceada", "Um débito sem o crédito correspondente deixa o saldo desbalanceado.", (
        F("Só o débito", ("Cliente","Ledger","Lojista"), "Soma dos lançamentos", ((0,"0"),(1.9,"-R$ 100")), (M(.6,1.68,0,1,"Débito",offset=-26),)),
        F("Partida completa", ("Cliente","Ledger","Lojista"), "Soma dos lançamentos", ((0,"0"),(1.9,"-R$ 100"),(3.1,"0")), (
            M(.6,1.68,0,1,"Débito",offset=-26), M(1.78,2.86,1,2,"Crédito","ok",-26))),
    ), 6.9),
    "ledger-reconciliacao": C("Conciliação", "Duas trilhas com o mesmo relógio mostram a divergência.", (
        F("Trilhas alinhadas", ("Ledger","Conciliação","Provedor"), "Diferença", ((0,"0"),), (
            M(.5,1.3,0,1,"Pagamento R$ 100",offset=-26), M(1.1,1.9,2,1,"Liquidado R$ 100","ok",26))),
        F("Divergência de R$ 2", ("Ledger","Conciliação","Provedor"), "Diferença", ((0,"0"),(2.0,"R$ 2")), (
            M(.5,1.3,0,1,"Pagamento R$ 100",offset=-26), M(1.1,1.9,2,1,"Liquidado R$ 98","warn",26))),
    ), 6.9),
    "circuit-recuperacao": C("Reabertura", "Depois da espera, o circuito testa a dependência.", (
        F("Reabertura sem sondagem", ("Clientes","Circuito","Dependência"), "Chamadas à dependência", ((0,"0"),(3.68,"1"),(3.8,"2"),(3.92,"3"),(4.04,"4")), packets((3.0,3.12,3.24,3.36),1,2,tone="flow") + packets((3.4,3.52,3.64,3.76),2,1,tone="warn")),
        F("Sondagem limitada", ("Clientes","Circuito","Dependência"), "Chamadas à dependência", ((0,"0"),(3.68,"1")), packets((3.0,),1,2,label="Teste") + packets((3.7,),2,1,tone="warn",label="503") + (M(4.6,5.6,1,0,"Aberto","warn",-26),)),
    ), 6.9),
    "backpressure-saturacao": C("Prazo e descarte", "Trabalho que já venceu não deve ocupar capacidade.", (
        F("Espera até o fim", ("Produtor","Fila","Workers"), "Entregas dentro do prazo", ((0,"0"),(3.9,"1"),(5.4,"1")), (
            M(.4,1.4,0,1,"Pedido",offset=-26), M(.6,1.6,0,1,"Pedido",offset=26), M(1.6,3.9,1,2,"Útil","ok",-26), M(1.8,5.4,1,2,"Vencido","warn",26))),
        F("Descarte pelo prazo", ("Produtor","Fila","Workers"), "Entregas dentro do prazo", ((0,"0"),(2.9,"1"),(3.5,"2")), (
            M(.4,1.4,0,1,"Pedido",offset=-26), M(.6,1.6,0,1,"Pedido",offset=26), M(1.6,2.6,1,0,"Descarta","warn",26), M(1.8,2.9,1,2,"Útil","ok",-26), M(2.0,3.5,0,2,"Prioritário","trace",-26))),
    ), 6.9),
    "observability-diagnostico": C("Da métrica à causa", "Um exemplar liga o p99 alto ao trace e ao log.", (
        F("Só a métrica", ("Painel","Trace","Logs"), "Causa identificada", ((0,"Não"),), ()),
        F("Métrica, trace e log", ("Painel","Trace","Logs"), "Causa identificada", ((0,"Não"),(4.4,"Banco: 1,2 s")), (
            M(.5,1.4,0,1,"Exemplar",offset=-26), M(1.6,2.8,1,2,"trace_id","trace",-26), M(3.0,4.3,2,0,"Causa","ok",-26))),
    ), 6.9),
    "otel-origem-sinal": C("Origem do sinal", "Instrumentação automática e manual emitem sinais pelo SDK.", (
        F("Instrumentação automática", ("Aplicação","SDK","Exportador"), "Sinais emitidos", ((0,"0"),(1.4,"1")), (M(.5,1.4,0,1,"Span HTTP",offset=-26),)),
        F("Automática e manual", ("Aplicação","SDK","Exportador"), "Sinais emitidos", ((0,"0"),(1.4,"1"),(2.6,"2"),(4.0,"3")), (
            M(.5,1.4,0,1,"Span HTTP",offset=-26), M(1.6,2.6,0,1,"Span pagar","ok",26), M(2.8,4.0,0,1,"Métrica","trace",-26))),
    ), 6.9),
    "otel-collector-otlp": C("Collector com OTLP", "Um destino indisponível faz a fila do pipeline crescer.", (
        F("Destino disponível", ("Receiver","Processor","Exporter"), "Sinais entregues", ((0,"0"),(1.7,"1"),(2.2,"2"),(2.7,"3")), packets((.5,1.0,1.5),0,1,duration=.5) + packets((1.2,1.7,2.2),1,2,duration=.5,tone="ok")),
        F("Destino indisponível", ("Receiver","Processor","Exporter"), "Sinais na fila", ((0,"0"),(1.7,"1"),(2.6,"2"),(3.6,"4"),(4.8,"6")), packets((.5,1.0,1.5,2.0,3.0),0,1,duration=.5) + packets((1.2,),1,2,duration=.5,tone="warn",label="Falha",reach=.5)),
    ), 6.9),
    "otel-sampling": C("Amostragem", "A decisão muda o que sobra quando o trace falha.", (
        F("Head sampling", ("Entrada","Decisão","Destino"), "Traces de erro guardados", ((0,"0 de 1"),), (M(.5,1.4,0,1,"Erro",offset=-26),)),
        F("Tail sampling", ("Entrada","Decisão","Destino"), "Traces de erro guardados", ((0,"0 de 1"),(3.8,"1 de 1")), (
            M(.5,1.4,0,1,"Erro",offset=-26), M(2.6,3.8,1,2,"Mantido","ok",-26))),
    ), 6.9),
    "slo-meta-orcamento": C("Meta e orçamento", "Com meta de 99,9% e um milhão de requisições, mil falhas cabem no orçamento.", (
        Chart("Falhas de servidor", (Bar("Falhas",0,.4,"flow"),), ("0","500","1.000"), "Orçamento usado", "400 de 1.000", proportional=True),
        Chart("Com 4xx contados como falha", (Bar("Falhas",0,1,"warn"),), ("0","500","1.000"), "Orçamento usado", "Esgotado", proportional=True),
    ), 6.9),
    "slo-alertas-janelas": C("Janelas de alerta", "Um pico breve e uma falha persistente chegam a janelas diferentes.", (
        Chart("Pico isolado", (Bar("Curta 5 min",0,.9,"warn"), Bar("Longa 1 h",0,.1,"flow")), ("0×","10×","20×"), "Alerta", "Não dispara", proportional=True),
        Chart("Falha persistente", (Bar("Curta 5 min",0,.9,"warn"), Bar("Longa 1 h",0,.6,"warn")), ("0×","10×","20×"), "Alerta", "Dispara", proportional=True),
    ), 6.9),
    "resilience-recuperacao": C("Recuperação após a falha", "Uma linha de base mostra quando o p95 volta ao limite.", (
        Chart("Sem timeout adequado", (Bar("Antes",0,.25,"flow"), Bar("Falha",.25,.5,"warn"), Bar("Depois",.5,1,"warn")), ("0 min","4 min","8 min"), "Tempo até o p95 voltar", "Sem retorno"),
        Chart("Com timeout adequado", (Bar("Antes",0,.25,"flow"), Bar("Falha",.25,.5,"warn"), Bar("Depois",.5,.625,"ok")), ("0 min","4 min","8 min"), "Tempo até o p95 voltar", "1 min"),
    ), 6.9),
    "resilience-zona": C("Lentidão e falha de zona", "Os objetivos de recuperação dependem da causa.", (
        Chart("Dependência lenta", (Bar("Detecção",0,.125,"warn"), Bar("Timeout",.125,.19,"ok"), Bar("Normal",.19,.25,"flow")), ("0 min","4 min","8 min"), "Tempo até o normal", "2 min"),
        Chart("Falha de zona", (Bar("Detecção",0,.125,"warn"), Bar("Failover",.125,.375,"warn"), Bar("Normal",.375,.5,"ok")), ("0 min","4 min","8 min"), "Tempo até o normal", "4 min"),
    ), 6.9),
    "tracing-fila": C("Espera na fila", "O trace mostra a espera que o consumidor sozinho não mostra.", (
        Chart("Só o consumidor", (Bar("Consumidor",.69,.8,"trace"),), ("0 ms","500 ms","1.000 ms"), "Duração visível", "110 ms"),
        Chart("Com propagação de contexto", (Bar("Produtor",0,.05,"flow"), Bar("Fila",.05,.69,"warn"), Bar("Consumidor",.69,.8,"trace")), ("0 ms","500 ms","1.000 ms"), "Duração do trace", "800 ms"),
    ), 6.9),
}
