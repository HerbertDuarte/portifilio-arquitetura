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
COLORS = {"request": "#a8bcff", "error": "#ffb2a3", "duplicate": "#ffb2a3", "result": "#83e5ca"}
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


def description(draw, text, x, y, width, color):
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=TEXT) > width:
            draw.text((x, y), line, font=TEXT, fill=color)
            y += 30
            line = word
        else:
            line = candidate
    draw.text((x, y), line, font=TEXT, fill=color)


def arrow(draw, step, y, progress):
    lane = 0 if step["lane"] == "left" else 1
    start, end = ACTOR_X[lane], ACTOR_X[lane + 1]
    if step.get("returning"):
        start, end = end, start
    current = round(start + (end - start) * progress)
    direction = 1 if end > start else -1
    tone = step["tone"]
    color = COLORS[tone]
    if tone == "error":
        for point in range(start, current, 15 * direction):
            tip = min(point + 8, current) if direction == 1 else max(point - 8, current)
            draw.line((point, y, tip, y), fill=color, width=2)
    else:
        draw.line((start, y, current, y), fill=color, width=2)
    draw.line((current - direction * 8, y - 6, current, y, current - direction * 8, y + 6), fill=color, width=2)


def draw_scenario(draw, step, title, key, top, progress, with_key):
    draw.rounded_rectangle((44, top, 676, top + 216), radius=20, fill=NAVY)
    draw.text((70, top + 35), title, font=SUBHEADING, fill=WHITE, anchor="lm")
    charge_label = "cobrança" if step["charges"] == 1 else "cobranças"
    draw.text((650, top + 35), f"{step['charges']:02} {charge_label}", font=SUBHEADING, fill=COLORS[step["tone"]], anchor="rm")
    draw.rounded_rectangle((70, top + 57, 650, top + 136), radius=10, fill=GRID, outline=LINE, width=2)
    for x, actor in zip(ACTOR_X, ("Cliente", "API", "Cobrança")):
        draw.line((x, top + 102, x, top + 120), fill=LINE, width=2)
        draw.rounded_rectangle((x - 62, top + 70, x + 62, top + 104), radius=6, fill="#253354", outline=LINE)
        draw.text((x, top + 86), actor, font=LABEL, fill=WHITE, anchor="mm")
    arrow(draw, step, top + 120, progress)
    draw.text((70, top + 158), step["label"], font=LABEL, fill=WHITE, anchor="lm")

    note = step.get("keyNote", "").format(key=key)
    if note:
        tint, background = ("#83e5ca", "#1a393b") if with_key else (MUTED, "#20304d")
        width = draw.textlength(note, font=LABEL)
        draw.rounded_rectangle((70, top + 174, 90 + width, top + 202), radius=6, fill=background)
        draw.text((80, top + 187), note, font=LABEL, fill=tint, anchor="lm")


def render(step, key, progress):
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((48, 40), "Idempotência", font=SUBHEADING, fill=BLUE)
    draw.multiline_text((44, 82), "O pagamento foi\nduas vezes?", font=HEADING, fill=INK, spacing=-4)
    draw_scenario(draw, {**step, **step.get("without", {})}, "Sem chave", key, 245, progress, with_key=False)
    draw_scenario(draw, step, "Com chave", key, 481, progress, with_key=True)
    description(draw, step["caption"], 48, 724, 624, INK)
    draw_mark(draw, 50, 825, 33)
    draw.text((95, 841), "Herbert Duarte  ·  Arquitetura em movimento", font=TEXT, fill=INK, anchor="lm")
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
    scene = json.loads(source.split("=", 1)[1].strip().removesuffix(";"))
    frames = []
    durations = []
    for step in scene["steps"]:
        for progress, duration in [(0.36, 120), (0.69, 120), (1, step["duration"] - 240)]:
            frames.append(render(step, scene["key"], progress))
            durations.append(duration)
    palettes = [frame.quantize(colors=80) for frame in frames]
    palettes[0].save(ASSETS / "idempotency.gif", save_all=True, append_images=palettes[1:], duration=durations, loop=0, optimize=True)
    save_video(frames, durations)
    icon = Image.new("RGBA", (48, 48))
    draw_mark(ImageDraw.Draw(icon), 0, 0, 48)
    icon.save(ASSETS / "marca.png")


if __name__ == "__main__":
    main()
