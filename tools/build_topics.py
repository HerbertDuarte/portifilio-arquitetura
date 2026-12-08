import argparse
import re
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw

from export_payment import ASSETS, BLUE, INK, LINE, MUTED, NAVY, PAPER, WHITE, draw_mark, font, save_video
from topics import TOPICS


DIST = ASSETS.parent
GROUPS = {"consistency": "Consistência", "resilience": "Resiliência", "observability": "Observabilidade"}
TONES = {"flow": "#a8bcff", "warn": "#ffb2a3", "success": "#83e5ca"}
STAGE_TIMES = (0, 2.5, 5, 7.5)
STAGE_DURATION = 2500
MEDIA = ASSETS / "topics"
VERSION = "catalogo"


def asset(name):
    return f"/assets/{name}?v={VERSION}"


def topic_url(topic):
    return f"/{topic.slug}/"


def build_catalog():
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
    index.write_text(updated, encoding="utf-8")


def build_page(topic, next_topic):
    directory = DIST / topic.slug
    directory.mkdir(exist_ok=True)
    basename = topic.slug if topic.slug == "idempotency" else f"topics/{topic.slug}"
    times = (0, 2.45, 4.9, 7.35, 10.15) if topic.slug == "idempotency" else STAGE_TIMES
    steps = "\n".join(
        f'''          <li>
            <h3>{escape(step.title)}</h3>
            <p>{escape(step.detail)}</p>
            <button type="button" data-seek="{time}" aria-label="Ver etapa {index} na animação" hidden>Ver etapa</button>
          </li>'''
        for index, (step, time) in enumerate(zip(topic.steps, times, strict=True), 1)
    )
    source_label, source_url = topic.source
    document = f"""<!doctype html>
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
      <figure class="topic-figure" id="animacao">
        <video data-topic-player width="720" height="900" muted loop playsinline controls preload="metadata" tabindex="-1"
               poster="{asset(basename + '.png')}" aria-label="Animação de {escape(topic.title)}" aria-describedby="cena-legenda">
          <source src="{asset(basename + '.mp4')}" type="video/mp4">
          <img src="{asset(basename + '.png')}" alt="Quadro inicial da animação de {escape(topic.title)}">
        </video>
        <div class="topic-downloads">
          <button class="button button-secondary" type="button" data-topic-toggle hidden>Reproduzir</button>
          <a class="button button-primary" href="{asset(basename + '.gif')}" download="{topic.slug}.gif">Baixar GIF</a>
          <a class="button button-secondary" href="{asset(basename + '.mp4')}" download="{topic.slug}.mp4">Baixar MP4</a>
        </div>
        <figcaption id="cena-legenda" class="sr-only">
          {escape(topic.question)} As etapas estão descritas na página.
        </figcaption>
      </figure>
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
        <section aria-labelledby="sequencia">
          <h2 id="sequencia">A cena por etapas</h2>
          <ol class="topic-steps">
{steps}
          </ol>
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
"""
    (directory / "index.html").write_text(document, encoding="utf-8")


def wrapped(draw, text, face, max_width):
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if draw.textlength(candidate, font=face) <= max_width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return "\n".join(lines)


HEADING = font("bold", 54)
PHASE = font("bold", 31)
BODY = font("regular", 26)
DETAIL = font("bold", 22)


def draw_scene(topic, step_index, progress):
    step = topic.steps[step_index]
    color = TONES[step.tone]
    image = Image.new("RGB", (720, 900), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((48, 45), GROUPS[topic.group], fill=BLUE, font=DETAIL)
    draw.multiline_text((45, 84), wrapped(draw, topic.title, HEADING, 630), fill=INK, font=HEADING, spacing=-1)
    draw.rounded_rectangle((44, 222, 676, 652), radius=24, fill=NAVY)
    draw.text((78, 259), step.title, fill=WHITE, font=PHASE, anchor="lm")

    levels = (355, 452, 549)
    draw.line((90, levels[0], 90, levels[-1]), fill=LINE, width=3)
    for index, (level, title, state) in enumerate(zip(levels, topic.actors, step.states, strict=True)):
        active = step.edge is not None and index in step.edge
        border = color if active else LINE
        draw.line((90, level, 119, level), fill=border, width=2)
        draw.ellipse((86, level - 4, 94, level + 4), fill=border)
        draw.rounded_rectangle((119, level - 34, 643, level + 34), radius=10, fill="#192643", outline=border, width=2)
        draw.text((139, level), title, fill=WHITE, font=DETAIL, anchor="lm")
        draw.text((623, level), state, fill=color if active else MUTED, font=DETAIL, anchor="rm")

    if step.edge is not None:
        origin, destination = (levels[actor] for actor in step.edge)
        position = round(origin + (destination - origin) * progress)
        draw.line((90, origin, 90, position), fill=color, width=4)
        direction = 1 if destination > origin else -1
        draw.polygon(((84, position - 6 * direction), (96, position - 6 * direction), (90, position + 4 * direction)), fill=color)

    for index in range(len(topic.steps)):
        x = 78 + 33 * index
        draw.rounded_rectangle((x, 614, x + 25, 619), radius=2, fill=BLUE if index == step_index else LINE)

    draw.multiline_text((48, 685), wrapped(draw, step.detail, BODY, 624), fill=INK, font=BODY, spacing=6)
    draw_mark(draw, 48, 823, 33)
    draw.text((92, 840), "Herbert Duarte  ·  Arquitetura em movimento", fill=INK, font=DETAIL, anchor="lm")
    return image


def scene_frames(topic):
    for index, step in enumerate(topic.steps):
        if step.edge is not None:
            for frame in range(8):
                progress = frame / 8
                eased = progress * progress * (3 - 2 * progress)
                yield draw_scene(topic, index, eased), 100
            yield draw_scene(topic, index, 1), STAGE_DURATION - 800
        else:
            yield draw_scene(topic, index, 1), STAGE_DURATION


def build_media(topic):
    draw_scene(topic, 0, .55).save(MEDIA / f"{topic.slug}.png", optimize=True)
    frames = list(scene_frames(topic))
    gif, durations = zip(*[(frame.quantize(colors=96), duration) for frame, duration in frames])
    gif[0].save(MEDIA / f"{topic.slug}.gif", save_all=True, append_images=gif[1:], duration=durations, loop=0, optimize=True)
    save_video(iter(frames), MEDIA / f"{topic.slug}.mp4")


def main():
    parser = argparse.ArgumentParser(description="Build the portfolio’s topic pages and illustrations.")
    parser.add_argument("--media", action="store_true", help="Regenerate GIFs, MP4s and still frames.")
    args = parser.parse_args()
    build_catalog()
    for index, topic in enumerate(TOPICS):
        build_page(topic, TOPICS[(index + 1) % len(TOPICS)])
    if args.media:
        MEDIA.mkdir(exist_ok=True)
        for topic in TOPICS[1:]:
            build_media(topic)
            print(topic.slug, flush=True)


if __name__ == "__main__":
    main()
