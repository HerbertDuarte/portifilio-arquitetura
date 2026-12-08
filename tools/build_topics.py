from html import escape
from pathlib import Path
import re

from topics import TOPICS


DIST = Path(__file__).resolve().parents[1] / "dist"
GROUPS = {"consistency": "Consistência", "resilience": "Resiliência", "observability": "Observabilidade"}
VERSION = "video-continuo"


def asset(name):
    return f"/assets/{name}?v={VERSION}"


def topic_url(topic):
    return f"/{topic.slug}/"


def payment_player():
    return f'''      <figure class="topic-figure" id="demonstracao">
        <video data-topic-player width="720" height="900" muted loop playsinline controls preload="metadata"
               poster="{asset('idempotency.png')}" aria-label="Comparação de idempotência" aria-describedby="cena-legenda">
          <source src="{asset('idempotency.mp4')}" type="video/mp4">
          <img src="{asset('idempotency.png')}" alt="O fluxo sem chave termina com duas cobranças e o fluxo com chave termina com uma.">
        </video>
        <div class="topic-downloads">
          <button class="button button-secondary" type="button" data-topic-toggle hidden>Reproduzir</button>
          <a class="button button-primary" href="{asset('idempotency.gif')}" download="idempotency.gif">Baixar GIF</a>
          <a class="button button-secondary" href="{asset('idempotency.mp4')}" download="idempotency.mp4">Baixar MP4</a>
        </div>
        <figcaption id="cena-legenda" class="sr-only">Nos dois fluxos, a primeira cobrança é registrada e a resposta se perde. A segunda tentativa cria outra cobrança no fluxo sem chave. No outro fluxo, o pacote carrega a mesma chave e a API retorna a cobrança registrada.</figcaption>
      </figure>'''


def build_home():
    index = DIST / "index.html"
    source = index.read_text(encoding="utf-8")
    links = []
    for number, topic in enumerate(TOPICS, 1):
        links.append(f'''          <a class="topic topic-link" data-topic="{topic.group}" href="{topic_url(topic)}">
            <span class="topic-index" aria-hidden="true">{number:02}</span>
            <span class="topic-text"><strong>{escape(topic.title)}</strong><span>{escape(topic.question)}</span></span>
            <span class="topic-meta"><span class="topic-label">{GROUPS[topic.group]}</span></span>
          </a>''')
    catalog = '        <div class="topic-list">\n' + "\n".join(links) + "\n        </div>"
    updated, count = re.subn(r'^        <div class="topic-list">.*?^        </div>', catalog, source, flags=re.S | re.M)
    if count != 1:
        raise ValueError("Expected one topic list in the home page.")
    updated, count = re.subn(
        r'      <!-- video:start -->.*?      <!-- video:end -->',
        f'      <!-- video:start -->\n{payment_player()}\n      <!-- video:end -->',
        updated,
        flags=re.S,
    )
    if count != 1:
        raise ValueError("Expected one video block in the home page.")
    index.write_text(updated, encoding="utf-8")


def build_page(topic, next_topic):
    directory = DIST / topic.slug
    directory.mkdir(exist_ok=True)
    has_video = topic.slug == "idempotency"
    figure = payment_player() if has_video else ""
    player_script = f'  <script src="{asset("topic.js")}" defer></script>\n' if has_video else ""
    layout = "topic-article" if has_video else "topic-article topic-article--reading"
    source_label, source_url = topic.source
    document = f'''<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f7f8fc">
  <meta name="author" content="Herbert Duarte">
  <meta name="description" content="{escape(topic.intro)}">
  <title>{escape(topic.title)} | Herbert Duarte</title>
  <link rel="icon" href="/assets/marca.png" type="image/png">
  <link rel="stylesheet" href="{asset('site.css')}">
  <link rel="stylesheet" href="{asset('topic.css')}">
{player_script}</head>
<body>
  <a class="skip-link" href="#principal">Ir para o conteúdo</a>
  <header class="site-header">
    <div class="frame header-inner">
      <a class="brand" href="/" aria-label="Herbert Duarte, início">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <span>Herbert Duarte</span>
      </a>
      <nav aria-label="Navegação principal"><a class="header-action" href="/#catalogo">Catálogo de estudos</a></nav>
    </div>
  </header>
  <main id="principal">
    <article class="frame {layout}">
      <div class="topic-intro">
        <p class="kicker"><span aria-hidden="true"></span> {GROUPS[topic.group]}</p>
        <h1>{escape(topic.title)}</h1>
        <p class="topic-question">{escape(topic.question)}</p>
        <p class="topic-lead">{escape(topic.intro)}</p>
      </div>
{figure}
      <div class="topic-explanation">
        <section aria-labelledby="aplicar">
          <h2 id="aplicar">Como aplicar</h2>
          <p>{escape(topic.use)}</p>
        </section>
        <section aria-labelledby="limites">
          <h2 id="limites">O que considerar</h2>
          <p>{escape(topic.tradeoff)}</p>
          <p class="topic-source"><a href="{escape(source_url)}">{escape(source_label)}</a></p>
        </section>
      </div>
      <nav class="topic-navigation" aria-label="Continuar explorando">
        <a href="/#catalogo">Voltar ao catálogo</a>
        <a href="{topic_url(next_topic)}">Próximo tema · {escape(next_topic.title)}</a>
      </nav>
    </article>
  </main>
  <footer class="site-footer frame">
    <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>Herbert Duarte</a>
    <a href="/#catalogo">Catálogo de estudos</a>
  </footer>
</body>
</html>
'''
    (directory / "index.html").write_text(document, encoding="utf-8")


def main():
    build_home()
    for index, topic in enumerate(TOPICS):
        build_page(topic, TOPICS[(index + 1) % len(TOPICS)])


if __name__ == "__main__":
    main()
