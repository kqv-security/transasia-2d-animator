import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio
import streamlit as st

W, H = 1920, 1080
FPS = 30

POSES = {
    "idle": {
        "torso": 0.0,
        "head": 0.0,
        "l_up": 12.0,
        "l_lo": 18.0,
        "r_up": -12.0,
        "r_lo": -18.0,
        "expr": "neutral",
    },
    "point_alert": {
        "torso": -4.0,
        "head": -6.0,
        "l_up": 15.0,
        "l_lo": 20.0,
        "r_up": -68.0,
        "r_lo": -55.0,
        "expr": "alert",
    },
    "pull_lever": {
        "torso": 10.0,
        "head": 14.0,
        "l_up": 25.0,
        "l_lo": 42.0,
        "r_up": -22.0,
        "r_lo": -48.0,
        "expr": "shocked",
    },
}


def ease_io(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - pow(-2 * x + 2, 3) / 2


def limb_end(x: float, y: float, ang_deg: float, length: float):
    rad = math.radians(ang_deg)
    return x + math.sin(rad) * length, y + math.cos(rad) * length


def get_font(size: int, bold: bool = False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def draw_character(draw: ImageDraw.ImageDraw, hx: float, hy: float, scale: float, pose_name: str, t: float):
    p = POSES.get(pose_name, POSES["idle"])
    breath = math.sin(t * 3.5) * 2.5 * scale
    torso_len = 74 * scale
    head_r = 26 * scale
    u_arm = 42 * scale
    l_arm = 40 * scale
    sw = max(3, int(4.5 * scale))
    outline = (12, 18, 28)
    fill = (238, 245, 255)
    accent = (255, 82, 82)

    sx, sy = limb_end(hx, hy, p["torso"], -(torso_len + breath * 0.4))
    nx, ny = limb_end(sx, sy, p["torso"], -10 * scale)
    hcx, hcy = limb_end(nx, ny, p["torso"] + p["head"], -(head_r + 6 * scale))

    draw.line([(hx, hy), (hx - 14 * scale, hy + 56 * scale)], fill=outline, width=sw + 4)
    draw.line([(hx, hy), (hx + 14 * scale, hy + 56 * scale)], fill=outline, width=sw + 4)
    draw.line([(hx, hy), (sx, sy)], fill=outline, width=sw + 7)
    draw.line([(hx, hy), (sx, sy)], fill=fill, width=sw + 2)

    for u_ang, l_ang, is_right in ((p["l_up"], p["l_lo"], False), (p["r_up"], p["r_lo"], True)):
        ex, ey = limb_end(sx, sy, u_ang, u_arm)
        hdx, hdy = limb_end(ex, ey, l_ang, l_arm)
        col = accent if (is_right and p["expr"] != "neutral") else fill
        draw.line([(sx, sy), (ex, ey)], fill=outline, width=sw + 4)
        draw.line([(sx, sy), (ex, ey)], fill=col, width=max(2, sw - 1))
        draw.line([(ex, ey), (hdx, hdy)], fill=outline, width=sw + 4)
        draw.line([(ex, ey), (hdx, hdy)], fill=col, width=max(2, sw - 1))
        draw.ellipse([hdx - 6 * scale, hdy - 6 * scale, hdx + 6 * scale, hdy + 6 * scale], fill=col, outline=outline, width=2)

    draw.ellipse([hcx - head_r, hcy - head_r, hcx + head_r, hcy + head_r], fill=fill, outline=outline, width=sw)
    ey = hcy - 2 * scale
    er = 3.2 * scale
    draw.ellipse([hcx - 8 * scale - er, ey - er, hcx - 8 * scale + er, ey + er], fill=outline)
    draw.ellipse([hcx + 8 * scale - er, ey - er, hcx + 8 * scale + er, ey + er], fill=outline)
    if p["expr"] == "shocked":
        draw.ellipse([hcx - 5 * scale, hcy + 8 * scale, hcx + 5 * scale, hcy + 16 * scale], fill=accent, outline=outline, width=2)
    else:
        draw.line([(hcx - 5 * scale, hcy + 11 * scale), (hcx + 5 * scale, hcy + 11 * scale)], fill=outline, width=2)


def draw_bg(draw: ImageDraw.ImageDraw, t: float):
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


def draw_hud(draw: ImageDraw.ImageDraw, top_txt: str, st_txt: str, alert: bool):
    draw.rounded_rectangle([42, 36, 710, 142], radius=12, fill=(10, 17, 30), outline=(70, 95, 130), width=2)
    draw.text((66, 52), top_txt, fill=(155, 192, 245), font=get_font(20, bold=True))
    col = (255, 82, 82) if alert else (74, 222, 128)
    draw.text((66, 92), st_txt, fill=col, font=get_font(25, bold=True))


def render_frame(scene_mode: str, t: float, event_t: float, show_char: bool, char_scale: float, char_pose: str) -> np.ndarray:
    img = Image.new("RGB", (W, H), (11, 23, 42))
    draw = ImageDraw.Draw(img)
    draw_bg(draw, t)

    if "Part 3" in scene_mode:
        failed = t >= event_t
        elapsed = max(0.0, t - event_t)
        cx, cy = int(W * 0.45), int(H * 0.55)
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
            draw_character(draw, hx=230, hy=790, scale=char_scale, pose_name="point_alert" if failed else "idle", t=t)
        draw_hud(draw, "FLIGHT GE235 • ATR 72-600 (B-22816)",
                 "STATUS: ENGINE 2 (RIGHT) ALERT" if failed else "STATUS: CLIMB — BOTH ENGINES NORMAL", alert=failed)
    else:
        prog = (t - event_t) / 1.35
        clamped = max(0.0, min(1.0, prog))
        smooth = ease_io(clamped)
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
            draw_character(draw, hx=200, hy=790, scale=char_scale, pose_name=char_pose if clamped > 0.08 else "idle", t=t)

        st_txt = "CRITICAL: DUAL ENGINE LOSS (PL 1 + PL 2)" if done else "ALERT: ENG 2 FAIL — ENG 1 NORMAL"
        draw_hud(draw, "FLIGHT GE235 • COCKPIT PEDESTAL", st_txt, alert=True)

    return np.array(img)


def make_mp4(scene_mode: str, duration_sec: float, event_t: float, show_char: bool, char_scale: float, char_pose: str, out_path: str) -> str:
    total = max(15, int(duration_sec * FPS))
    writer = imageio.get_writer(out_path, fps=FPS, codec="libx264", pixelformat="yuv420p", macro_block_size=16)
    try:
        for i in range(total):
            t = i / FPS
            writer.append_data(render_frame(scene_mode, t, event_t, show_char, char_scale, char_pose))
    finally:
        writer.close()
    return out_path


st.set_page_config(page_title="1080p 2D Documentary Animator", layout="wide")
st.title("1080p 2D Documentary & Character Animator")

scene_mode = st.selectbox("Scene Preset", ["Engine 2 Failure (Part 3)", "Wrong Throttle Pulled (Part 4)"])
c1, c2 = st.columns(2)
with c1:
    duration_sec = st.slider("Duration (seconds)", 3.0, 10.0, 5.0, 0.5)
with c2:
    event_t = st.slider("Action Trigger Time (seconds)", 1.0, 7.0, 2.0, 0.2)

c3, c4, c5 = st.columns(3)
with c3:
    show_char = st.checkbox("Show 2D Character", value=True)
with c4:
    char_scale = st.slider("Character Scale", 1.0, 2.5, 1.8, 0.1)
with c5:
    char_pose = st.selectbox("Character Pose", ["pull_lever", "point_alert", "idle"])

out_file = "part3_engine2_1080p.mp4" if "Part 3" in scene_mode else "part4_throttle_1080p.mp4"

if st.button("Generate 1080p MP4", type="primary"):
    with st.spinner("Rendering 1080p MP4..."):
        saved = make_mp4(scene_mode, duration_sec, event_t, show_char, char_scale, char_pose, out_file)
    st.video(saved)
    with open(saved, "rb") as f:
        st.download_button("Download MP4 Video", data=f.read(), file_name=os.path.basename(saved), mime="video/mp4")
    
