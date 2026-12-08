from html import escape
from pathlib import Path
import re

from topics import TOPICS
from topic_notes import NOTES


DIST = Path(__file__).resolve().parents[1] / "dist"
GROUPS = {"consistency": "Consistência", "resilience": "Resiliência", "observability": "Observabilidade"}
VERSION = "comparacoes"


def asset(name):
    return f"/assets/{name}?v={VERSION}"


def topic_url(topic):
    return f"/{topic.slug}/"


def media(topic, extension):
    name = topic.slug if topic.slug == "idempotency" else f"topics/{topic.slug}"
    return asset(f"{name}.{extension}")


def topic_player(topic):
    title = escape(topic.title)
    return f'''      <figure class="topic-figure" id="demonstracao">
        <video data-topic-player width="720" height="900" muted loop playsinline controls preload="metadata"
               poster="{media(topic, 'png')}" aria-label="Comparação de {title}" aria-describedby="cena-legenda">
          <source src="{media(topic, 'mp4')}" type="video/mp4">
          <img src="{media(topic, 'png')}" alt="Quadro da comparação de {title}">
        </video>
        <div class="topic-downloads">
          <button class="button button-secondary" type="button" data-topic-toggle hidden>Reproduzir</button>
          <a class="button button-primary" href="{media(topic, 'gif')}" download="{topic.slug}.gif">Baixar GIF</a>
          <a class="button button-secondary" href="{media(topic, 'mp4')}" download="{topic.slug}.mp4">Baixar MP4</a>
        </div>
        <figcaption id="cena-legenda" class="sr-only">A seção O que observar explica os dois cenários da comparação.</figcaption>
      </figure>'''


def build_home():
    index = DIST / "index.html"
    source = index.read_text(encoding="utf-8")
    links = []
    for topic in TOPICS:
        links.append(f'''          <a class="topic-card" data-topic="{topic.group}" href="{topic_url(topic)}">
            <span class="topic-preview" aria-hidden="true">
              <img src="{media(topic, 'png')}" alt="" width="720" height="900" loading="lazy" decoding="async">
              <video data-preview-src="{media(topic, 'mp4')}" muted loop playsinline preload="none" tabindex="-1"></video>
            </span>
            <span class="topic-meta">{GROUPS[topic.group]}</span>
            <span class="topic-text"><strong>{escape(topic.title)}</strong><span>{escape(topic.question)}</span></span>
          </a>''')
    catalog = '        <div class="topic-grid">\n' + "\n".join(links) + "\n        </div>"
    updated, count = re.subn(r'^        <div class="topic-(?:list|grid)">.*?^        </div>', catalog, source, flags=re.S | re.M)
    if count != 1:
        raise ValueError("Expected one topic list in the home page.")
    index.write_text(updated, encoding="utf-8")


def build_page(topic, next_topic):
    directory = DIST / topic.slug
    directory.mkdir(exist_ok=True)
    source_label, source_url = topic.source
    comparison, implementation = NOTES[topic.slug]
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
  <script src="{asset('topic.js')}" defer></script>
</head>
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
    <article class="frame topic-article">
      <div class="topic-intro">
        <p class="kicker"><span aria-hidden="true"></span> {GROUPS[topic.group]}</p>
        <h1>{escape(topic.title)}</h1>
        <p class="topic-question">{escape(topic.question)}</p>
        <p class="topic-lead">{escape(topic.intro)}</p>
      </div>
{topic_player(topic)}
      <div class="topic-explanation">
        <section aria-labelledby="comparacao">
          <h2 id="comparacao">O que observar no vídeo</h2>
          <p>{escape(comparison)}</p>
        </section>
        <section aria-labelledby="aplicar">
          <h2 id="aplicar">Como aplicar</h2>
          <p>{escape(topic.use)}</p>
          <p>{escape(implementation)}</p>
        </section>
        <section aria-labelledby="limites">
          <h2 id="limites">O que considerar</h2>
          <p>{escape(topic.tradeoff)}</p>
          <p class="topic-source"><strong>Artigo:</strong> <a href="{escape(source_url)}">{escape(source_label)}</a></p>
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
