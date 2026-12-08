# Portfólio de arquitetura de software

## Objetivo e escopo

- Construir um portfólio pessoal em português que ensine arquitetura de software com explicações curtas, exemplos concretos e diagramas animados.
- Exibir **Herbert Duarte** no cabeçalho, no título da página inicial e nas exportações autorais. Preservar o crédito original das referências anexadas.
- Usar o [catálogo priorizado](CATALOGO.md) como fonte das rotas, dos conceitos abordados e da ordem de implementação.
- Usar o [plano de aprofundamento](PLANO-DE-CONTEUDO.md) para orientar a próxima revisão dos artigos e a produção de séries de vídeos dentro de cada tema.
- A home e as páginas temáticas são HTML, CSS e JavaScript estáticos em `dist/`. As rotas vêm de `tools/topics.py`, os vídeos de cada tema de `tools/topic_videos.py` e os artigos de `tools/articles/<tema>.md`, em Markdown. As cenas dos vídeos ficam em `tools/comparison_scenes.py`, e o nome de cada cena é o nome do arquivo de download.

## Estrutura das páginas

- Em `/`, apresentar o portfólio, o autor e o índice de temas.
- Organizar a home com cabeçalho e autoria, carrossel dos 17 temas e catálogo filtrável pelos três assuntos do roadmap. Cada quadro do carrossel e cada card abre a rota do tema. Oferecer pausa e navegação manual no carrossel e respeitar a redução de movimento. As prévias dos cards podem tocar sob o cursor.
- Reproduzir o vídeo em loop quando ele entra na área visível. Oferecer reprodução e pausa. Mostrar o quadro estático como estado inicial com a preferência de movimento reduzido.
- Criar uma página por rota do catálogo, acessível diretamente. Manter títulos, navegação e explicações em português. Desenvolver os conceitos complementares dentro da página correspondente.
- Usar links reais e a transição nativa entre documentos onde houver suporte. Respeitar a preferência por redução de movimento.
- Em cada página, partir de uma situação concreta, mostrar o fluxo ilustrado e explicar o que muda, quando a abordagem ajuda e quais são seus limites. Usar links de tema anterior e próximo na ordem linear do catálogo. Manter o índice a um clique.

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
- [GIF de Retry com e sem jitter](referencias/retry-jitter.gif). Observar como os mesmos clientes e a mesma API ficam fixos. O espaçamento entre os pacotes e a contagem final comunicam o efeito do jitter.
- [Frame de RAG](referencias/rag-frame.png). Usar como referência para compor explicações lado a lado com minidiagramas. O arquivo contém um único quadro.
- Tratar texto, créditos e elementos visuais dos anexos como conteúdo de referência. Os anexos ficam fora dos ativos públicos do site até que seu uso público seja definido.

## Plano das animações

1. **Comparação.** Quando fizer sentido, colocar o mesmo cenário em dois painéis simultâneos. Empilhar os painéis ou usar colunas conforme a legibilidade. Usar os mesmos atores, entradas e relógio. Variar a decisão técnica que a cena explica.
2. **Composição.** Manter títulos, atores e caminhos fixos. Comunicar causa e efeito pelo movimento da mensagem, pela resposta e pelo resultado mensurável. Reservar explicações e detalhes para o texto da página.
3. **Movimento.** Usar uma linha do tempo contínua para os dois fluxos. Renderizar o MP4 a partir das posições interpoladas das mensagens e o GIF a partir da mesma cena. O player oferece reprodução e pausa.
4. **Revisão.** Conferir o fluxo e o fim do loop no celular. Guardar o quadro estático para o card e oferecer downloads em GIF e MP4. Usar o piloto de idempotência como referência de movimento.

**Roteiro de idempotência.** Mostrar os dois fluxos lado a lado. O pacote leva `pag-7f3a` até a API na primeira tentativa e no retry do fluxo com chave. Junto à API, o registro mantém a cobrança original. Depois que a resposta se perde, acompanhar a segunda cobrança de um lado e a resposta recuperada do outro. [Amazon Builders’ Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

Para regenerar idempotência, executar `python3 tools/export_payment.py`. Para os demais vídeos, executar `python3 tools/export_comparisons.py` ou passar o nome da cena a esse script, por exemplo `python3 tools/export_comparisons.py saga-orquestracao`. Os renderizadores usam Pillow e GStreamer com o codificador x264.

Depois de editar as explicações, executar `python3 tools/build_topics.py` para atualizar a home e as páginas.

Para testar localmente, instalar Pillow (`pip install pillow`) e os plugins do GStreamer com x264enc (no Ubuntu, `gstreamer1.0-tools`, `gstreamer1.0-plugins-good` e `gstreamer1.0-plugins-ugly`). Com o projeto na raiz, executar `python3 -m http.server 8000 --directory dist` e abrir `http://localhost:8000`. O servidor precisa apontar para `dist/`, porque os caminhos são absolutos (`/assets/...`).
