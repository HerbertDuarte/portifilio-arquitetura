"""Render the payment scene as a LinkedIn-ready GIF and H.264 MP4."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parents[1] / "dist" / "assets"
WIDTH, HEIGHT = 720, 900
FPS = 24
GIF_MOTION_FRAMES, GIF_FADE_FRAMES = 7, 4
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


def signal_color(step):
    return COLORS["result"] if step.get("carriesKey") else COLORS[step["tone"]]


def arrow(draw, step, key, y, progress):
    lane = 0 if step["lane"] == "left" else 1
    start, end = ACTOR_X[lane], ACTOR_X[lane + 1]
    if step.get("returning"):
        start, end = end, start
    current = round(start + (end - start) * progress)
    direction = 1 if end > start else -1
    tone = step["tone"]
    color = signal_color(step)
    if tone == "error":
        for point in range(start, current, 15 * direction):
            tip = min(point + 8, current) if direction == 1 else max(point - 8, current)
            draw.line((point, y, tip, y), fill=color, width=2)
    else:
        draw.line((start, y, current, y), fill=color, width=2)
    draw.line((current - direction * 8, y - 6, current, y, current - direction * 8, y + 6), fill=color, width=2)

    if step.get("carriesKey"):
        half_width = draw.textlength(key, font=LABEL) / 2 + 9
        draw.line((current, y + 2, current, y + 8), fill=color, width=2)
        draw.rounded_rectangle((current - half_width, y + 8, current + half_width, y + 33), radius=6, fill="#1a393b", outline="#54a894")
        draw.text((current, y + 20), key, font=LABEL, fill=color, anchor="mm")


def draw_scenario(backdrop, draw, step, title, key, top, progress, with_key):
    backdrop.rounded_rectangle((44, top, 676, top + 220), radius=20, fill=NAVY)
    backdrop.text((70, top + 35), title, font=SUBHEADING, fill=WHITE, anchor="lm")
    backdrop.rounded_rectangle((70, top + 57, 650, top + 158), radius=10, fill=GRID, outline=LINE, width=2)
    for x, actor in zip(ACTOR_X, ("Cliente", "API", "Cobrança")):
        backdrop.line((x, top + 102, x, top + 120), fill=LINE, width=2)
        backdrop.rounded_rectangle((x - 62, top + 70, x + 62, top + 104), radius=6, fill="#253354", outline=LINE)
        backdrop.text((x, top + 86), actor, font=LABEL, fill=WHITE, anchor="mm")

    charge_label = "cobrança" if step["charges"] == 1 else "cobranças"
    count_color = COLORS["duplicate"] if step["tone"] == "duplicate" else COLORS["result"] if step["tone"] == "result" else WHITE
    backdrop.text((650, top + 35), f"{step['charges']:02} {charge_label}", font=SUBHEADING, fill=count_color, anchor="rm")
    arrow(draw, step, key, top + 120, progress)
    draw.text((650, top + 192), step.get("label", ""), font=LABEL, fill=WHITE, anchor="rm")

    note = f"Idempotency-Key: {key if with_key else 'ausente'}"
    tint, fill = ("#83e5ca", "#1a393b") if with_key else (MUTED, "#20304d")
    width = draw.textlength(note, font=LABEL)
    backdrop.rounded_rectangle((70, top + 179, 90 + width, top + 205), radius=6, fill=fill)
    backdrop.text((80, top + 192), note, font=LABEL, fill=tint, anchor="lm")


def render(step, key, progress, opacity):
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    overlay = Image.new("RGBA", image.size)
    backdrop, draw = ImageDraw.Draw(image), ImageDraw.Draw(overlay)
    backdrop.text((48, 40), "Idempotência", font=SUBHEADING, fill=BLUE)
    backdrop.multiline_text((44, 82), "O pagamento foi\nduas vezes?", font=HEADING, fill=INK, spacing=-4)
    draw_scenario(backdrop, draw, {**step, **step.get("without", {})}, "Sem chave", key, 245, progress, with_key=False)
    draw_scenario(backdrop, draw, step, "Com chave", key, 481, progress, with_key=True)
    description(draw, step["caption"], 48, 724, 624, INK)
    draw_mark(backdrop, 50, 825, 33)
    backdrop.text((95, 841), "Herbert Duarte  ·  Arquitetura em movimento", font=TEXT, fill=INK, anchor="lm")
    mask = overlay.getchannel("A").point(lambda pixel: round(pixel * opacity))
    image.paste(overlay, mask=mask)
    return image


def ease(progress):
    progress = min(1, progress)
    return progress * progress * (3 - 2 * progress)


def timed_frames(scene, motion_samples, fade_samples, *, tick=1, loop=False):
    motion_duration = scene["motionDuration"]
    fade_duration = scene["fadeDuration"]
    for index, step in enumerate(scene["steps"]):
        duration = step["duration"]
        starts = [round(i * motion_duration / motion_samples / tick) * tick for i in range(motion_samples)]
        starts.append(motion_duration)
        if loop or index < len(scene["steps"]) - 1:
            starts.extend(duration - fade_duration + round(i * fade_duration / fade_samples / tick) * tick for i in range(1, fade_samples))

        for start, end in zip(starts, starts[1:] + [duration]):
            fade_in = start / fade_duration if loop or index > 0 else 1
            fade_out = (duration - start) / fade_duration if loop or index < len(scene["steps"]) - 1 else 1
            yield render(step, scene["key"], ease(start / motion_duration), ease(min(fade_in, fade_out))), end - start


def save_video(frames, path):
    pipeline = [
        "gst-launch-1.0", "-q", "fdsrc", "!", "rawvideoparse", "format=rgb",
        f"width={WIDTH}", f"height={HEIGHT}", f"framerate={FPS}/1", "!",
        "videoconvert", "!", "video/x-raw,format=I420", "!", "x264enc",
        "speed-preset=fast", "key-int-max=24", "bitrate=700", "option-string=nal-hrd=cbr",
        "!", "video/x-h264,stream-format=avc,alignment=au", "!", "mp4mux", "faststart=true", "!",
        "filesink", f"location={path}",
    ]
    with subprocess.Popen(pipeline, stdin=subprocess.PIPE) as encoder:
        elapsed = 0
        frames_written = 0
        for frame, duration in frames:
            elapsed += duration
            frame_limit = round(elapsed * FPS / 1000)
            pixels = frame.tobytes()
            for _ in range(frames_written, frame_limit):
                encoder.stdin.write(pixels)
            frames_written = frame_limit
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("GStreamer could not encode the MP4.")


def main():
    source = (ASSETS / "pagamento.js").read_text()
    scene = json.loads(source.split("=", 1)[1].strip().removesuffix(";"))
    gif_frames = [(frame.quantize(colors=80), duration) for frame, duration in timed_frames(scene, GIF_MOTION_FRAMES, GIF_FADE_FRAMES, tick=10, loop=True)]
    cover = (scene["fadeDuration"] * GIF_MOTION_FRAMES + scene["motionDuration"] - 1) // scene["motionDuration"]
    palettes, durations = zip(*(gif_frames[cover:] + gif_frames[:cover]))
    palettes[0].save(ASSETS / "idempotency.gif", save_all=True, append_images=palettes[1:], duration=durations, loop=0, optimize=True)
    video_samples = round(scene["motionDuration"] * FPS / 1000)
    video_fade_samples = round(scene["fadeDuration"] * FPS / 1000)
    save_video(timed_frames(scene, video_samples, video_fade_samples), ASSETS / "idempotency.mp4")
    render(scene["steps"][0], scene["key"], .6, 1).save(ASSETS / "idempotency.png")
    icon = Image.new("RGBA", (48, 48))
    draw_mark(ImageDraw.Draw(icon), 0, 0, 48)
    icon.save(ASSETS / "marca.png")


if __name__ == "__main__":
    main()
