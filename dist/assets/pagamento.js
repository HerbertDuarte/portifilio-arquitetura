window.paymentSteps = [
  {
    "label": "POST /pagamentos",
    "tone": "request",
    "lane": "left",
    "caption": "O cliente solicita uma cobrança.",
    "charges": 0,
    "duration": 1350
  },
  {
    "label": "Registra cobrança",
    "tone": "request",
    "lane": "right",
    "caption": "A API registra a primeira cobrança.",
    "charges": 1,
    "duration": 1350
  },
  {
    "label": "Resposta perdida",
    "tone": "error",
    "lane": "left",
    "returning": true,
    "caption": "A cobrança foi feita, mas a resposta não chegou ao cliente.",
    "charges": 1,
    "duration": 1650
  },
  {
    "label": "Retry · mesma chave",
    "tone": "request",
    "lane": "left",
    "caption": "O cliente reenvia a requisição com a mesma chave de idempotência.",
    "charges": 1,
    "duration": 1650,
    "without": {
      "label": "Retry · sem chave",
      "caption": "O cliente reenvia a requisição. A API não tem uma chave para associá-la à primeira."
    }
  },
  {
    "label": "Reutiliza resultado",
    "tone": "result",
    "lane": "left",
    "returning": true,
    "caption": "Com a mesma chave, a API devolve o resultado anterior. Uma cobrança.",
    "charges": 1,
    "duration": 1900,
    "without": {
      "label": "Registra outra cobrança",
      "tone": "error",
      "lane": "right",
      "returning": false,
      "caption": "Sem deduplicação, a API processa o retry como um novo pagamento. Duas cobranças.",
      "charges": 2
    }
  }
];
