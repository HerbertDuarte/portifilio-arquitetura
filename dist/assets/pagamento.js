window.paymentScene = {
  "key": "pag-7f3a",
  "motionDuration": 810,
  "fadeDuration": 320,
  "steps": [
    {
      "label": "POST /pagamentos",
      "tone": "request",
      "lane": "left",
      "caption": "O cliente envia um pedido de pagamento nos dois cenários.",
      "keyNote": "Idempotency-Key: {key}",
      "carriesKey": true,
      "charges": 0,
      "duration": 1600,
      "without": { "keyNote": "Idempotency-Key: ausente", "carriesKey": false }
    },
    {
      "label": "Cria a cobrança #01",
      "tone": "request",
      "lane": "right",
      "caption": "O pagamento é registrado. No fluxo com chave, a API associa a cobrança à chave.",
      "keyNote": "Chave registrada: {key}",
      "charges": 1,
      "duration": 1600,
      "without": { "keyNote": "" }
    },
    {
      "label": "Resposta perdida",
      "tone": "error",
      "lane": "left",
      "returning": true,
      "caption": "A cobrança foi feita, mas o cliente não recebeu a confirmação.",
      "charges": 1,
      "duration": 1600
    },
    {
      "label": "Retry · POST /pagamentos",
      "tone": "request",
      "lane": "left",
      "caption": "O cliente tenta de novo. No fluxo com chave, ele reenvia o mesmo valor.",
      "keyNote": "Idempotency-Key: {key}",
      "carriesKey": true,
      "charges": 1,
      "duration": 2100,
      "without": { "keyNote": "Idempotency-Key: ausente", "carriesKey": false }
    },
    {
      "label": "Devolve a cobrança #01",
      "tone": "result",
      "lane": "left",
      "returning": true,
      "caption": "A mesma chave recupera a cobrança #01. Sem deduplicação, o retry cria a cobrança #02.",
      "keyNote": "Chave encontrada: {key}",
      "charges": 1,
      "duration": 3100,
      "without": {
        "label": "Cria a cobrança #02",
        "tone": "duplicate",
        "lane": "right",
        "returning": false,
        "keyNote": "",
        "charges": 2
      }
    }
  ]
};
