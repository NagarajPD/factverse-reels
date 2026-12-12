"""Main orchestrator for the FACTVERSE Venus 2D animated Reel."""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import WIDTH, HEIGHT, FPS
from voiceover import generate_voiceover
from sound_design import generate_soundtrack
from subtitles import write_ass_subtitles, write_word_synced_ass_subtitles
from scenes_venus import VenusAnimator

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT_DIR, exist_ok=True)

SCRIPT = (
    "Imagine living on a planet where your birthday comes before your day ends. "
    "Sounds impossible, right? Meet Venus. "
    "This mysterious planet takes around 243 Earth days to rotate once. "
    "But here's the crazy part... it takes only 225 Earth days to orbit the Sun. "
    "That means a single day on Venus lasts longer than its entire year! "
    "And that's not all. Venus spins backwards compared to most planets. "
    "Imagine waking up and seeing the Sun rise in the west. "
    "Space is absolutely insane. Follow Factverse for more mind-blowing facts."
)


def main() -> None:
    vo_wav = os.path.join(OUT_DIR, "voiceover.wav")
    sfx_wav = os.path.join(OUT_DIR, "soundtrack.wav")
    ass_path = os.path.join(OUT_DIR, "subtitles.ass")
    final_mp4 = os.path.join(OUT_DIR, "venus_factverse_2d.mp4")

    print("1/4 Generating deep male documentary voiceover...")
    vo_dur = generate_voiceover(SCRIPT, vo_wav)
    total_dur = max(36.0, vo_dur + 1.2)
    print(f"    Voiceover duration: {vo_dur:.2f}s | Total video: {total_dur:.2f}s")

    # Scene timings scaled to total_dur
    s1_end = total_dur * 0.13
    s2_end = total_dur * 0.27
    s3_end = total_dur * 0.58
    s4_end = total_dur * 0.84
    s5_end = total_dur

    print("2/4 Generating cinematic ambient soundtrack & SFX...")
    generate_soundtrack(
        duration_s=total_dur,
        transition_times=[s1_end - 0.3, s2_end - 0.3, s3_end - 0.3, s4_end - 0.3],
        impact_times=[0.2, s3_end, s4_end],
        out_wav=sfx_wav,
    )

    print("3/4 Writing word-synced ASS subtitles...")
    words_json = vo_wav.replace(".wav", ".words.json")
    gold_words = {"birthday", "venus", "243", "earth", "days", "225", "sun", "longer", "year", "backwards", "west", "factverse", "follow"}
    if os.path.exists(words_json) and os.path.getsize(words_json) > 10:
        write_word_synced_ass_subtitles(words_json, gold_words, ass_path)
    else:
        cues = [
            (0.2, s1_end - 0.1, r"Imagine living on a planet where your {\c&H0000D7FF&}birthday{\c&H00FFFFFF&}\Ncomes before your day ends."),
            (s1_end, s2_end - 0.1, r"Sounds impossible, right?\NMeet {\c&H0000D7FF&}Venus{\c&H00FFFFFF&}."),
            (s2_end, s2_end + (s3_end - s2_end) * 0.38, r"This mysterious planet takes around\N{\c&H0000D7FF&}243 Earth days{\c&H00FFFFFF&} to rotate once."),
            (s2_end + (s3_end - s2_end) * 0.39, s2_end + (s3_end - s2_end) * 0.72, r"But it takes only {\c&H0000D7FF&}225 Earth days{\c&H00FFFFFF&}\Nto orbit the Sun."),
            (s2_end + (s3_end - s2_end) * 0.73, s3_end - 0.1, r"A single day lasts {\c&H0000D7FF&}longer than\Nits entire year!{\c&H00FFFFFF&}"),
            (s3_end, s3_end + (s4_end - s3_end) * 0.48, r"Venus spins {\c&H0000D7FF&}backwards{\c&H00FFFFFF&}\Ncompared to most planets."),
            (s3_end + (s4_end - s3_end) * 0.49, s4_end - 0.1, r"Imagine seeing the Sun rise\Nin the {\c&H0000D7FF&}west{\c&H00FFFFFF&}."),
            (s4_end, total_dur - 0.3, r"Space is absolutely insane.\N{\c&H0000D7FF&}Follow FACTVERSE{\c&H00FFFFFF&} for more!"),
        ]
        write_ass_subtitles(cues, ass_path)

    print("4/4 Rendering 2D animated frames & assembling MP4...")
    total_frames = int(total_dur * FPS)
    animator = VenusAnimator()

    # Use relative path for ass filter to avoid Windows colon escaping
    rel_ass = os.path.relpath(ass_path, os.getcwd()).replace("\\", "/")

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", vo_wav,
        "-i", sfx_wav,
        "-filter_complex",
        f"[0:v]ass={rel_ass}[vout];[1:a]volume=1.0[a1];[2:a]volume=0.55[a2];[a1][a2]amix=inputs=2:duration=longest[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        final_mp4,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f in range(total_frames):
        t = f / FPS
        if t < s1_end:
            frame = animator.render_scene_1_hook(t, s1_end, t)
        elif t < s2_end:
            frame = animator.render_scene_2_intro(t - s1_end, s2_end - s1_end, t)
        elif t < s3_end:
            frame = animator.render_scene_3_explanation(t - s2_end, s3_end - s2_end, t)
        elif t < s4_end:
            frame = animator.render_scene_4_reveal(t - s3_end, s4_end - s3_end, t)
        else:
            frame = animator.render_scene_5_ending(t - s4_end, s5_end - s4_end, t)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {proc.returncode}")

    print(f"DONE! Rendered: {final_mp4}")


if __name__ == "__main__":
    main()
