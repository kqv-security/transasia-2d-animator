import math
from PIL import ImageDraw


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - pow(-2 * x + 2, 3) / 2


def limb_end(x: float, y: float, angle_deg: float, length: float):
    rad = math.radians(angle_deg)
    return x + math.sin(rad) * length, y + math.cos(rad) * length


POSES = {
    "idle": {
        "torso_tilt": 0.0,
        "head_tilt": 0.0,
        "l_upper": 12.0,
        "l_lower": 18.0,
        "r_upper": -12.0,
        "r_lower": -18.0,
        "l_leg": 6.0,
        "r_leg": -6.0,
        "expression": "neutral",
    },
    "point_alert": {
        "torso_tilt": -4.0,
        "head_tilt": -6.0,
        "l_upper": 15.0,
        "l_lower": 20.0,
        "r_upper": -68.0,
        "r_lower": -55.0,
        "l_leg": 8.0,
        "r_leg": -8.0,
        "expression": "alert",
    },
    "pull_lever": {
        "torso_tilt": 10.0,
        "head_tilt": 14.0,
        "l_upper": 25.0,
        "l_lower": 42.0,
        "r_upper": -22.0,
        "r_lower": -48.0,
        "l_leg": 10.0,
        "r_leg": -10.0,
        "expression": "shocked",
    },
}


def interpolate_pose(pose_a: dict, pose_b: dict, alpha: float) -> dict:
    s = ease_in_out(alpha)
    out = {}
    for k in ("torso_tilt", "head_tilt", "l_upper", "l_lower", "r_upper", "r_lower", "l_leg", "r_leg"):
        out[k] = lerp(pose_a[k], pose_b[k], s)
    out["expression"] = pose_b["expression"] if alpha >= 0.5 else pose_a["expression"]
    return out
  def draw_character(
    draw: ImageDraw.ImageDraw,
    hip_x: float,
    hip_y: float,
    scale: float = 1.0,
    pose_name: str = "idle",
    next_pose_name: str | None = None,
    blend: float = 0.0,
    t: float = 0.0,
    outline_color=(12, 18, 28),
    fill_color=(238, 245, 255),
    accent_color=(255, 82, 82),
):
    p0 = POSES.get(pose_name, POSES["idle"])
    p1 = POSES.get(next_pose_name, p0) if next_pose_name else p0
    pose = interpolate_pose(p0, p1, blend)

    breath = math.sin(t * 3.5) * 2.5 * scale
    torso_len = 74 * scale
    head_r = 26 * scale
    u_arm = 42 * scale
    l_arm = 40 * scale
    leg_len = 56 * scale
    stroke_w = max(3, int(4.5 * scale))

    shoulder_x, shoulder_y = limb_end(hip_x, hip_y, pose["torso_tilt"], -(torso_len + breath * 0.4))
    neck_x, neck_y = limb_end(shoulder_x, shoulder_y, pose["torso_tilt"], -10 * scale)
    head_cx, head_cy = limb_end(neck_x, neck_y, pose["torso_tilt"] + pose["head_tilt"], -(head_r + 6 * scale))

    for leg_ang in (pose["l_leg"], pose["r_leg"]):
        fx, fy = limb_end(hip_x, hip_y, leg_ang, leg_len)
        draw.line([(hip_x, hip_y), (fx, fy)], fill=outline_color, width=stroke_w + 4)
        draw.line([(hip_x, hip_y), (fx, fy)], fill=fill_color, width=max(2, stroke_w - 1))

    draw.line([(hip_x, hip_y), (shoulder_x, shoulder_y)], fill=outline_color, width=stroke_w + 7)
    draw.line([(hip_x, hip_y), (shoulder_x, shoulder_y)], fill=fill_color, width=stroke_w + 2)

    for u_ang, l_ang, is_right in (
        (pose["l_upper"], pose["l_lower"], False),
        (pose["r_upper"], pose["r_lower"], True),
    ):
        elbow_x, elbow_y = limb_end(shoulder_x, shoulder_y, u_ang, u_arm)
        hand_x, hand_y = limb_end(elbow_x, elbow_y, l_ang, l_arm)
        arm_col = accent_color if (is_right and pose["expression"] != "neutral") else fill_color
        draw.line([(shoulder_x, shoulder_y), (elbow_x, elbow_y)], fill=outline_color, width=stroke_w + 4)
        draw.line([(shoulder_x, shoulder_y), (elbow_x, elbow_y)], fill=arm_col, width=max(2, stroke_w - 1))
        draw.line([(elbow_x, elbow_y), (hand_x, hand_y)], fill=outline_color, width=stroke_w + 4)
        draw.line([(elbow_x, elbow_y), (hand_x, hand_y)], fill=arm_col, width=max(2, stroke_w - 1))
        draw.ellipse(
            [hand_x - 6 * scale, hand_y - 6 * scale, hand_x + 6 * scale, hand_y + 6 * scale],
            fill=arm_col,
            outline=outline_color,
            width=max(2, stroke_w - 1),
        )

    draw.ellipse(
        [head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r],
        fill=fill_color,
        outline=outline_color,
        width=stroke_w,
    )

    eye_y = head_cy - 2 * scale
    l_eye_x = head_cx - 8 * scale
    r_eye_x = head_cx + 8 * scale
    eye_r = 3.2 * scale

    draw.ellipse([l_eye_x - eye_r, eye_y - eye_r, l_eye_x + eye_r, eye_y + eye_r], fill=outline_color)
    draw.ellipse([r_eye_x - eye_r, eye_y - eye_r, r_eye_x + eye_r, eye_y + eye_r], fill=outline_color)

    if pose["expression"] == "shocked":
        draw.ellipse(
            [head_cx - 5 * scale, head_cy + 8 * scale, head_cx + 5 * scale, head_cy + 16 * scale],
            fill=accent_color,
            outline=outline_color,
            width=2,
        )
    elif pose["expression"] == "alert":
        draw.line(
            [(l_eye_x - 5 * scale, eye_y - 6 * scale), (l_eye_x + 3 * scale, eye_y - 4 * scale)],
            fill=accent_color,
            width=2,
        )
        draw.line(
            [(r_eye_x - 3 * scale, eye_y - 4 * scale), (r_eye_x + 5 * scale, eye_y - 6 * scale)],
            fill=accent_color,
            width=2,
        )
        draw.line(
            [(head_cx - 6 * scale, head_cy + 11 * scale), (head_cx + 6 * scale, head_cy + 11 * scale)],
            fill=outline_color,
            width=2,
        )
    else:
        draw.line(
            [(head_cx - 5 * scale, head_cy + 11 * scale), (head_cx + 5 * scale, head_cy + 11 * scale)],
            fill=outline_color,
            width=2,
        )
          
