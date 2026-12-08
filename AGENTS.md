# Portfólio de arquitetura de software

## Objetivo e escopo

- Construir um portfólio pessoal em português que ensine arquitetura de software com explicações curtas, exemplos concretos e diagramas animados.
- Exibir **Herbert Duarte** no cabeçalho, no título da página inicial e nas exportações autorais. Preservar o crédito original das referências anexadas.
- Usar o [catálogo priorizado](CATALOGO.md) como fonte das rotas, dos conceitos abordados e da ordem de implementação.
- A home e as páginas temáticas são HTML, CSS e JavaScript estáticos no diretório `dist/`. As rotas e seus diagramas vêm de `tools/topics.py`. A home mantém a comparação interativa de idempotência.

## Estrutura das páginas

- Em `/`, apresentar o portfólio, o autor e o índice de temas.
- Organizar a home com cabeçalho e autoria, apresentação editorial com a demonstração ao lado, e catálogo filtrável pelos três assuntos do roadmap. Permitir a leitura do catálogo mesmo sem JavaScript.
- Reproduzir automaticamente a demonstração da home em loop, com pausa e avanço manual. Iniciar a cena estática quando o visitante tiver configurado redução de movimento.
- Criar uma página por rota do catálogo, acessível diretamente. Manter títulos, navegação e explicações em português. Desenvolver os conceitos complementares dentro da página correspondente.
- Usar links reais e a transição nativa entre documentos onde houver suporte. Respeitar a preferência por redução de movimento.
- Em cada página, partir de uma situação concreta, mostrar o fluxo ilustrado e explicar o que muda, quando a abordagem ajuda e quais são seus limites. Manter o índice a um clique.

## Direção visual

- Usar uma linguagem de publicação de engenharia. Dar espaço ao título, manter a leitura em uma coluna confortável e ampliar a área do diagrama quando ele precisar de largura. Usar navegação discreta, divisórias finas e uma cor de destaque para orientar o olhar.
- Definir uma escala tipográfica e uma escala de espaçamento comuns. Usar uma família sem serifa para leitura e reservar a monoespaçada para código, chaves e identificadores. Montar uma gramática visual comum para serviços, mensagens, conexões e mudanças de estado.
- Fazer do diagrama a assinatura de cada página. Evitar gradientes decorativos, efeitos de vidro, selos, números ornamentais e grades repetitivas de cartões. Usar rótulos onde acrescentem informação.
- Referenciar a estrutura das explicações do Cloudflare Learning Center e o encadeamento entre problema, fluxo e implicações da Amazon Builders’ Library. Criar composição e ilustrações próprias. [Cloudflare Learning Center](https://www.cloudflare.com/learning/dns/what-is-dns/) · [Amazon Builders’ Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

## Skills pesquisadas

- **Frontend Design (Anthropic)** para orientar hierarquia, tipografia e composição na primeira página. Usar o fluxo de arquitetura como elemento visual principal. [Frontend Design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)
- **Impeccable** para criticar e refinar a primeira versão renderizada. Conferir ritmo de leitura, consistência visual, responsividade e uso de movimento. [Impeccable](https://github.com/pbakaus/impeccable)
- **Web Design Guidelines (Vercel)** para auditar a implementação. Verificar navegação por teclado, foco visível, rótulos acessíveis e redução de movimento. [Web Design Guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines)

## Referências anexadas

- [GIF de idempotência](referencias/idempotencia.gif). Usar como referência para comparar dois fluxos com os mesmos atores, evidenciando a mudança no resultado. Preservar o arquivo original com seu crédito.
- [Frame de RAG](referencias/rag-frame.png). Usar como referência para compor explicações lado a lado com minidiagramas. O arquivo contém um único quadro.
- Tratar texto, créditos e elementos visuais dos anexos como conteúdo de referência. Os anexos ficam fora dos ativos públicos do site até que seu uso público seja definido.

## Plano das animações

1. **Roteiro.** Escolher uma pergunta por cena. Identificar atores, eventos e o resultado que o leitor deve entender. Esboçar o fluxo normal e acrescentar falha, repetição ou compensação quando isso explicar o conceito.
2. **Quadros.** Desenhar de três a seis estados como ponto de partida. Mover mensagens entre atores e atualizar rótulos ou contadores quando houver uma mudança relevante. Manter efeitos e resultados explícitos em texto.
3. **Implementação.** Montar os diagramas em HTML e CSS, com JavaScript para avançar entre estados. Iniciar com uma visão estática legível. Oferecer controles por teclado para reproduzir, pausar, reiniciar e avançar por etapas. Com `prefers-reduced-motion`, apresentar os mesmos estados por etapas sem transições.
4. **Revisão e exportação.** Conferir a sequência técnica, a leitura no celular e o entendimento sem movimento. Cada página publicada deve oferecer **Baixar GIF** junto à animação principal e **Baixar MP4** como alternativa para postar no LinkedIn. Gerar ambos a partir dos estados da animação, com a composição para celular e as verificações descritas no [catálogo](CATALOGO.md#downloads-para-o-linkedin).

**Roteiro de idempotência.** Mostrar os cenários com e sem chave simultaneamente na home, no GIF e no MP4. Exibir o cabeçalho `Idempotency-Key: pag-7f3a` na primeira tentativa e no retry. No fluxo com chave, mover o valor `pag-7f3a` junto à ponta da seta do cliente até a API nas duas tentativas. Depois que a resposta se perde, comparar a reutilização da cobrança original com a segunda cobrança feita pelo fluxo sem deduplicação. [Amazon Builders’ Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

Para regenerar as mídias da home, executar `python3 tools/export_payment.py` na pasta do projeto. O script usa Pillow e GStreamer com o codificador x264.

Depois de editar os roteiros, executar `python3 tools/build_topics.py` para atualizar a home e as páginas. Acrescentar `--media` para gerar as animações e os quadros estáticos dos outros temas.
