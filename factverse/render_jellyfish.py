"""Main orchestrator for the FACTVERSE Immortal Jellyfish 2D animated Reel."""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import WIDTH, HEIGHT, FPS
from voiceover import generate_voiceover
from sound_design import generate_soundtrack
from subtitles import write_ass_subtitles, write_word_synced_ass_subtitles
from scenes_jellyfish import JellyfishAnimator

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT_DIR, exist_ok=True)

SCRIPT = (
    "What if I told you... there's an animal that can literally reverse its aging process? "
    "Deep beneath the ocean lives a tiny creature known as the immortal jellyfish. "
    "When it's injured, starving, or under extreme stress, something extraordinary can happen. "
    "Instead of simply dying... it can transform its adult body back into an earlier stage of its life. "
    "Almost like pressing the reset button on its biological clock. "
    "Scientists call this process transdifferentiation. "
    "It doesn't mean this creature can never die... but it has one of nature's most unbelievable survival tricks. "
    "Would you call that the closest thing to immortality? "
    "Follow Factverse for more mind-blowing facts."
)


def main() -> None:
    vo_wav = os.path.join(OUT_DIR, "jellyfish_vo.wav")
    sfx_wav = os.path.join(OUT_DIR, "jellyfish_sfx.wav")
    ass_path = os.path.join(OUT_DIR, "jellyfish_subs.ass")
    final_mp4 = os.path.join(OUT_DIR, "jellyfish_factverse_2d.mp4")

    print("1/4 Generating deep male documentary voiceover...")
    vo_dur = generate_voiceover(SCRIPT, vo_wav)
    total_dur = max(36.0, vo_dur + 1.2)
    print(f"    Voiceover duration: {vo_dur:.2f}s | Total video: {total_dur:.2f}s")

    s1_end = total_dur * 0.14
    s2_end = total_dur * 0.28
    s3_end = total_dur * 0.44
    s4_end = total_dur * 0.62
    s5_end = total_dur * 0.78
    s6_end = total_dur

    print("2/4 Generating cinematic underwater music & SFX...")
    generate_soundtrack(
        duration_s=total_dur,
        transition_times=[s1_end - 0.3, s2_end - 0.3, s3_end - 0.3, s4_end - 0.3, s5_end - 0.3],
        impact_times=[0.2, s3_end, s5_end],
        out_wav=sfx_wav,
    )

    print("3/4 Writing word-synced ASS subtitles...")
    words_json = vo_wav.replace(".wav", ".words.json")
    gold_words = {"reverse", "aging", "immortal", "jellyfish", "extreme", "stress", "earlier", "transdifferentiation", "survival", "factverse", "follow"}
    if os.path.exists(words_json) and os.path.getsize(words_json) > 10:
        write_word_synced_ass_subtitles(words_json, gold_words, ass_path)
    else:
        cues = [
            (0.2, s1_end - 0.1, r"An animal that can literally\N{\c&H0000D7FF&}reverse its aging process?{\c&H00FFFFFF&}"),
            (s1_end, s2_end - 0.1, r"Meet the {\c&H0000D7FF&}immortal jellyfish{\c&H00FFFFFF&},\NTurritopsis dohrnii."),
            (s2_end, s3_end - 0.1, r"When injured, starving, or under\N{\c&H0000D7FF&}extreme stress...{\c&H00FFFFFF&}"),
            (s3_end, s4_end - 0.1, r"It transforms its adult body back\Ninto an {\c&H0000D7FF&}earlier life stage.{\c&H00FFFFFF&}"),
            (s4_end, s5_end - 0.1, r"Scientists call this process\N{\c&H0000D7FF&}transdifferentiation.{\c&H00FFFFFF&}"),
            (s5_end, total_dur - 0.3, r"Not invincible—just nature's\N{\c&H0000D7FF&}ultimate survival trick. Follow FACTVERSE!{\c&H00FFFFFF&}"),
        ]
        write_ass_subtitles(cues, ass_path)

    print("4/4 Rendering 2D animated frames & assembling MP4...")
    total_frames = int(total_dur * FPS)
    animator = JellyfishAnimator()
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
            frame = animator.render_scene_3_stress(t - s2_end, s3_end - s2_end, t)
        elif t < s4_end:
            frame = animator.render_scene_4_reset(t - s3_end, s4_end - s3_end, t)
        elif t < s5_end:
            frame = animator.render_scene_5_science(t - s4_end, s5_end - s4_end, t)
        else:
            frame = animator.render_scene_6_ending(t - s5_end, s6_end - s5_end, t)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {proc.returncode}")

    print(f"DONE! Rendered: {final_mp4}")


if __name__ == "__main__":
    main()
