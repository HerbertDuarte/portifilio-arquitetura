"""Render the two payment paths from one continuous timeline."""

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parents[1] / "dist" / "assets"
WIDTH, HEIGHT = 720, 900
DURATION = 9
FPS = 30
GIF_FPS = 15
GIF_SIZE = (448, 560)
KEY = "pag-7f3a"
PAPER, INK, BLUE = "#f7f8fc", "#14192b", "#284bed"
NAVY, NODE, TRACK = "#10182f", "#1c2a46", "#4d6086"
WHITE, MUTED = "#f6f8ff", "#bfcae0"
REQUEST, FAILED, SAVED = "#a9baff", "#ffae98", "#83e5ca"
CLIENT_Y, API_Y, CHARGE_Y = 362, 506, 646
RESET_TIME = 8.55


def font(weight, size):
    return ImageFont.truetype(ASSETS / f"space-grotesk-{weight}.ttf", size)


TITLE = font("bold", 62)
HEADING = font("bold", 31)
BODY = font("regular", 25)
ACTOR = font("bold", 23)
SMALL = font("regular", 22)
PACKET = font("bold", 20)
NUMBER = font("bold", 52)


def ease(progress):
    progress = max(0, min(1, progress))
    return progress * progress * (3 - 2 * progress)


def blend(color, background, opacity):
    return tuple(round(a * opacity + b * (1 - opacity)) for a, b in zip(ImageColor.getrgb(color), ImageColor.getrgb(background), strict=True))


def route_position(path, progress):
    segments = list(zip(path[:-1], path[1:], strict=True))
    lengths = [math.dist(start, end) for start, end in segments]
    distance = sum(lengths) * progress
    for (start, end), length in zip(segments, lengths, strict=True):
        if distance <= length:
            ratio = distance / length
            return tuple(a + (b - a) * ratio for a, b in zip(start, end, strict=True))
        distance -= length
    return path[-1]


def dashed(draw, path):
    for (x1, y1), (x2, y2) in zip(path[:-1], path[1:], strict=True):
        length = math.dist((x1, y1), (x2, y2))
        for mark in range(0, round(length), 13):
            start, end = mark / length, min(mark + 6, length) / length
            draw.line((x1 + (x2 - x1) * start, y1 + (y2 - y1) * start,
                       x1 + (x2 - x1) * end, y1 + (y2 - y1) * end), fill=TRACK, width=2)


def tag(draw, x, y, label, color, background):
    half_width = draw.textlength(label, font=PACKET) / 2 + 10
    draw.rounded_rectangle((x - half_width, y - 14, x + half_width, y + 14), radius=8, fill=background, outline=color)
    draw.text((x, y), label, fill=color, font=PACKET, anchor="mm")


def send(draw, time, start, end, path, color, number=None, carries_key=False):
    if not start <= time <= end:
        return
    fraction = (time - start) / (end - start)
    progress = ease(fraction)
    opacity = min(ease(fraction / .13), ease((1 - fraction) / .13))
    if opacity == 0:
        return
    tail = [route_position(path, max(0, progress - offset)) for offset in (.19, .13, .07, 0)]
    for index in range(3):
        draw.line((*tail[index], *tail[index + 1]), fill=blend(color, NAVY, opacity * (.2 + index * .18)), width=3)
    x, y = tail[-1]
    if number is None:
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=blend(color, NAVY, opacity))
    else:
        draw.ellipse((x - 14, y - 14, x + 14, y + 14), fill=blend(color, NAVY, opacity))
        draw.text((x, y + 1), number, fill=NAVY, font=PACKET, anchor="mm")
    if carries_key:
        draw.line((x + 14, y, x + 28, y), fill=blend(color, NAVY, opacity), width=2)
        tag(draw, x + 76, y, KEY, blend(color, NAVY, opacity), blend("#20453f", NAVY, opacity))


def actor(draw, x, y, title):
    draw.rounded_rectangle((x - 62, y - 23, x + 62, y + 23), radius=10, fill=NODE, outline=TRACK)
    draw.text((x, y), title, fill=WHITE, font=ACTOR, anchor="mm")


def paths(x):
    request = ((x, CLIENT_Y + 24), (x, API_Y - 24))
    charge = ((x, API_Y + 24), (x, CHARGE_Y - 24))
    returned = ((x + 63, API_Y), (x + 84, API_Y - 20), (x + 84, CLIENT_Y + 21), (x + 63, CLIENT_Y))
    registry = ((x + 63, API_Y + 12), (x + 90, API_Y + 41), (x + 110, API_Y + 41))
    return request, charge, returned, registry


def panel(draw, left, x, keyed):
    draw.rounded_rectangle((left, 250, left + 303, 776), radius=20, fill=NAVY)
    draw.text((left + 23, 288), "Com chave" if keyed else "Sem chave", fill=WHITE, font=HEADING, anchor="lm")
    accent = SAVED if keyed else FAILED
    draw.line((left + 23, 320, left + 280, 320), fill=blend(accent, NAVY, .43), width=2)
    request, charge, returned, registry = paths(x)
    for lane in (request, charge):
        draw.line((*lane[0], *lane[-1]), fill=TRACK, width=2)
    dashed(draw, returned)
    if keyed:
        dashed(draw, registry)
        draw.rounded_rectangle((x + 93, API_Y + 22, x + 179, API_Y + 62), radius=8, fill=NODE, outline=TRACK)
        draw.text((x + 136, API_Y + 42), "Registro", font=PACKET, fill=MUTED, anchor="mm")
    for y, title in ((CLIENT_Y, "Cliente"), (API_Y, "API"), (CHARGE_Y, "Cobrança")):
        actor(draw, x, y, title)
    draw.line((left + 23, 701, left + 280, 701), fill=TRACK, width=1)
    draw.text((left + 23, 738), "Cobranças", fill=MUTED, font=BODY, anchor="lm")


def still_background():
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((46, 47), "Idempotência", fill=BLUE, font=HEADING)
    draw.multiline_text((43, 82), "O mesmo pagamento,\ndois resultados.", fill=INK, font=TITLE, spacing=-6)
    draw.text((48, 218), "Compare o que acontece quando o cliente tenta de novo.", fill=INK, font=SMALL, anchor="lm")
    panel(draw, 44, 160, False)
    panel(draw, 373, 473, True)
    draw.rounded_rectangle((47, 821, 82, 856), radius=6, fill=BLUE)
    for i, (first, last) in enumerate(((56, 70), (56, 74), (61, 74))):
        draw.line((first, 831 + i * 8, last, 831 + i * 8), fill=WHITE, width=2)
    draw.text((94, 839), "Herbert Duarte · Arquitetura em movimento", fill=INK, font=SMALL, anchor="lm")
    return image


BACKGROUND = still_background()


def paint_counter(draw, x, time, keyed):
    # Charges arrive on the same clock in both panels.
    first, second = 2.42, 6.34
    count = int(time >= first) + int(not keyed and time >= second)
    if time >= RESET_TIME:
        reset = (time - RESET_TIME) / (DURATION - RESET_TIME)
        opacity = ease(abs(2 * reset - 1))
        if reset >= .5:
            count = 0
    else:
        change_at = second if count == 2 else first if count == 1 else 0
        opacity = .65 + .35 * ease((time - change_at) / .22)
    color = SAVED if keyed and count else FAILED if count == 2 else WHITE
    draw.text((x, 736), str(count), fill=blend(color, NAVY, opacity), font=NUMBER, anchor="rm")


def render(time):
    image = BACKGROUND.copy()
    draw = ImageDraw.Draw(image)
    for x, right_edge, keyed in ((160, 321, False), (473, 650, True)):
        request, charge, returned, registry = paths(x)
        color = SAVED if keyed else REQUEST
        send(draw, time, .12, 1.33, request, color, "1", keyed)
        send(draw, time, 1.28, 2.43, charge, REQUEST, "1")
        interrupted = returned[:2] + ((x + 84, CLIENT_Y + 61),)
        send(draw, time, 2.52, 3.28, interrupted, FAILED)
        missed = ease((time - 3.08) / .18) * (1 - ease((time - 3.55) / .35))
        if missed > 0:
            shade = blend(FAILED, NAVY, missed)
            y = CLIENT_Y + 61
            draw.line((x + 79, y - 5, x + 89, y + 5), fill=shade, width=2)
            draw.line((x + 79, y + 5, x + 89, y - 5), fill=shade, width=2)

        send(draw, time, 3.91, 5.14, request, color, "2", keyed)
        if keyed:
            send(draw, time, 2.46, 3.27, registry, SAVED)
            send(draw, time, 5.08, 5.67, registry, SAVED)
            send(draw, time, 5.62, 6.13, registry[::-1], SAVED)
            send(draw, time, 6.08, 7.32, returned, SAVED, "1")
            stored = ease((time - 3.2) / .23) * (1 - ease((time - RESET_TIME) / .45))
            if stored > 0:
                tag(draw, x + 136, API_Y + 79, "#01", blend(SAVED, NAVY, stored), blend("#20453f", NAVY, stored))
        else:
            send(draw, time, 5.1, 6.35, charge, FAILED, "2")
        paint_counter(draw, right_edge, time, keyed)
    return image


def save_video():
    pipeline = [
        "gst-launch-1.0", "-q", "fdsrc", "!", "rawvideoparse", "format=rgb",
        f"width={WIDTH}", f"height={HEIGHT}", f"framerate={FPS}/1", "!", "videoconvert",
        "!", "video/x-raw,format=I420", "!", "x264enc", "speed-preset=fast", "key-int-max=30",
        "bitrate=760", "option-string=nal-hrd=cbr", "!", "video/x-h264,stream-format=avc,alignment=au",
        "!", "mp4mux", "faststart=true", "!", "filesink", f"location={ASSETS / 'topics' / 'idempotencia-duas-cobrancas.mp4'}",
    ]
    with subprocess.Popen(pipeline, stdin=subprocess.PIPE) as encoder:
        for frame in range(FPS * DURATION):
            encoder.stdin.write(render(frame / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("GStreamer could not encode the payment video.")


def main():
    render(7.7).save(ASSETS / "topics" / "idempotencia-duas-cobrancas.png", optimize=True)
    frames = []
    durations = []
    for frame in range(GIF_FPS * DURATION):
        image = render(frame / GIF_FPS).resize(GIF_SIZE, Image.Resampling.LANCZOS)
        frames.append(image.quantize(colors=128))
        durations.append(10 * (round((frame + 1) * 100 / GIF_FPS) - round(frame * 100 / GIF_FPS)))
    frames[0].save(ASSETS / "topics" / "idempotencia-duas-cobrancas.gif", save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    save_video()


if __name__ == "__main__":
    main()
