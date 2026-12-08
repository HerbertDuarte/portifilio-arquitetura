"""Export the continuous topic comparisons as MP4, GIF and a poster frame."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
import subprocess

from PIL import Image, ImageDraw

from comparison_scenes import Chart, Flow, SCENES
from export_payment import ASSETS, BLUE, DURATION, FPS, GIF_FPS, GIF_SIZE, INK, MUTED, NAVY, PAPER, TRACK, WHITE, blend, ease, font


MEDIA = ASSETS / "topics"
W, H = 720, 900
TONES = {"flow": "#a9baff", "ok": "#83e5ca", "warn": "#ffae98", "trace": "#d8b7ff"}
X = (146, 360, 574)
PANEL_TOPS = (249, 511)
COLUMN_LEFTS = (44, 374)
COLUMN_WIDTH = 302
COLUMN_AXIS = 117
COLUMN_LEVELS = (382, 502, 622)
TITLE, SUBTITLE = font("bold", 55), font("regular", 24)
PANEL_TITLE, NODE_FONT = font("bold", 29), font("bold", 22)
COLUMN_TITLE = font("bold", 26)
NODE_FONT_SMALL = font("bold", 18)
LABEL, VALUE, AXIS = font("regular", 23), font("bold", 38), font("regular", 18)
PACKET = font("bold", 19)


def wrap(draw, text, face, width):
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if draw.textlength(candidate, font=face) <= width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return "\n".join(lines)


def wire_point(origin, destination, top, offset, fraction, *, panel_left=None):
    direction = 1 if destination > origin else -1
    if panel_left is not None:
        start = COLUMN_LEVELS[origin] + direction * 24
        end = COLUMN_LEVELS[destination] - direction * 24
        curve = 86 * math.sin(math.pi * fraction) if abs(destination - origin) > 1 else 0
        return panel_left + COLUMN_AXIS + offset + curve, start + (end - start) * fraction

    start, end = X[origin] + direction * 69, X[destination] - direction * 69
    x = start + (end - start) * fraction
    curve = 28 * math.sin(math.pi * fraction) if abs(destination - origin) > 1 else 0
    lift = (-1 if offset <= 0 else 1) * curve
    y = top + 124 + offset + lift
    return x, y


def draw_flow_backdrop(draw, panel, top):
    routes = {(min(m.origin, m.destination), max(m.origin, m.destination)) for m in panel.motions}
    for origin, destination in sorted(routes):
        points = [wire_point(origin, destination, top, 0, step / 24) for step in range(25)]
        draw.line(points, fill=TRACK, width=2)
    for x, node in zip(X, panel.nodes, strict=True):
        draw.rounded_rectangle((x - 68, top + 104, x + 68, top + 144), radius=9, fill="#1c2a46", outline=TRACK)
        face = NODE_FONT_SMALL if draw.textlength(node, font=NODE_FONT) > 125 else NODE_FONT
        draw.text((x, top + 124), node, fill=WHITE, font=face, anchor="mm")


def draw_chart_backdrop(draw, panel, top):
    for x in (233, 438, 643):
        draw.line((x, top + 69, x, top + 164), fill=TRACK)
    for x, tick, anchor in zip((233, 438, 643), panel.axis, ("lm", "mm", "rm"), strict=True):
        draw.text((x, top + 178), tick, fill=MUTED, font=AXIS, anchor=anchor)
    for index, bar in enumerate(panel.bars):
        y = top + 82 + 30 * index
        draw.text((69, y), bar.label, font=NODE_FONT, fill=MUTED, anchor="lm")
        draw.line((233, y, 643, y), fill="#283959", width=2)


def draw_column_backdrop(draw, panel, left, color):
    draw.rounded_rectangle((left, 249, left + COLUMN_WIDTH, 750), radius=18, fill=NAVY)
    draw.multiline_text((left + 20, 270), wrap(draw, panel.title, COLUMN_TITLE, COLUMN_WIDTH - 40),
                        fill=WHITE, font=COLUMN_TITLE, spacing=1)
    draw.line((left + 20, 334, left + COLUMN_WIDTH - 20, 334), fill=blend(color, NAVY, .41), width=2)
    draw.line((left + 20, 666, left + COLUMN_WIDTH - 20, 666), fill=TRACK)
    draw.text((left + 20, 688), panel.metric, fill=MUTED, font=AXIS, anchor="lm")

    routes = {(min(m.origin, m.destination), max(m.origin, m.destination)) for m in panel.motions}
    for origin, destination in sorted(routes):
        points = [wire_point(origin, destination, 249, 0, step / 24, panel_left=left) for step in range(25)]
        draw.line(points, fill=TRACK, width=2)
    x = left + COLUMN_AXIS
    for y, node in zip(COLUMN_LEVELS, panel.nodes, strict=True):
        draw.rounded_rectangle((x - 68, y - 22, x + 68, y + 22), radius=9, fill="#1c2a46", outline=TRACK)
        face = NODE_FONT_SMALL if draw.textlength(node, font=NODE_FONT) > 125 else NODE_FONT
        draw.text((x, y), node, fill=WHITE, font=face, anchor="mm")


@lru_cache(maxsize=None)
def background(slug):
    scene = SCENES[slug]
    image = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(image)
    title = wrap(draw, scene.title, TITLE, 635)
    draw.multiline_text((44, 53), title, fill=INK, font=TITLE, spacing=-5)
    subtitle = wrap(draw, scene.subtitle, SUBTITLE, 627)
    draw.multiline_text((48, 197 if "\n" in title else 143), subtitle, fill=INK, font=SUBTITLE, spacing=1)
    for index, (panel, top) in enumerate(zip(scene.panels, PANEL_TOPS, strict=True)):
        accent = TONES["ok" if index else "flow"]
        if scene.side_by_side:
            draw_column_backdrop(draw, panel, COLUMN_LEFTS[index], accent)
            continue
        draw.rounded_rectangle((44, top, 676, top + 239), radius=18, fill=NAVY)
        draw.text((69, top + 34), panel.title, fill=WHITE, font=PANEL_TITLE, anchor="lm")
        draw.line((69, top + 194, 651, top + 194), fill=TRACK)
        draw.text((69, top + 217), panel.metric, fill=MUTED, font=LABEL, anchor="lm")
        draw.line((69, top + 61, 651, top + 61), fill=blend(accent, NAVY, .39), width=2)
        if isinstance(panel, Flow):
            draw_flow_backdrop(draw, panel, top)
        else:
            draw_chart_backdrop(draw, panel, top)
    draw.rounded_rectangle((47, 819, 82, 854), radius=6, fill=BLUE)
    draw.line((56, 829, 70, 829), fill=WHITE, width=2)
    draw.line((56, 837, 74, 837), fill=WHITE, width=2)
    draw.line((61, 845, 74, 845), fill=WHITE, width=2)
    draw.text((94, 837), "Herbert Duarte · Arquitetura em movimento", fill=INK, font=LABEL, anchor="lm")
    return image


def paint_packet(draw, motion, time, top, *, panel_left=None):
    t = (time - motion.start) / (motion.end - motion.start)
    if not 0 < t < 1:
        return
    progress = ease(t) * motion.reach
    opacity = min(ease(t / .14), ease((1 - t) / .15))
    tint = TONES[motion.tone]
    tail = [wire_point(motion.origin, motion.destination, top, motion.offset, max(0, progress - lag), panel_left=panel_left)
            for lag in (.25, .16, .08, 0)]
    for index, (start, end) in enumerate(zip(tail[:-1], tail[1:], strict=True)):
        draw.line((*start, *end), fill=blend(tint, NAVY, (.23 + .18 * index) * opacity), width=3)
    x, y = tail[-1]
    radius = 8 if motion.label else 7
    if motion.tone == "warn" and motion.reach < 1 and t > .7:
        ink = blend(tint, NAVY, opacity)
        draw.line((x - 6, y - 6, x + 6, y + 6), fill=ink, width=3)
        draw.line((x - 6, y + 6, x + 6, y - 6), fill=ink, width=3)
    else:
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=blend(tint, NAVY, opacity))
    if motion.label:
        width = draw.textlength(motion.label, font=PACKET) / 2 + 8
        if panel_left is None:
            label_x, label_y = x, y - 25 if motion.offset <= 0 else y + 23
        else:
            label_x, label_y = x + width + 13, y
            if label_x + width > panel_left + COLUMN_WIDTH - 9:
                label_x = max(panel_left + width + 9, x - width - 13)
        draw.rounded_rectangle((label_x - width, label_y - 13, label_x + width, label_y + 13),
                               radius=6, fill=blend("#253656", NAVY, opacity))
        draw.text((label_x, label_y), motion.label, fill=blend(tint, NAVY, opacity), font=PACKET, anchor="mm")


def flow_value(panel, time):
    arrival, value = max((reading for reading in panel.readings if reading[0] <= time), key=lambda reading: reading[0])
    first_value = panel.readings[0][1]
    if time >= 8.62 and value != first_value:
        reset = (time - 8.62) / (DURATION - 8.62)
        return (first_value if reset >= .5 else value), ease(abs(2 * reset - 1))
    return value, .72 + .28 * ease((time - arrival) / .21)


def paint_chart(draw, panel, top, time):
    if panel.proportional:
        progress = ease((time - .44) / 5.9)
    else:
        progress = ease((time - .55) / 4.65)
    fade = 1 - ease((time - 8.55) / .45)
    for index, bar in enumerate(panel.bars):
        y = top + 82 + index * 30
        goal = bar.left + ((bar.right - bar.left) * progress) if panel.proportional else min(bar.right, progress)
        if goal > bar.left:
            start, end = round(233 + 410 * bar.left), round(233 + 410 * goal)
            radius = min(5, max(0, (end - start - 2) // 2))
            draw.rounded_rectangle((start, y - 8, end, y + 8), radius=radius, fill=blend(TONES[bar.tone], NAVY, fade))
    return panel.result, ease((time - 1.15) / 2.8) * fade


def render(slug, time):
    image = background(slug).copy()
    draw = ImageDraw.Draw(image)
    scene = SCENES[slug]
    for index, (panel, top) in enumerate(zip(scene.panels, PANEL_TOPS, strict=True)):
        left = COLUMN_LEFTS[index] if scene.side_by_side else None
        if isinstance(panel, Flow):
            for packet in panel.motions:
                paint_packet(draw, packet, time, top, panel_left=left)
            value, opacity = flow_value(panel, time)
        else:
            value, opacity = paint_chart(draw, panel, top, time)
        color = TONES["ok" if index else "flow"]
        anchor = (left + COLUMN_WIDTH - 20, 723) if left is not None else (651, top + 217)
        draw.text(anchor, value, font=VALUE, fill=blend(color, NAVY, opacity), anchor="rm")
    return image


def save_video(slug):
    pipeline = [
        "gst-launch-1.0", "-q", "fdsrc", "!", "rawvideoparse", "format=rgb", "width=720", "height=900",
        f"framerate={FPS}/1", "!", "videoconvert", "!", "video/x-raw,format=I420", "!", "x264enc",
        "speed-preset=fast", "key-int-max=30", "bitrate=600", "option-string=nal-hrd=cbr", "!",
        "video/x-h264,stream-format=avc,alignment=au", "!", "mp4mux", "faststart=true", "!", "filesink",
        f"location={MEDIA / f'{slug}.mp4'}",
    ]
    with subprocess.Popen(pipeline, stdin=subprocess.PIPE) as encoder:
        for frame in range(FPS * DURATION):
            encoder.stdin.write(render(slug, frame / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"GStreamer could not render {slug}.")


def export(slug):
    render(slug, SCENES[slug].cover).save(MEDIA / f"{slug}.png", optimize=True)
    frames = [render(slug, frame / GIF_FPS).resize(GIF_SIZE, Image.Resampling.LANCZOS).quantize(colors=128) for frame in range(GIF_FPS * DURATION)]
    durations = [10 * (round((frame + 1) * 100 / GIF_FPS) - round(frame * 100 / GIF_FPS)) for frame in range(len(frames))]
    frames[0].save(MEDIA / f"{slug}.gif", save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    save_video(slug)
    return slug


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topics", nargs="*", metavar="slug")
    args = parser.parse_args()
    topics = args.topics or tuple(SCENES)
    unknown = set(topics) - SCENES.keys()
    if unknown:
        parser.error(f"Unknown topic: {', '.join(sorted(unknown))}")
    MEDIA.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=min(3, len(topics))) as workers:
        for slug in workers.map(export, topics):
            print(slug, flush=True)


if __name__ == "__main__":
    main()
