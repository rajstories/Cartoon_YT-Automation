"""
Video Assembly Script — Ken Burns Effect
----------------------------------------
Folder structure expected:
  /images/         → your image files (jpg/png)
  voiceover.mp3    → Sarvam AI generated audio
  music.mp3        → background music

Run: python generate_video.py
"""

import os
import json
from moviepy.editor import (
    ImageClip, AudioFileClip, CompositeAudioClip,
    concatenate_videoclips
)
from moviepy.audio.fx.all import volumex

# ─────────────────────────────────────────
# CONFIG — Edit these
# ─────────────────────────────────────────

IMAGES_FOLDER   = "images"          # folder with your images
VOICEOVER_FILE  = "voiceover.mp3"   # Sarvam AI output
MUSIC_FILE      = "music.mp3"       # background music
OUTPUT_FILE     = "output.mp4"
MUSIC_VOLUME    = 0.15              # 0.0 to 1.0 (keep low so voice is clear)
VIDEO_SIZE      = (1920, 1080)      # output resolution
FPS             = 24

# ─────────────────────────────────────────
# SET DURATION PER IMAGE (seconds)
# Add or remove entries to match your images
# Images are processed in alphabetical order
# ─────────────────────────────────────────

IMAGE_DURATIONS = {
    "image_01.jpg": 5,
    "image_02.jpg": 6,
    "image_03.jpg": 5,
    "image_04.jpg": 7,
    "image_05.jpg": 5,
    "image_06.jpg": 6,
    "image_07.jpg": 5,
    "image_08.jpg": 6,
    "image_09.jpg": 5,
    "image_10.jpg": 6,
    # Add more images here...
}

# ─────────────────────────────────────────
# KEN BURNS EFFECT — picks random zoom/pan per image
# ─────────────────────────────────────────

import random
import numpy as np
from PIL import Image

def ken_burns(image_path, duration, output_size=(1920, 1080)):
    """Apply a slow zoom-in or pan effect to a single image."""

    img = Image.open(image_path).convert("RGB")
    img_w, img_h = img.size
    out_w, out_h = output_size

    # Scale image so it's at least 20% bigger than output (room to move)
    scale = max(out_w / img_w, out_h / img_h) * 1.2
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    img_array = np.array(img)

    # Randomly pick start and end crop positions
    effects = ["zoom_in", "zoom_out", "pan_right", "pan_left"]
    effect = random.choice(effects)

    frames = []
    n_frames = int(duration * FPS)

    for i in range(n_frames):
        t = i / n_frames  # progress 0.0 → 1.0

        if effect == "zoom_in":
            # Start zoomed out, end zoomed in
            current_scale = 1.0 + 0.15 * t
            crop_w = int(out_w / current_scale)
            crop_h = int(out_h / current_scale)
            x = (new_w - crop_w) // 2
            y = (new_h - crop_h) // 2

        elif effect == "zoom_out":
            current_scale = 1.15 - 0.15 * t
            crop_w = int(out_w / current_scale)
            crop_h = int(out_h / current_scale)
            x = (new_w - crop_w) // 2
            y = (new_h - crop_h) // 2

        elif effect == "pan_right":
            crop_w = out_w
            crop_h = out_h
            x = int(t * (new_w - crop_w) * 0.3)
            y = (new_h - crop_h) // 2

        else:  # pan_left
            crop_w = out_w
            crop_h = out_h
            x = int((1 - t) * (new_w - crop_w) * 0.3)
            y = (new_h - crop_h) // 2

        # Crop and resize to output
        cropped = img_array[y:y+crop_h, x:x+crop_w]
        frame_img = Image.fromarray(cropped).resize(output_size, Image.LANCZOS)
        frames.append(np.array(frame_img))

    # Build clip from frames
    clip = ImageClip(frames[0], duration=1/FPS)

    def make_frame(t):
        idx = min(int(t * FPS), len(frames) - 1)
        return frames[idx]

    from moviepy.editor import VideoClip
    video_clip = VideoClip(make_frame, duration=duration)
    return video_clip


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────

def main():
    print("🎬 Starting video assembly...\n")

    # 0. Validate required files and folders
    if not os.path.exists(IMAGES_FOLDER):
        print(f"❌ Error: '{IMAGES_FOLDER}' folder not found!")
        return
    
    if not os.path.isdir(IMAGES_FOLDER):
        print(f"❌ Error: '{IMAGES_FOLDER}' exists but is not a folder!")
        return
    
    if not os.path.exists(VOICEOVER_FILE):
        print(f"❌ Error: '{VOICEOVER_FILE}' not found!")
        return
    
    if not os.path.exists(MUSIC_FILE):
        print(f"❌ Error: '{MUSIC_FILE}' not found!")
        return

    # 1. Load images in order
    image_files = sorted([
        f for f in os.listdir(IMAGES_FOLDER)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ])

    if not image_files:
        print("❌ No images found in /images/ folder!")
        return

    print(f"✅ Found {len(image_files)} images")

    # 2. Build clips with Ken Burns
    clips = []
    for img_file in image_files:
        duration = IMAGE_DURATIONS.get(img_file, 5)  # default 5s if not set
        img_path = os.path.join(IMAGES_FOLDER, img_file)
        print(f"   Processing {img_file} → {duration}s")
        try:
            clip = ken_burns(img_path, duration, VIDEO_SIZE)
            clips.append(clip)
        except Exception as e:
            print(f"   ⚠️  Warning: Failed to process {img_file}: {e}")
            continue
    
    if not clips:
        print("❌ No clips were successfully created!")
        return

    # 3. Concatenate all clips
    print("\n🔗 Concatenating clips...")
    final_video = concatenate_videoclips(clips, method="compose")

    # 4. Load voiceover
    print("🎙️  Loading voiceover...")
    try:
        voiceover = AudioFileClip(VOICEOVER_FILE)
    except Exception as e:
        print(f"❌ Error loading voiceover: {e}")
        return

    # 5. Load background music + lower volume
    print("🎵  Loading background music...")
    try:
        music = AudioFileClip(MUSIC_FILE)
        music = music.fx(volumex, MUSIC_VOLUME)
    except Exception as e:
        print(f"❌ Error loading background music: {e}")
        return

    # Loop music if shorter than video
    if music.duration < final_video.duration:
        loops = int(final_video.duration / music.duration) + 1
        from moviepy.editor import concatenate_audioclips
        music = concatenate_audioclips([music] * loops)

    music = music.subclip(0, final_video.duration)
    
    # Trim voiceover if needed
    if voiceover.duration > final_video.duration:
        print(f"   ⚠️  Voiceover ({voiceover.duration:.1f}s) is longer than video ({final_video.duration:.1f}s), trimming...")
        voiceover_trimmed = voiceover.subclip(0, final_video.duration)
    else:
        voiceover_trimmed = voiceover.subclip(0, min(voiceover.duration, final_video.duration))

    # 6. Mix audio
    mixed_audio = CompositeAudioClip([voiceover_trimmed, music])
    final_video = final_video.set_audio(mixed_audio)

    # 7. Render
    print(f"\n🚀 Rendering → {OUTPUT_FILE} ...")
    try:
        final_video.write_videofile(
            OUTPUT_FILE,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=4,
            preset="fast"
        )
        print(f"\n✅ Done! Video saved as {OUTPUT_FILE}")
    except Exception as e:
        print(f"\n❌ Error during rendering: {e}")
        return


if __name__ == "__main__":
    main()