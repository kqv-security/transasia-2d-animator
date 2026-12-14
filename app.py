import json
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


def draw_bg(draw: ImageDraw.ImageDraw, t: float, show_grid: bool, bg_theme: str):
    if bg_theme == "Pure Dark Explainer":
        c_top, c_bot = (8, 12, 20), (14, 20, 32)
    elif bg_theme == "Deep Navy Documentary":
        c_top, c_bot = (11, 23, 42), (18, 38, 66)
    else:
        c_top, c_bot = (14, 18, 28), (26, 32, 48)

    for y in range(0, H, 8):
        ratio = y / H
        r = int(c_top[0] + ratio * (c_bot[0] - c_top[0]))
        g = int(c_top[1] + ratio * (c_bot[1] - c_top[1]))
        b = int(c_top[2] + ratio * (c_bot[2] - c_top[2]))
        draw.rectangle([0, y, W, y + 8], fill=(r, g, b))

    if show_grid:
        step = 96
        oy = int((t * 160) % step)
        for x in range(0, W, step):
            draw.line([(x, 0), (x, H)], fill=(32, 54, 86), width=1)
        for y in range(oy, H, step):
            draw.line([(0, y), (W, y)], fill=(32, 54, 86), width=1)


def render_custom_frame(cfg: dict, t: float) -> np.ndarray:
    img = Image.new("RGB", (W, H), (11, 23, 42))
    draw = ImageDraw.Draw(img)

    draw_bg(draw, t, cfg["show_grid"], cfg["bg_theme"])

    trig = t >= cfg["event_t"]
    elapsed = max(0.0, t - cfg["event_t"])
    prog = max(0.0, min(1.0, (t - cfg["event_t"]) / max(0.2, cfg["anim_dur"])))
    smooth = ease_io(prog)

    shake_x = int(math.sin(t * 42) * 8) if (trig and cfg["motion"] == "alert_shake") else 0
    pan_x = int(smooth * 120) if cfg["motion"] == "pan_right" else 0
    zoom_pulse = 1.0 + (0.06 * smooth if cfg["motion"] == "zoom_in" else 0.0)

    # Top HUD bar
    draw.rounded_rectangle([42, 36, 920, 146], radius=12, fill=(10, 17, 30), outline=(70, 95, 130), width=2)
    draw.text((66, 52), cfg["hud_top"], fill=(155, 192, 245), font=get_font(20, bold=True))
    st_col = (255, 82, 82) if trig else (74, 222, 128)
    draw.text((66, 94), cfg["hud_alert"] if trig else cfg["hud_normal"], fill=st_col, font=get_font(25, bold=True))

    archetype = cfg["archetype"]
    cx = int(W * 0.48) + shake_x + pan_x
    cy = int(H * 0.54)

    if archetype == "Dual-Lever / Bar Comparison":
        pw = int(620 * zoom_pulse)
        ph = int(640 * zoom_pulse)
        px, py = cx - pw // 2, cy - ph // 2
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=24, fill=(20, 31, 48), outline=(90, 120, 160), width=4)
        draw.text((px + 36, py + 28), cfg["panel_title"], fill=(165, 195, 240), font=get_font(24, bold=True))

        bar_top, bar_bot = py + 110, py + ph - 90
        bar_h = bar_bot - bar_top
        lx, rx = cx - 130, cx + 130
        for bx in (lx, rx):
            draw.rounded_rectangle([bx - 16, bar_top, bx + 16, bar_bot], radius=14, fill=(8, 13, 22), outline=(65, 90, 125), width=3)

        r_y = int(bar_top + 0.15 * bar_h)
        l_y = int(bar_top + (0.15 + smooth * 0.78) * bar_h)
        l_col = (255, 59, 48) if prog > 0.1 else (74, 222, 128)
        draw.rounded_rectangle([lx - 68, l_y - 24, lx + 68, l_y + 24], radius=12, fill=(75, 90, 112), outline=l_col, width=4)
        draw.text((lx - 36, l_y - 12), cfg["left_label"], fill=(255, 255, 255), font=get_font(20, bold=True))
        draw.rounded_rectangle([rx - 68, r_y - 24, rx + 68, r_y + 24], radius=12, fill=(75, 90, 112), outline=(255, 59, 48), width=4)
        draw.text((rx - 36, r_y - 12), cfg["right_label"], fill=(255, 255, 255), font=get_font(20, bold=True))

    elif archetype == "Tactical Alert + Callout":
        rad = int((140 + 18 * abs(math.sin(elapsed * 6))) * zoom_pulse) if trig else int(130 * zoom_pulse)
        ring_col = (255, 59, 48) if trig else (56, 189, 248)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(22, 34, 54), outline=ring_col, width=6)
        draw.ellipse([cx - rad // 2, cy - rad // 2, cx + rad // 2, cy + rad // 2], outline=ring_col, width=3)
        draw.text((cx - 140, cy - 16), cfg["panel_title"], fill=(248, 250, 252), font=get_font(26, bold=True))

    else:
        # Clean Minimalist Explainer card
        bw, bh = int(780 * zoom_pulse), int(340 * zoom_pulse)
        bx0, by0 = cx - bw // 2, cy - bh // 2
        draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=22, fill=(16, 26, 44), outline=(100, 140, 190), width=3)
        draw.text((bx0 + 36, by0 + 36), cfg["panel_title"], fill=(125, 211, 252), font=get_font(30, bold=True))
        draw.text((bx0 + 36, by0 + 96), cfg["callout_title"], fill=(255, 255, 255), font=get_font(26, bold=True))
        draw.text((bx0 + 36, by0 + 150), cfg["callout_sub"], fill=(203, 213, 225), font=get_font(22, bold=False))

    # Right-side dynamic callout box on trigger
    if trig or archetype == "Clean Minimalist Explainer":
        card_x, card_y = 1230, 320
        border_c = (255, 59, 48) if trig else (100, 140, 190)
        bg_c = (38, 12, 16) if trig else (16, 26, 44)
        draw.rounded_rectangle([card_x, card_y, card_x + 620, card_y + 210], radius=16, fill=bg_c, outline=border_c, width=3)
        draw.text((card_x + 26, card_y + 24), cfg["callout_title"], fill=(255, 92, 92) if trig else (125, 211, 252), font=get_font(28, bold=True))
        draw.text((card_x + 26, card_y + 78), cfg["callout_sub"], fill=(241, 245, 249), font=get_font(21, bold=False))
        draw.text((card_x + 26, card_y + 128), f"t = {t:.1f}s  |  progress = {int(smooth * 100)}%", fill=(148, 163, 184), font=get_font(19, bold=False))

    if cfg["show_char"]:
        active_pose = cfg["char_pose"] if trig else "idle"
        draw_character(draw, hx=210, hy=800, scale=cfg["char_scale"], pose_name=active_pose, t=t)

    return np.array(img)


def make_mp4(cfg: dict, out_path: str) -> str:
    total = max(15, int(cfg["duration_sec"] * FPS))
    writer = imageio.get_writer(out_path, fps=FPS, codec="libx264", pixelformat="yuv420p", macro_block_size=16)
    try:
        for i in range(total):
            t = i / FPS
            writer.append_data(render_custom_frame(cfg, t))
    finally:
        writer.close()
    return out_path


st.set_page_config(page_title="Custom 1080p 2D Studio", layout="wide")
st.title("Custom 1080p 2D Documentary & Character Studio")
st.caption("Apni marzi ke scenes, text, timing, camera motion, aur 2D character poses UI se banayein.")

archetype = st.selectbox(
    "Scene Type",
    ["Dual-Lever / Bar Comparison", "Tactical Alert + Callout", "Clean Minimalist Explainer"],
)

bg_theme = st.selectbox(
    "Background Style",
    ["Deep Navy Documentary", "Pure Dark Explainer", "Slate Tactical"],
)
show_grid = st.checkbox("Show Tactical Grid", value=True)

c1, c2, c3 = st.columns(3)
with c1:
    duration_sec = st.slider("Clip Duration (sec)", 2.0, 12.0, 5.0, 0.5)
with c2:
    event_t = st.slider("Action Trigger Time (sec)", 0.5, 10.0, 1.8, 0.2)
with c3:
    anim_dur = st.slider("Action Transition Length (sec)", 0.4, 4.0, 1.3, 0.1)

motion = st.selectbox("Camera Motion", ["static", "zoom_in", "pan_right", "alert_shake"])

st.subheader("Custom Text & Labels")
t1, t2 = st.columns(2)
with t1:
    hud_top = st.text_input("Top HUD Line", "CUSTOM SCENE • 1080P TIMELINE")
    hud_normal = st.text_input("Normal Status Text", "STATUS: NOMINAL")
    hud_alert = st.text_input("Triggered Status Text", "ALERT: CRITICAL EVENT TRIGGERED")
with t2:
    panel_title = st.text_input("Main Panel / Diagram Title", "SYSTEM COMPARISON")
    callout_title = st.text_input("Callout Box Title", "KEY SHIFT DETECTED")
    callout_sub = st.text_input("Callout Box Subtitle", "Value moved to target state")

l1, l2 = st.columns(2)
with l1:
    left_label = st.text_input("Left Bar / Lever Label", "LEFT A")
with l2:
    right_label = st.text_input("Right Bar / Lever Label", "RIGHT B")

st.subheader("2D Character Rig")
ch1, ch2, ch3 = st.columns(3)
with ch1:
    show_char = st.checkbox("Show 2D Character", value=True)
with ch2:
    char_scale = st.slider("Character Scale", 1.0, 2.5, 1.8, 0.1)
with ch3:
    char_pose = st.selectbox("Triggered Character Pose", ["pull_lever", "point_alert", "idle"])

cfg = {
    "archetype": archetype,
    "bg_theme": bg_theme,
    "show_grid": show_grid,
    "duration_sec": duration_sec,
    "event_t": event_t,
    "anim_dur": anim_dur,
    "motion": motion,
    "hud_top": hud_top,
    "hud_normal": hud_normal,
    "hud_alert": hud_alert,
    "panel_title": panel_title,
    "callout_title": callout_title,
    "callout_sub": callout_sub,
    "left_label": left_label,
    "right_label": right_label,
    "show_char": show_char,
    "char_scale": char_scale,
    "char_pose": char_pose,
}

with st.expander("Save / Load Scene JSON Preset"):
    json_str = st.text_area("Copy this JSON to save your scene, or paste saved JSON below", value=json.dumps(cfg, indent=2), height=160)
    if st.button("Apply Pasted JSON"):
        try:
            loaded = json.loads(json_str)
            if isinstance(loaded, dict):
                cfg.update({k: v for k, v in loaded.items() if k in cfg})
                st.success("JSON preset applied to current render.")
        except Exception as e:
            st.error(f"Invalid JSON: {e}")

if st.button("Generate 1080p MP4", type="primary"):
    out_file = "custom_scene_1080p.mp4"
    with st.spinner("Rendering custom 1080p MP4..."):
        saved = make_mp4(cfg, out_file)
    st.video(saved)
    with open(saved, "rb") as f:
        st.download_button("Download MP4 Video", data=f.read(), file_name=out_file, mime="video/mp4")
                   
