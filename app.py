import os
import streamlit as st
from scene_engine import render_mp4

st.set_page_config(page_title="2D Documentary & Character Animator", layout="wide")

st.title("1080p 2D Documentary & Character Animator")
st.caption("Render crisp 1920x1080 MP4 clips with schematic diagrams and 2D character poses.")

scene_mode = st.selectbox(
    "Scene Preset",
    ["Engine 2 Failure (Part 3)", "Wrong Throttle Pulled (Part 4)"],
)

c1, c2 = st.columns(2)
with c1:
    duration_sec = st.slider("Duration (seconds)", min_value=4.0, max_value=12.0, value=6.0, step=0.5)
with c2:
    event_time_sec = st.slider("Action Trigger Time (seconds)", min_value=1.0, max_value=8.0, value=2.4, step=0.2)

st.subheader("2D Character Rig Controls")
c3, c4, c5 = st.columns(3)
with c3:
    show_char = st.checkbox("Show 2D Character", value=True)
with c4:
    char_scale = st.slider("Character Scale", min_value=1.0, max_value=2.6, value=1.8, step=0.1)
with c5:
    char_pose = st.selectbox("Character Action Pose", ["pull_lever", "point_alert", "idle"])

out_path = "part3_engine2_1080p.mp4" if "Part 3" in scene_mode else "part4_throttle_1080p.mp4"

if st.button("Generate 1080p MP4", type="primary"):
    with st.spinner("Rendering 1080p frames into MP4..."):
        saved = render_mp4(
            scene_mode=scene_mode,
            duration_sec=duration_sec,
            event_time_sec=event_time_sec,
            show_char=show_char,
            char_scale=char_scale,
            char_pose=char_pose,
            out_path=out_path,
        )

    st.success(f"Generated: {saved}")
    st.video(saved)

    with open(saved, "rb") as f:
        st.download_button(
            label="Download MP4 Video",
            data=f.read(),
            file_name=os.path.basename(saved),
            mime="video/mp4",
        )
      
