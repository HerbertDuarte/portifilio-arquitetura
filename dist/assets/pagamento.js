window.paymentScene = {
  "key": "pag-7f3a",
  "motionDuration": 810,
  "fadeDuration": 320,
  "steps": [
    {
      "tone": "request",
      "lane": "left",
      "caption": "O cliente envia POST /pagamentos.",
      "carriesKey": true,
      "charges": 0,
      "duration": 2450,
      "without": { "carriesKey": false }
    },
    {
      "tone": "request",
      "lane": "right",
      "caption": "A API registra a cobrança #01 nos dois fluxos.",
      "charges": 1,
      "duration": 2450
    },
    {
      "tone": "error",
      "lane": "left",
      "returning": true,
      "caption": "A resposta se perde. O cliente não sabe se o pagamento passou.",
      "charges": 1,
      "duration": 2450
    },
    {
      "tone": "request",
      "lane": "left",
      "caption": "O cliente tenta de novo. No fluxo com chave, ele envia o mesmo valor.",
      "carriesKey": true,
      "charges": 1,
      "duration": 2800,
      "without": { "carriesKey": false }
    },
    {
      "label": "Reutiliza a cobrança #01",
      "tone": "result",
      "lane": "left",
      "returning": true,
      "caption": "A mesma chave recupera a cobrança #01. Sem deduplicação, o retry cria a cobrança #02.",
      "charges": 1,
      "duration": 3100,
      "without": {
        "label": "Nova cobrança #02",
        "tone": "duplicate",
        "lane": "right",
        "returning": false,
        "charges": 2
      }
    }
  ]
};
