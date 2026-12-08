"""Render the payment scene as a LinkedIn-ready GIF and H.264 MP4."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parents[1] / "dist" / "assets"
WIDTH, HEIGHT = 720, 900
FPS = 24
PAPER, INK, BLUE = "#f7f8fc", "#14192b", "#284bed"
NAVY, GRID, LINE = "#10182f", "#151f39", "#354565"
WHITE, MUTED = "#f6f8ff", "#b5c4e5"
COLORS = {"request": "#a8bcff", "error": "#ffb2a3", "result": "#83e5ca"}
ACTOR_X = (160, 360, 560)


def font(weight, size):
    return ImageFont.truetype(ASSETS / f"space-grotesk-{weight}.ttf", size)


HEADING = font("bold", 62)
SUBHEADING = font("bold", 29)
TEXT = font("regular", 25)
LABEL = font("bold", 21)


def draw_mark(draw, x, y, size):
    draw.rounded_rectangle((x, y, x + size - 1, y + size - 1), radius=size // 6, fill=BLUE)
    left, right = x + size * .23, x + size * .77
    for start, end, row in [(left, x + size * .56, .34), (left, right, .50), (x + size * .44, right, .66)]:
        draw.line((start, y + size * row, end, y + size * row), fill=WHITE, width=max(2, size // 13))


def description(draw, text, x, y, width):
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=TEXT) > width:
            draw.text((x, y), line, font=TEXT, fill=MUTED)
            y += 30
            line = word
        else:
            line = candidate
    draw.text((x, y), line, font=TEXT, fill=MUTED)


def arrow(draw, step, y, progress):
    lane = 0 if step["lane"] == "left" else 1
    start, end = ACTOR_X[lane], ACTOR_X[lane + 1]
    if step.get("returning"):
        start, end = end, start
    current = round(start + (end - start) * progress)
    direction = 1 if end > start else -1
    tone = step["tone"]
    color = COLORS[tone]
    if tone == "error" and step.get("returning"):
        for point in range(start, current, 15 * direction):
            tip = min(point + 8, current) if direction == 1 else max(point - 8, current)
            draw.line((point, y, tip, y), fill=color, width=2)
    else:
        draw.line((start, y, current, y), fill=color, width=2)
    draw.line((current - direction * 8, y - 6, current, y, current - direction * 8, y + 6), fill=color, width=2)
    draw.text(((start + end) / 2, y - 12), step["label"], font=LABEL, fill=color, anchor="ms", stroke_width=2, stroke_fill=GRID)


def render(steps, current, progress=1, compare=False):
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((48, 57), "Idempotência", font=SUBHEADING, fill=BLUE)
    draw.multiline_text((44, 105), "O pagamento foi\nduas vezes?", font=HEADING, fill=INK, spacing=-4)
    draw.rounded_rectangle((44, 280, 676, 767), radius=24, fill=NAVY)
    step = steps[current]

    if compare:
        description(draw, step["caption"], 76, 328, 570)
        for index, (label, count, tone) in enumerate([("Sem deduplicação", "02", "error"), ("Com a mesma chave", "01", "result")]):
            y = 451 + index * 130
            draw.rounded_rectangle((76, y, 644, y + 100), radius=14, fill=GRID, outline=LINE, width=2)
            draw.text((100, y + 50), label, font=SUBHEADING, fill=WHITE, anchor="lm")
            draw.text((618, y + 39), count, font=SUBHEADING, fill=COLORS[tone], anchor="rm")
            draw.text((618, y + 69), "cobranças" if index == 0 else "cobrança", font=LABEL, fill=MUTED, anchor="rm")
    else:
        charge_label = "cobrança" if step["charges"] == 1 else "cobranças"
        draw.text((76, 326), "Sem chave de idempotência", font=LABEL, fill=MUTED, anchor="lm")
        draw.text((644, 326), f"{step['charges']:02} {charge_label}", font=SUBHEADING, fill=COLORS[step["tone"]], anchor="rm")
        draw.rounded_rectangle((76, 368, 644, 640), radius=14, fill=GRID, outline=LINE, width=2)
        for x, actor in zip(ACTOR_X, ("Cliente", "API", "Cobrança")):
            draw.line((x, 413, x, 625), fill=LINE, width=2)
            draw.rounded_rectangle((x - 62, 384, x + 62, 418), radius=6, fill="#253354", outline=LINE)
            draw.text((x, 400), actor, font=LABEL, fill=WHITE, anchor="mm")
        for index, visible_step in enumerate(steps[: current + 1]):
            arrow(draw, visible_step, 465 + index * 36, progress if index == current else 1)
        description(draw, step["caption"], 76, 666, 565)

    draw_mark(draw, 50, 811, 33)
    draw.text((95, 827), "Herbert Duarte  ·  Arquitetura em movimento", font=TEXT, fill=INK, anchor="lm")
    return image


def save_video(frames, durations):
    pipeline = [
        "gst-launch-1.0", "-q", "fdsrc", "!", "rawvideoparse", "format=rgb",
        f"width={WIDTH}", f"height={HEIGHT}", f"framerate={FPS}/1", "!",
        "videoconvert", "!", "video/x-raw,format=I420", "!", "x264enc",
        "speed-preset=fast", "key-int-max=24", "bitrate=700", "option-string=nal-hrd=cbr",
        "!", "video/x-h264,stream-format=avc,alignment=au", "!", "mp4mux", "faststart=true", "!",
        "filesink", f"location={ASSETS / 'idempotency.mp4'}",
    ]
    with subprocess.Popen(pipeline, stdin=subprocess.PIPE) as encoder:
        for frame, duration in zip(frames, durations):
            pixels = frame.tobytes()
            for _ in range(max(1, round(duration * FPS / 1000))):
                encoder.stdin.write(pixels)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("GStreamer could not encode the MP4.")


def main():
    source = (ASSETS / "pagamento.js").read_text()
    steps = json.loads(source.split("=", 1)[1].strip().removesuffix(";"))
    without_key = [dict(step, **step.get("without", {})) for step in steps]
    frames = []
    durations = []
    for index, step in enumerate(without_key):
        for progress, duration in [(0.36, 120), (0.69, 120), (1, step["duration"] - 240)]:
            frames.append(render(without_key, index, progress))
            durations.append(duration)
    frames.append(render(steps, len(steps) - 1, compare=True))
    durations.append(2300)
    palettes = [frame.quantize(colors=80) for frame in frames]
    palettes[0].save(ASSETS / "idempotency.gif", save_all=True, append_images=palettes[1:], duration=durations, loop=0, optimize=True)
    save_video(frames, durations)
    icon = Image.new("RGBA", (48, 48))
    draw_mark(ImageDraw.Draw(icon), 0, 0, 48)
    icon.save(ASSETS / "marca.png")


if __name__ == "__main__":
    main()
