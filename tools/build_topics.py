from html import escape
from pathlib import Path
import json
import re

from topics import TOPICS
from topic_videos import VIDEOS


DIST = Path(__file__).resolve().parents[1] / "dist"
GROUPS = {"consistency": "Consistência", "resilience": "Resiliência", "observability": "Observabilidade"}
VERSION = "series-por-video"

ARTICLES_DIR = Path(__file__).resolve().parent / "articles"
INLINE_CODE = re.compile(r"`([^`]+)`")
INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")


def inline(text):
    text = INLINE_BOLD.sub(lambda m: f"<strong>{m.group(1)}</strong>", escape(text))
    return INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", text)


def parse_table(rows):
    cells = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
    header, body = cells[0], [r for r in cells[2:]]
    return ("table", header, body)


def load_article(slug):
    """Read articles/<slug>.md: '## ' starts a section, '### ' a subsection, 'Artigo: rótulo | url' a reference."""
    sections, sources = [], []
    heading, blocks = None, []
    paragraph, items, table, code, in_code = [], [], [], [], False

    def flush():
        nonlocal paragraph, items, table
        if paragraph:
            blocks.append(("p", " ".join(paragraph)))
            paragraph = []
        if items:
            blocks.append(("list", items))
            items = []
        if table:
            blocks.append(parse_table(table))
            table = []

    def close_section():
        nonlocal heading, blocks
        flush()
        if heading is not None:
            sections.append((heading, blocks))
        blocks = []

    for raw in (ARTICLES_DIR / f"{slug}.md").read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if in_code:
            if line.startswith("```"):
                blocks.append(("code", "\n".join(code)))
                code, in_code = [], False
            else:
                code.append(raw)
            continue
        if line.startswith("```"):
            flush()
            in_code = True
        elif line.startswith("## "):
            close_section()
            heading = line[3:].strip()
        elif line.startswith("### "):
            flush()
            blocks.append(("h4", line[4:].strip()))
        elif line.startswith("Artigo: "):
            label, url = (part.strip() for part in line[len("Artigo: "):].split("|", 1))
            sources.append((label, url))
        elif line.startswith("- "):
            flush()
            items.append(line[2:].strip())
        elif line.startswith("|"):
            if paragraph or items:
                flush()
            table.append(line)
        elif not line:
            flush()
        else:
            if items or table:
                flush()
            paragraph.append(line.strip())
    close_section()
    return {"sections": sections, "sources": sources}


def asset(name):
    return f"/assets/{name}?v={VERSION}"


def topic_url(topic):
    return f"/{topic.slug}/"


def entry(topic):
    return VIDEOS[topic.slug][0]


def media(video, extension):
    return asset(f"topics/{video.slug}.{extension}")


def home_carousel():
    topic = TOPICS[0]
    video = entry(topic)
    return f'''      <div class="hero-carousel" role="region" aria-roledescription="carrossel" aria-label="Temas do catálogo" data-carousel>
        <div class="carousel-controls" data-carousel-controls hidden>
          <button type="button" data-carousel-toggle>Pausar</button>
          <button type="button" data-carousel-previous aria-label="Tema anterior no carrossel">Anterior</button>
          <button type="button" data-carousel-next aria-label="Próximo tema no carrossel">Próximo</button>
          <span class="carousel-position" data-carousel-position aria-hidden="true">01 / {len(TOPICS)}</span>
        </div>
        <div role="group" aria-roledescription="slide" aria-label="{escape(topic.title)}, 1 de {len(TOPICS)}" data-carousel-slide>
          <a class="carousel-link" href="{topic_url(topic)}#{video.slug}" data-carousel-link>
            <span class="carousel-art" data-carousel-art>
              <img src="{media(video, 'png')}" alt="" width="720" height="900" decoding="async">
            </span>
            <strong class="carousel-label" data-carousel-title>{escape(topic.title)}</strong>
          </a>
        </div>
      </div>'''


def build_home():
    index = DIST / "index.html"
    source = index.read_text(encoding="utf-8")
    links = []
    for topic in TOPICS:
        video = entry(topic)
        links.append(f'''          <a class="topic-card" data-topic="{topic.group}" href="{topic_url(topic)}">
            <span class="topic-preview" aria-hidden="true">
              <img src="{media(video, 'png')}" alt="" width="720" height="900" loading="lazy" decoding="async">
              <video data-preview-src="{media(video, 'mp4')}" muted loop playsinline preload="none" tabindex="-1"></video>
            </span>
            <span class="topic-meta">{GROUPS[topic.group]}</span>
            <span class="topic-text"><strong>{escape(topic.title)}</strong><span>{escape(topic.question)}</span></span>
          </a>''')
    catalog = '        <div class="topic-grid">\n' + "\n".join(links) + "\n        </div>"
    updated, count = re.subn(r'^        <div class="topic-(?:list|grid)">.*?^        </div>', catalog, source, flags=re.S | re.M)
    if count != 1:
        raise ValueError("Expected one topic list in the home page.")
    carousel, count = re.subn(r'^      <!-- carousel:start -->.*?^      <!-- carousel:end -->',
                               f'      <!-- carousel:start -->\n{home_carousel()}\n      <!-- carousel:end -->',
                               updated, flags=re.S | re.M)
    if count != 1:
        raise ValueError("Expected one carousel in the home page.")
    index.write_text(carousel, encoding="utf-8")


def player(topic, video, number):
    title = escape(video.title)
    return f'''        <figure class="topic-figure">
          <video data-topic-player width="720" height="900" muted loop playsinline controls preload="metadata"
                 poster="{media(video, 'png')}" aria-label="Vídeo {number}: {title}" aria-describedby="{video.slug}-descricao">
            <source src="{media(video, 'mp4')}" type="video/mp4">
            <img src="{media(video, 'png')}" alt="Quadro do vídeo: {title}">
          </video>
          <div class="topic-downloads">
            <button class="button button-secondary" type="button" data-topic-toggle hidden>Reproduzir</button>
            <a class="button button-primary" href="{media(video, 'gif')}" download="{video.slug}.gif">Baixar GIF</a>
            <a class="button button-secondary" href="{media(video, 'mp4')}" download="{video.slug}.mp4">Baixar MP4</a>
          </div>
        </figure>'''


def video_section(topic, video, number):
    return f'''      <section class="topic-video" id="{video.slug}" aria-labelledby="{video.slug}-titulo">
        <div class="topic-video-text">
          <p class="video-number">Vídeo {number}</p>
          <h2 id="{video.slug}-titulo">{escape(video.title)}</h2>
          <p class="video-question">{escape(video.question)}</p>
          <p id="{video.slug}-descricao">{escape(video.watch)}</p>
          <p class="video-result"><strong>Resultado verificável.</strong> {escape(video.result)}</p>
        </div>
{player(topic, video, number)}
      </section>'''


def block_html(block):
    if isinstance(block, str):
        return f"<p>{inline(block)}</p>"
    kind = block[0]
    if kind == "p":
        return f"<p>{inline(block[1])}</p>"
    if kind == "h4":
        return f"<h4>{escape(block[1])}</h4>"
    if kind == "list":
        items = "".join(f"<li>{inline(item)}</li>" for item in block[1])
        return f"<ul>{items}</ul>"
    if kind == "code":
        return f"<pre><code>{escape(block[1])}</code></pre>"
    if kind == "table":
        head = "".join(f"<th scope=\"col\">{inline(h)}</th>" for h in block[1])
        rows = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in block[2])
        return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    raise ValueError(kind)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower().translate(str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc"))).strip("-")


def article_html(topic):
    article = load_article(topic.slug)
    parts, used = [], set()
    for heading, blocks in article["sections"]:
        section_id = slugify(heading)
        while section_id in used:
            section_id += "-2"
        used.add(section_id)
        body = "\n".join(block_html(b) for b in blocks)
        parts.append(f'''        <section class="article-section" aria-labelledby="{section_id}">
          <h3 id="{section_id}">{escape(heading)}</h3>
          {body}
        </section>''')
    sources = "".join(f'<p class="topic-source"><strong>Artigo:</strong> <a href="{escape(url)}">{escape(label)}</a></p>'
                      for label, url in article["sources"])
    return "\n".join(parts), sources


def navigation_link(topic, direction):
    if topic is None:
        return '<a class="button button-secondary" href="/#catalogo">Voltar ao catálogo</a>'
    label = "Tema anterior" if direction == "prev" else "Próximo tema"
    return f'<a class="button button-secondary" href="{topic_url(topic)}" rel="{direction}">{label} · {escape(topic.title)}</a>'


def build_page(topic, previous_topic, next_topic):
    directory = DIST / topic.slug
    directory.mkdir(exist_ok=True)
    videos = VIDEOS[topic.slug]
    sections = "\n".join(video_section(topic, video, number) for number, video in enumerate(videos, 1))
    index_items = "".join(f'<li><a href="#{v.slug}">{escape(v.title)}</a></li>' for v in videos)
    index = (f'<nav class="topic-index" aria-label="Neste tema"><p class="index-label">Vídeos</p>'
             f'<ol>{index_items}</ol><a href="#artigo">Artigo</a></nav>') if len(videos) > 1 else \
            '<nav class="topic-index" aria-label="Neste tema"><a href="#artigo">Ler o artigo</a></nav>'
    body, sources = article_html(topic)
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
  <script src="{asset('search.js')}" defer></script>
</head>
<body>
  <a class="skip-link" href="#principal">Ir para o conteúdo</a>
  <header class="site-header">
    <div class="frame header-inner">
      <a class="brand" href="/" aria-label="Herbert Duarte, início">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <span>Herbert Duarte</span>
      </a>
      <nav aria-label="Navegação principal"><a class="header-action" href="/#catalogo">Catálogo de estudos</a><button type="button" class="search-trigger" data-search-open aria-keyshortcuts="Control+K Meta+K">Buscar <kbd>Ctrl K</kbd></button></nav>
    </div>
  </header>
  <main id="principal">
    <article class="frame topic-article">
      <header class="topic-intro">
        <p class="kicker"><span aria-hidden="true"></span> {GROUPS[topic.group]}</p>
        <h1>{escape(topic.title)}</h1>
        <p class="topic-question">{escape(topic.question)}</p>
        <p class="topic-lead">{escape(topic.intro)}</p>
        {index}
      </header>
{sections}
      <section class="topic-body" id="artigo" aria-labelledby="artigo-titulo">
        <h2 id="artigo-titulo">Artigo</h2>
{body}
        <div class="topic-sources">{sources}</div>
      </section>
      <nav class="topic-navigation" aria-label="Continuar explorando">
        {navigation_link(previous_topic, "prev")}
        {navigation_link(next_topic, "next")}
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


def build_search_index():
    entries = [
        {
            "title": topic.title,
            "question": topic.question,
            "intro": topic.intro,
            "group": GROUPS[topic.group],
            "url": topic_url(topic),
            "videos": [video.title for video in VIDEOS[topic.slug]],
        }
        for topic in TOPICS
    ]
    (DIST / "assets" / "search-index.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    build_home()
    build_search_index()
    for index, topic in enumerate(TOPICS):
        previous = TOPICS[index - 1] if index > 0 else None
        following = TOPICS[index + 1] if index + 1 < len(TOPICS) else None
        build_page(topic, previous, following)


if __name__ == "__main__":
    main()
