import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio
from character_rig import draw_character, ease_in_out

W, H = 1920, 1080
FPS = 30


def get_font(size: int, bold: bool = False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def draw_background(draw: ImageDraw.ImageDraw, t: float):
    for y in range(0, H, 8):
        r = int(11 + (y / H) * 7)
        g = int(23 + (y / H) * 15)
        b = int(42 + (y / H) * 24)
        draw.rectangle([0, y, W, y + 8], fill=(r, g, b))
    step = 96
    oy = int((t * 180) % step)
    for x in range(0, W, step):
        draw.line([(x, 0), (x, H)], fill=(30, 52, 84), width=1)
    for y in range(oy, H, step):
        draw.line([(0, y), (W, y)], fill=(30, 52, 84), width=1)


def draw_hud(draw: ImageDraw.ImageDraw, top_line: str, status_line: str, is_alert: bool):
    draw.rounded_rectangle([42, 36, 710, 142], radius=12, fill=(10, 17, 30), outline=(70, 95, 130), width=2)
    draw.text((66, 52), top_line, fill=(155, 192, 245), font=get_font(20, bold=True))
    col = (255, 82, 82) if is_alert else (74, 222, 128)
    draw.text((66, 92), status_line, fill=col, font=get_font(25, bold=True))


def render_engine2_frame(t: float, event_t: float, show_char: bool, char_scale: float) -> np.ndarray:
    img = Image.new("RGB", (W, H), (11, 23, 42))
    draw = ImageDraw.Draw(img)
    draw_background(draw, t)

    failed = t >= event_t
    elapsed = max(0.0, t - event_t)
    cx, cy = int(W * 0.44), int(H * 0.55)
    sway = int(min(45, elapsed * 18)) if failed else int(math.sin(t * 1.5) * 8)
    px, py = cx + sway, cy

    draw.polygon(
        [(px - 350, py - 24), (px - 60, py - 48), (px + 60, py - 48), (px + 350, py - 24),
         (px + 345, py + 12), (px + 60, py + 22), (px - 60, py + 22), (px - 345, py + 12)],
        fill=(232, 240, 250), outline=(143, 163, 189),
    )
    draw.rounded_rectangle([px - 32, py - 245, px + 32, py + 255], radius=30, fill=(248, 251, 255), outline=(131, 151, 178), width=2)

    lx, ly = px - 125, py - 35
    draw.rounded_rectangle([lx - 18, ly - 50, lx + 18, ly + 50], radius=10, fill=(220, 230, 242), outline=(124, 144, 171), width=2)
    sl = int(math.cos(t * 45) * 62)
    draw.line([(lx - sl, ly - 52), (lx + sl, ly - 52)], fill=(230, 240, 255), width=5)

    rx, ry = px + 125, py - 35
    draw.rounded_rectangle(
        [rx - 18, ry - 50, rx + 18, ry + 50], radius=10,
        fill=(255, 214, 214) if failed else (220, 230, 242),
        outline=(255, 59, 48) if failed else (124, 144, 171), width=4 if failed else 2,
    )
    if not failed:
        sr = int(math.cos(t * 45) * 62)
        draw.line([(rx - sr, ry - 52), (rx + sr, ry - 52)], fill=(230, 240, 255), width=5)
    else:
        draw.line([(rx - 55, ry - 60), (rx + 55, ry - 44)], fill=(255, 120, 120), width=6)
        pulse = int(6 * abs(math.sin(elapsed * 7)))
        draw.ellipse([rx - (72 + pulse), ry - (72 + pulse), rx + (72 + pulse), ry + (72 + pulse)], outline=(255, 59, 48), width=5)
        bx, by = px + 245, py - 165
        draw.line([(rx + 55, ry - 30), (bx - 20, by + 42), (bx, by + 42)], fill=(255, 77, 77), width=3)
        draw.rounded_rectangle([bx, by, bx + 410, by + 104], radius=12, fill=(28, 10, 14), outline=(255, 59, 48), width=3)
        draw.text((bx + 22, by + 16), "ENGINE 2 FAILURE", fill=(255, 82, 82), font=get_font(26, bold=True))
        draw.text((bx + 22, by + 56), "RIGHT PROP AUTO-FEATHERED", fill=(255, 214, 214), font=get_font(20, bold=False))

    if show_char:
        blend = min(1.0, elapsed / 0.45) if failed else 0.0
        draw_character(
            draw, hip_x=230, hip_y=790, scale=char_scale,
            pose_name="point_alert" if failed else "idle",
            next_pose_name="point_alert" if failed else "idle", blend=blend, t=t,
        )

    draw_hud(
        draw, "FLIGHT GE235 • ATR 72-600 (B-22816)",
        "STATUS: ENGINE 2 (RIGHT) ALERT" if failed else "STATUS: CLIMB — BOTH ENGINES NORMAL",
        is_alert=failed,
    )
    return np.array(img)


def render_throttle_frame(t: float, event_t: float, show_char: bool, char_scale: float, char_pose: str) -> np.ndarray:
    img = Image.new("RGB", (W, H), (11, 23, 42))
    draw = ImageDraw.Draw(img)
    draw_background(draw, t)

    prog = (t - event_t) / 1.35
    clamped = max(0.0, min(1.0, prog))
    smooth = ease_in_out(clamped)
    done = prog >= 1.0

    cx, cy = int(W * 0.45), int(H * 0.54)
    pw, ph = 620, 680
    px, py = cx - pw // 2, cy - ph // 2
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=28, fill=(20, 31, 48), outline=(90, 120, 160), width=4)
    draw.rounded_rectangle([px + 42, py + 34, px + pw - 42, py + 112], radius=12, fill=(11, 18, 30))
    draw.text((px + 95, py + 46), "ATR 72-600 POWER QUADRANT", fill=(165, 195, 240), font=get_font(22, bold=True))

    tt, tb = py + 175, py + 535
    tl = tb - tt
    lx, rx = cx - 125, cx + 125
    for tx in (lx, rx):
        draw.rounded_rectangle([tx - 16, tt - 14, tx + 16, tb + 14], radius=16, fill=(6, 10, 18), outline=(65, 90, 125), width=3)

    rly = int(tt + 0.14 * tl)
    lly = int(tt + (0.14 + smooth * 0.80) * tl)
    l_col = (255, 59, 48) if clamped > 0.15 else (74, 222, 128)
    draw.rounded_rectangle([lx - 66, lly - 24, lx + 66, lly + 24], radius=12, fill=(75, 90, 112), outline=l_col, width=4)
    draw.text((lx - 20, lly - 12), "PL 1", fill=(255, 255, 255), font=get_font(20, bold=True))

    draw.rounded_rectangle([rx - 66, rly - 24, rx + 66, rly + 24], radius=12, fill=(75, 90, 112), outline=(255, 59, 48), width=4)
    draw.text((rx - 20, rly - 12), "PL 2", fill=(255, 255, 255), font=get_font(20, bold=True))

    card_x = cx + 380
    c1y = cy - 230
    draw.rounded_rectangle([card_x, c1y, card_x + 485, c1y + 106], radius=14, fill=(28, 10, 14), outline=(255, 59, 48), width=3)
    draw.text((card_x + 22, c1y + 18), "ENGINE 2 (RIGHT) FAILED", fill=(255, 82, 82), font=get_font(24, bold=True))

    if clamped > 0.08:
        c2y = cy + 45
        draw.rounded_rectangle([card_x, c2y, card_x + 485, c2y + 135], radius=14, fill=(44, 8, 12), outline=(255, 59, 48), width=4)
        draw.text((card_x + 22, c2y + 18), "WRONG LEVER PULLED (PL 1)", fill=(255, 82, 82), font=get_font(24, bold=True))
        sub_txt = "BOTH ENGINES OFF" if done else "PULLING LEFT THROTTLE..."
        draw.text((card_x + 22, c2y + 58), sub_txt, fill=(255, 255, 255), font=get_font(19, bold=False))

    if show_char:
        active_pose = char_pose if clamped > 0.08 else "idle"
        draw_character(
            draw, hip_x=200, hip_y=790, scale=char_scale,
            pose_name="idle", next_pose_name=active_pose, blend=smooth, t=t,
        )

    st_txt = "CRITICAL: DUAL ENGINE LOSS (PL 1 + PL 2)" if done else "ALERT: ENG 2 FAIL — ENG 1 NORMAL"
    draw_hud(draw, "FLIGHT GE235 • COCKPIT PEDESTAL", st_txt, is_alert=True)
    return np.array(img)


def render_mp4(
    scene_mode: str,
    duration_sec: float,
    event_time_sec: float,
    show_char: bool,
    char_scale: float,
    char_pose: str,
    out_path: str,
) -> str:
    total = max(15, int(duration_sec * FPS))
    writer = imageio.get_writer(out_path, fps=FPS, codec="libx264", pixelformat="yuv420p", macro_block_size=16)
    try:
        for i in range(total):
            t = i / FPS
            if "Part 3" in scene_mode:
                frame = render_engine2_frame(t, event_time_sec, show_char, char_scale)
            else:
                frame = render_throttle_frame(t, event_time_sec, show_char, char_scale, char_pose)
            writer.append_data(frame)
    finally:
        writer.close()
    return out_path
                  
