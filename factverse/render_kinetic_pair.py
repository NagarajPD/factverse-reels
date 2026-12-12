"""Render kinetic-subtitle 60fps versions of both Venus and Jellyfish Reels."""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import WIDTH, HEIGHT, FPS
from subtitles import write_kinetic_ass_subtitles
from scenes_venus import VenusAnimator
from scenes_jellyfish import JellyfishAnimator

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def _probe_dur(wav_path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", wav_path],
        text=True,
    ).strip()
    return float(out)


def render_venus_kinetic() -> str:
    vo_wav = os.path.join(OUT_DIR, "voiceover.wav")
    sfx_wav = os.path.join(OUT_DIR, "soundtrack.wav")
    ass_path = os.path.join(OUT_DIR, "venus_kinetic.ass")
    out_mp4 = os.path.join(OUT_DIR, "venus_kinetic_2d.mp4")

    vo_dur = _probe_dur(vo_wav)
    total_dur = max(36.0, vo_dur + 1.2)
    s1, s2, s3, s4, s5 = total_dur * 0.13, total_dur * 0.27, total_dur * 0.58, total_dur * 0.84, total_dur

    cues = [
        (0.2, s1 - 0.1, "Imagine living on a planet where your birthday comes before your day ends.", {"birthday", "planet"}),
        (s1, s2 - 0.1, "Sounds impossible, right? Meet Venus.", {"venus", "impossible"}),
        (s2, s2 + (s3 - s2) * 0.38, "This mysterious planet takes around 243 Earth days to rotate once.", {"243", "earth", "days"}),
        (s2 + (s3 - s2) * 0.39, s2 + (s3 - s2) * 0.72, "But it takes only 225 Earth days to orbit the Sun.", {"225", "sun"}),
        (s2 + (s3 - s2) * 0.73, s3 - 0.1, "A single day lasts longer than its entire year!", {"longer", "year"}),
        (s3, s3 + (s4 - s3) * 0.48, "Venus spins backwards compared to most planets.", {"backwards", "venus"}),
        (s3 + (s4 - s3) * 0.49, s4 - 0.1, "Imagine seeing the Sun rise in the west.", {"west", "sun"}),
        (s4, total_dur - 0.3, "Space is absolutely insane. Follow FACTVERSE for more!", {"factverse", "follow"}),
    ]
    write_kinetic_ass_subtitles(cues, ass_path)

    rel_ass = os.path.relpath(ass_path, os.getcwd()).replace("\\", "/")
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", vo_wav, "-i", sfx_wav,
        "-filter_complex", f"[0:v]ass={rel_ass}[vout];[1:a]volume=1.0[a1];[2:a]volume=0.55[a2];[a1][a2]amix=inputs=2:duration=longest[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    anim = VenusAnimator()
    for f in range(int(total_dur * FPS)):
        t = f / FPS
        if t < s1:
            fr = anim.render_scene_1_hook(t, s1, t)
        elif t < s2:
            fr = anim.render_scene_2_intro(t - s1, s2 - s1, t)
        elif t < s3:
            fr = anim.render_scene_3_explanation(t - s2, s3 - s2, t)
        elif t < s4:
            fr = anim.render_scene_4_reveal(t - s3, s4 - s3, t)
        else:
            fr = anim.render_scene_5_ending(t - s4, s5 - s4, t)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_jellyfish_kinetic() -> str:
    vo_wav = os.path.join(OUT_DIR, "jellyfish_vo.wav")
    sfx_wav = os.path.join(OUT_DIR, "jellyfish_sfx.wav")
    ass_path = os.path.join(OUT_DIR, "jellyfish_kinetic.ass")
    out_mp4 = os.path.join(OUT_DIR, "jellyfish_kinetic_2d.mp4")

    vo_dur = _probe_dur(vo_wav)
    total_dur = max(36.0, vo_dur + 1.2)
    s1, s2, s3, s4, s5, s6 = (
        total_dur * 0.14, total_dur * 0.28, total_dur * 0.44,
        total_dur * 0.62, total_dur * 0.78, total_dur,
    )

    cues = [
        (0.2, s1 - 0.1, "An animal that can literally reverse its aging process?", {"reverse", "aging"}),
        (s1, s2 - 0.1, "Meet the immortal jellyfish, Turritopsis dohrnii.", {"immortal", "jellyfish"}),
        (s2, s3 - 0.1, "When injured, starving, or under extreme stress...", {"extreme", "stress"}),
        (s3, s4 - 0.1, "It transforms its adult body back into an earlier life stage.", {"earlier", "life", "stage"}),
        (s4, s5 - 0.1, "Scientists call this process transdifferentiation.", {"transdifferentiation"}),
        (s5, total_dur - 0.3, "Not invincible—just nature's ultimate survival trick. Follow FACTVERSE!", {"factverse", "follow", "survival"}),
    ]
    write_kinetic_ass_subtitles(cues, ass_path)

    rel_ass = os.path.relpath(ass_path, os.getcwd()).replace("\\", "/")
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", vo_wav, "-i", sfx_wav,
        "-filter_complex", f"[0:v]ass={rel_ass}[vout];[1:a]volume=1.0[a1];[2:a]volume=0.55[a2];[a1][a2]amix=inputs=2:duration=longest[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    anim = JellyfishAnimator()
    for f in range(int(total_dur * FPS)):
        t = f / FPS
        if t < s1:
            fr = anim.render_scene_1_hook(t, s1, t)
        elif t < s2:
            fr = anim.render_scene_2_intro(t - s1, s2 - s1, t)
        elif t < s3:
            fr = anim.render_scene_3_stress(t - s2, s3 - s2, t)
        elif t < s4:
            fr = anim.render_scene_4_reset(t - s3, s4 - s3, t)
        elif t < s5:
            fr = anim.render_scene_5_science(t - s4, s5 - s4, t)
        else:
            fr = anim.render_scene_6_ending(t - s5, s6 - s5, t)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()
    return out_mp4


if __name__ == "__main__":
    print("Rendering Venus Kinetic 2D...")
    print("DONE:", render_venus_kinetic())
    print("Rendering Jellyfish Kinetic 2D...")
    print("DONE:", render_jellyfish_kinetic())
