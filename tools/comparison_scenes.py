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
    "retry-backoff": C("Retry com backoff", "O mesmo grupo de clientes tenta de novo.", (
        F("Sem jitter", SAME_EDGE, "Atendidas na janela", ((0,"0 / 3"),(4.12,"1 / 3"),(6.67,"2 / 3")), RETRY_BAD + packets((3.45, 6),1,2,tone="ok")),
        F("Com jitter", SAME_EDGE, "Atendidas na janela", ((0,"0 / 3"),(4.12,"1 / 3"),(5.02,"2 / 3"),(5.94,"3 / 3")), RETRY_GOOD + packets((3.45, 4.35, 5.27),1,2,tone="ok")),
    ), 5.4),
    "circuit-breaker": C("Circuit Breaker", "A dependência recebe o mesmo pico de falhas.", (
        F("Sem circuito", ("Clientes","API","Dependência"), "Chamadas à dependência", ((0,"0"),(1.82,"1"),(2.78,"2"),(3.88,"3"),(4.82,"4"),(6.32,"5"),(7.6,"6")), BREAKER_IN + packets((1.17,2.13,3.23,4.17),1,2,tone="warn",label="503") + packets((5.67,6.95),1,2,tone="ok")),
        F("Com circuito", ("Clientes","Circuito","Dependência"), "Chamadas à dependência", ((0,"0"),(1.82,"1"),(2.78,"2"),(6.32,"3"),(7.6,"4")), BREAKER_IN + packets((1.17,2.13),1,2,tone="warn",label="503") + packets((3.23,4.17),1,0,tone="warn",label="Aberto",offset=25) + (M(5.67,6.32,1,2,"Teste","ok"), M(6.95,7.6,1,2,"","ok"))),
    ), 4.47, side_by_side=True),
    "saga-pattern": C("Saga Pattern", "O pagamento falha depois da reserva de estoque.", (
        F("Sem compensação", ("Pedidos","Estoque","Pagamento"), "Reservas pendentes", ((0,"0"),(1.55,"1")), SAGA_FAILURE),
        F("Com compensação", ("Pedidos","Estoque","Pagamento"), "Reservas pendentes", ((0,"0"),(1.55,"1"),(6.38,"0")), SAGA_FAILURE + (M(4.9,6.38,0,1,"Libera","ok"), M(6.42,7.19,1,0,"Confirmado","ok",25))),
    ), 6.74, side_by_side=True),
    "transactional-outbox": C("Transactional Outbox", "O processo cai logo depois de gravar o pedido.", (
        F("Gravação e envio separados", ("Pedidos","Banco","Broker"), "Eventos publicados", ((0,"0"),), (M(.6,1.68,0,1,"Pedido #42"), M(2.2,3.35,1,2,"Interrompido","warn",0,.51))),
        F("Pedido e evento no mesmo commit", ("Pedidos","Banco","Broker"), "Eventos publicados", ((0,"0"),(6.95,"1")), (M(.6,1.68,0,1,"Pedido + evento"), M(2.2,3.35,1,2,"Interrompido","warn",0,.51), M(5.18,6.95,1,2,"evt-42","ok"))),
    ), 7.18, side_by_side=True),
    "distributed-tracing": C("Tracing distribuído", "A mesma compra demora 1,4 segundo.", (
        Chart("Só a duração externa", (Bar("Gateway",0,1), Bar("Pedidos",0,0), Bar("Banco",0,0)), ("0 ms","700 ms","1.400 ms"), "Tempo total", "1,4 s"),
        Chart("Spans ligados pelo trace", (Bar("Gateway",0,1), Bar("Pedidos",.06,.96,"trace"), Bar("Banco",.10,.957,"warn")), ("0 ms","700 ms","1.400 ms"), "Tempo no banco", "1,2 s"),
    )),
    "transaction-isolation": C("Isolamento de transações", "Duas pessoas tentam reservar a última unidade.", (
        F("Checagem separada da escrita", ("Cliente A","Estoque","Cliente B"), "Reservas confirmadas", ((0,"0"),(4.8,"1"),(6.8,"2")), STOCK_READS + (M(3.4,4.8,0,1,"Reserva A"), M(5.1,6.8,2,1,"Reserva B","warn"))),
        F("Atualização condicional", ("Cliente A","Estoque","Cliente B"), "Reservas confirmadas", ((0,"0"),(4.8,"1")), STOCK_READS + (M(3.4,4.8,0,1,"Reserva A","ok"), M(5.1,6.8,2,1,"Reserva B"), M(6.82,7.64,1,2,"0 linhas","warn",25))),
    ), 7.14, side_by_side=True),
    "rate-limiting": C("Rate Limiting", "Seis pedidos chegam antes da reposição dos tokens.", (
        F("Sem limite na entrada", ("Clientes","Entrada","API"), "Encaminhadas à API", ((0,"0"),(2.01,"1"),(2.23,"2"),(2.45,"3"),(2.67,"4"),(2.89,"5"),(3.11,"6")), packets((.65,.87,1.09,1.31,1.53,1.75),0,1) + packets((1.33,1.55,1.77,1.99,2.21,2.43),1,2)),
        F("Token bucket com 3 tokens", ("Clientes","Balde","API"), "Encaminhadas à API", ((0,"0"),(2.01,"1"),(2.23,"2"),(2.45,"3")), packets((.65,.87,1.09,1.31,1.53,1.75),0,1) + packets((1.33,1.55,1.77),1,2,tone="ok") + packets((1.99,2.21,2.43),1,0,tone="warn",label="429",offset=31)),
    ), 2.94),
    "backpressure": C("Backpressure", "O produtor envia mais rápido que os workers.", (
        F("Fila sem controle de entrada", ("Produtor","Fila","Workers"), "Trabalhos na fila", ((0,"0"),(1.1,"1"),(1.34,"2"),(1.58,"3"),(1.82,"4"),(2.06,"5"),(2.3,"6"),(2.54,"7"),(2.78,"8"),(3.35,"7"),(4.58,"6"),(5.8,"5"),(7.02,"4")), packets((.42,.66,.9,1.14,1.38,1.62,1.86,2.1),0,1) + packets((3.35,4.58,5.8,7.02),1,2)),
        F("Fila limitada e sinal de pressão", ("Produtor","Fila","Workers"), "Trabalhos na fila", ((0,"0"),(1.1,"1"),(1.34,"2"),(1.58,"3"),(3.35,"2"),(4.25,"3"),(4.58,"2"),(5.52,"3"),(5.8,"2"),(6.72,"3"),(7.02,"2")), packets((.42,.66,.9,3.57,4.84,6.04),0,1) + packets((3.35,4.58,5.8,7.02),1,2,tone="ok") + (M(1.62,2.65,1,0,"Desacelera","warn",24),)),
    ), 3.1),
    "observability": C("Observabilidade", "A média pode esconder requisições bem mais lentas.", (
        Chart("Olhando só a média", (Bar("Média",0,236/3000),), ("0 ms","1.500 ms","3.000 ms"), "Latência média", "236 ms"),
        Chart("Olhando a cauda da latência", (Bar("p50",0,.06), Bar("p95",0,.06,"trace"), Bar("p99",0,1,"warn")), ("0 ms","1.500 ms","3.000 ms"), "Latência p99", "3.000 ms"),
    )),
    "opentelemetry": C("OpenTelemetry", "A aplicação emite os mesmos três sinais.", (
        F("Exportação direta", ("Aplicação","Configuração","Destinos"), "Processamento central", ((0,"Não"),), tuple(M(t,t+1.25,0,2,l,c,y) for t,l,c,y in OTEL_SIGNALS)),
        F("Envio pelo Collector", ("Aplicação","Collector","Destinos"), "Processamento central", ((0,"Sim"),), tuple(chain.from_iterable((M(t,t+1.03,0,1,l,c,y), M(t+1.37,t+2.65,1,2,l,c,y)) for t,l,c,y in OTEL_SIGNALS))),
    ), 2.37),
    "consistency-models": C("Modelos de consistência", "A réplica ainda não recebeu a versão nova.", (
        F("Leitura na réplica", ("Cliente","Líder","Réplica"), "Versão devolvida", ((0,"—"),(5.02,"v1")), (M(.62,1.9,0,1,"Grava v2"), M(2.3,3.56,0,2,"Lê",offset=-26), M(3.63,5.02,2,0,"v1","warn",27), M(5.42,7.05,1,2,"v2","trace"))),
        F("Leitura no líder", ("Cliente","Líder","Réplica"), "Versão devolvida", ((0,"—"),(5.02,"v2")), (M(.62,1.9,0,1,"Grava v2"), M(2.3,3.56,0,1,"Lê",offset=-26), M(3.63,5.02,1,0,"v2","ok",27), M(5.42,7.05,1,2,"v2","trace"))),
    ), 5.86, side_by_side=True),
    "slo-error-budget": C("SLO e Error Budget", "Quanto mais rápido o orçamento é consumido?", (
        Chart("Erro observado de 0,1%", (Bar("Consumo",0,.1,"flow"),), ("0×","5×","10×"), "Burn rate", "1×", proportional=True),
        Chart("Erro observado de 1%", (Bar("Consumo",0,1,"warn"),), ("0×","5×","10×"), "Burn rate", "10×", proportional=True),
    )),
    "cqrs-event-sourcing": C("CQRS e Event Sourcing", "A projeção de leitura é perdida nos dois fluxos.", (
        F("Sem histórico disponível", ("Pedidos","Eventos","Projeção"), "Estado na leitura", ((0,"Pago"),(2.4,"Indisponível")), (M(.5,1.7,0,2,"Pago",offset=-27), M(3.2,4.36,1,2,"Sem histórico","warn",0,.62))),
        F("Com eventos preservados", ("Pedidos","Eventos","Projeção"), "Estado na leitura", ((0,"Pago"),(2.4,"Indisponível"),(7.15,"Pago")), (M(.5,1.7,0,1,"Pago"), M(4.35,5.65,1,2,"PedidoCriado","trace"), M(5.9,7.15,1,2,"Pagamento","ok"))),
    ), 7.34),
    "distributed-locks": C("Locks distribuídos", "O worker atrasado volta depois de perder o lease.", (
        F("Sem validar o token", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.98,"A"),(4.6,"B"),(6.75,"A")), (M(.65,1.98,0,1,"41"), M(3.24,4.6,2,1,"42","ok"), M(5.33,6.75,0,1,"41","warn"))),
        F("Com fencing token", ("Worker A","Recurso","Worker B"), "Valor no recurso", ((0,"—"),(1.98,"A"),(4.6,"B")), (M(.65,1.98,0,1,"41"), M(3.24,4.6,2,1,"42","ok"), M(5.33,6.75,0,1,"41"), M(6.78,7.68,1,0,"Recusado","warn",24))),
    ), 7.12, side_by_side=True),
    "resilience-testing": C("Testes de resiliência", "A mesma falha atrasa a dependência.", (
        F("Sem timeout adequado", ("Carga","Workers","Dependência"), "Pico de workers ocupados", ((0,"0"),(1.28,"2"),(2.04,"4"),(2.77,"6")), packets((.6,1.36,2.09),0,1,label="2 req.") + packets((1.28,2.04,2.77),1,2,tone="warn",label="Espera",duration=2.9)),
        F("Com timeout adequado", ("Carga","Workers","Dependência"), "Pico de workers ocupados", ((0,"0"),(1.28,"2")), packets((.6,1.36,2.09),0,1,label="2 req.") + packets((1.28,2.04,2.77),1,2,tone="warn",duration=.62,reach=.64) + packets((1.9,2.66,3.39),1,0,tone="ok",label="Libera",offset=24)),
    ), 3.4),
    "double-entry-ledger": C("Ledger de partidas dobradas", "O mesmo pagamento de R$ 100 é estornado.", (
        F("Sobrescrevendo os saldos", ("Cliente","Saldo","Lojista"), "Partidas preservadas", ((0,"0"),), (M(.6,2.3,0,2,"R$ 100",offset=-26), M(4.7,6.45,2,0,"Estorno","warn",26))),
        F("Com partidas balanceadas", ("Cliente","Ledger","Lojista"), "Partidas preservadas", ((0,"0"),(2.86,"1"),(7.1,"2")), (M(.6,1.68,0,1,"Débito"), M(1.78,2.86,1,2,"Crédito","ok"), M(4.7,5.82,2,1,"Débito","trace"), M(5.98,7.1,1,0,"Crédito","ok"))),
    ), 7.34, side_by_side=True),
}
