"""Read-only MP4 audit. Run python -B check_movie.py SlimeDuel.mp4."""
import argparse
import json
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image


from pace import to40
TIMES = tuple(to40(t) for t in (0.13,0.53,1.74,4.38,10.827,13.61,17.3,18.33,
                                 25.8,26.79,30.87,32.25,37.81,41.36,45.23,50.95))
W, H = 400, 225
FPS, SECONDS = 60, 40
FRAMES = FPS * SECONDS
QA = Path(__file__).resolve().parent / "qa"


def verified_fps(path):
    """Check the actual presentation cadence, including reordered H.264 frames."""
    packet_list = subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-copyts",
        "-i", str(path), "-map", "0:v:0", "-c:v", "copy", "-f", "framecrc", "-"
    ], capture_output=True, encoding="utf-8", errors="replace")
    if packet_list.returncode:
        raise ValueError("Cannot read video timestamps: " + packet_list.stderr[-500:])
    tb = re.search(r"^#tb 0:\s*(\d+)/(\d+)", packet_list.stdout, re.M)
    if not tb:
        raise ValueError("Missing video time base")
    num, den = map(int, tb.groups())
    packets = [line.split(",") for line in packet_list.stdout.splitlines()
               if line and not line.startswith("#")]
    if len(packets) != FRAMES:
        raise ValueError(f"Expected {FRAMES} timed video packets, got {len(packets)}")
    stamps = sorted((int(row[2]), int(row[3])) for row in packets)
    for i, (pts, duration) in enumerate(stamps):
        if pts*num*FPS != i*den or duration*num*FPS != den:
            raise ValueError(f"Frame {i} does not match the {FPS} fps timeline")
    return FPS


def audit(path, report):
    errors = report["errors"]
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner",
               "-nostats", "-xerror", "-err_detect", "explode", "-i", str(path)]
    # Decode audio without resampling or downmixing. Only inspect input metadata.
    audio = subprocess.run(command + ["-map", "0:a:0", "-vn", "-f", "f32le", "-"],
                           capture_output=True)
    log = audio.stderr.decode("utf-8", "replace")
    lines = log.split("Stream mapping:", 1)[0].splitlines()
    video_line = next((s for s in lines if "Video:" in s), "")
    audio_line = next((s for s in lines if "Audio:" in s), "")
    size = re.search(r"\b(\d{2,5})x(\d{2,5})\b", video_line)
    rate = re.search(r"([\d.]+) fps\b", video_line)
    sound = re.search(r"(\d+) Hz,\s*([^,]+)", audio_line)
    width, height = map(int, size.groups()) if size else (0, 0)
    fps = float(rate[1]) if rate else 0
    hz, layout = (int(sound[1]), sound[2].strip()) if sound else (0, "")
    report.update(width=width, height=height, fps=fps, audio_hz=hz, audio_layout=layout)
    if (width, height, fps) != (1920, 1080, FPS):
        errors.append(f"Expected 1920x1080 at {FPS} fps")
    try:
        report["timestamp_fps"] = verified_fps(path)
    except ValueError as exc:
        errors.append(str(exc))
    if (hz, layout) != (48000, "stereo"):
        errors.append("Expected 48000 Hz stereo")
    if audio.returncode or not audio.stdout:
        errors.append("Audio decode failed: " + log[-500:])
    elif hz and layout == "stereo":
        samples = np.frombuffer(audio.stdout, dtype="<f4").reshape(-1, 2)
        report["audio_seconds"] = len(samples) / hz
        if not np.isfinite(samples).all():
            errors.append("Non-finite audio")
        else:
            report["channel_peaks"] = np.abs(samples).max(axis=0).tolist()
            if min(report["channel_peaks"]) == 0:
                errors.append("Silent audio channel")
        if abs(len(samples) / hz - SECONDS) > .05:  # allow for AAC packet padding
            errors.append("Unexpected decoded audio duration")

    # Passthrough preserves frame count. Area averaging reduces compression noise.
    targets = [int(t * (fps or FPS) + .5) for t in TIMES]
    sheet = Image.new("RGB", (4 * W, 4 * H))
    blank, duplicates, freezes = [], [], []
    count, start, previous = 0, 0, None
    minimum = 255.
    decode = command + ["-loglevel", "error", "-map", "0:v:0", "-an", "-fps_mode", "passthrough", "-vf",
                        f"scale={W}:{H}:flags=area", "-pix_fmt", "rgb24",
                        "-f", "rawvideo", "-"]
    # One still interval is at least half a second of negligible frame differences.
    def end_run():
        if count - start >= round((fps or FPS) * .5):
            freezes.append([start, count - 1])

    with subprocess.Popen(decode, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        while True:
            raw = proc.stdout.read(W * H * 3)
            if not raw:
                break
            if len(raw) != W * H * 3:
                errors.append(f"Partial video frame {count}")
                break
            frame = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
            if count in targets:
                tile = targets.index(count)
                sheet.paste(Image.fromarray(frame), (tile % 4 * W, tile // 4 * H))
            if frame.max() <= 5 or frame.min() >= 250 or np.ptp(frame, axis=(0, 1)).max() <= 4:
                blank.append(count)
            if previous is not None:
                difference = np.abs(np.subtract(frame, previous, dtype=np.int16))
                mean = float(difference.mean())
                minimum = min(minimum, mean)
                if mean == 0:
                    duplicates.append(count)
                if mean > .12 or difference.max() > 12:
                    end_run()
                    start = count
            previous = frame
            count += 1
        end_run()
        message = proc.stderr.read().decode("utf-8", "replace")
        status = proc.wait()
    report.update(frames=count, video_seconds=count / fps if fps else None,
                  video_decode_exit=status, blank_frames=blank, duplicate_frames=duplicates,
                  frozen_ranges=freezes, minimum_mean_rgb_delta=minimum if count > 1 else None,
                  preview_frames=targets, preview_seconds=list(TIMES))
    if status:
        errors.append("Video decode failed: " + message[-500:])
    if count != FRAMES:
        errors.append(f"Expected {FRAMES} frames, got {count}")
    if blank or freezes:
        errors.append("Blank frame or frozen interval detected")
    if count > max(targets):
        sheet.save(QA / ("compact.jpg" if SECONDS==30 else "film.jpg"), quality=95, subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path, nargs="?", default=QA.parent/"SlimeDuel.mp4")
    path = parser.parse_args().movie.resolve()
    global FRAMES, SECONDS, TIMES
    if path.name.lower() == "compact.mp4":
        SECONDS = 30
        FRAMES = FPS * SECONDS
        TIMES = tuple(t*.75 for t in TIMES)
    QA.mkdir(exist_ok=True)
    report = {"movie": path.name, "errors": []}
    try:
        audit(path, report)
    except (OSError, ValueError, RuntimeError) as exc:
        report["errors"].append(str(exc))
    report["passed"] = not report["errors"]
    output = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    (QA / ("compact.json" if SECONDS==30 else "final.json")).write_text(output + "\n", encoding="utf-8")
    print(output)
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
