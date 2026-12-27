"""Run python -B deliver.py after rendering visual.mp4 and building mix.wav."""
import hashlib
import json
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np

from check_movie import FPS, FRAMES, verified_fps
from soundmix import CUES, SR, read


ROOT = Path(__file__).resolve().parent
FIRST = 1527  # Zero-based frame, 25.45 s. The final frame is 1799.
SAMPLES_PER_FRAME = SR // FPS
FF = [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-hide_banner', '-v', 'error', '-xerror']
AAC = ['-c:a', 'aac', '-ar', str(SR), '-ac', '2', '-b:a', '256k', '-movflags', '+faststart']


def cue_list(folder, mix):
    for file in ('audio.json', 'mix.json'):
        metadata = folder/file
        if not metadata.is_file():
            continue
        data = json.loads(metadata.read_text(encoding='utf-8'))
        digest = data.get('sha256', {}).get('mix.wav')
        if digest and digest != hashlib.sha256(mix.read_bytes()).hexdigest():
            raise ValueError(f'{file} and mix.wav disagree. Rebuild with soundmix.py.')
        if data.get('cues'):
            return [(entry['event'], float(entry['sec'])) for entry in data['cues']]
    return list(CUES.items())


def decoded_audio(path, expected_length):
    pcm = subprocess.check_output(FF + ['-i', str(path), '-map', '0:a:0',
                                       '-vn', '-f', 'f32le', 'pipe:1'])
    audio = np.frombuffer(pcm, dtype='<f4').reshape(-1, 2)
    # AAC can have a partially occupied final 1024-sample packet.
    if abs(len(audio)-expected_length) >= 1024 or not np.isfinite(audio).all():
        raise ValueError(f'Invalid decoded audio in {path.name}')
    return audio[:expected_length].mean(axis=1)


def compare(path, samples, events, first=0):
    """Match each cue against the decoded AAC within a +/-50 ms search radius."""
    expected = samples[first*SAMPLES_PER_FRAME:].mean(axis=1).astype(np.float32)
    radius, search = SR//10, SR//20
    # Preserve lag sign at frame zero by padding the search, not the reference.
    decoded = np.pad(decoded_audio(path, len(expected)), (search, search+1024))
    checks = []
    for name, sec in events:
        pos = round(sec*SR) - first*SAMPLES_PER_FRAME
        if first and pos < 0:
            continue
        if not 0 <= pos < len(expected):
            raise ValueError(f'Cue {name} outside movie at {sec} s')
        i, j = max(0, pos-radius), min(len(expected), pos+radius)
        a = expected[i:j]
        b = decoded[i:j+2*search]
        # Normalize each candidate window independently so a louder neighbour
        # cannot win the search simply because it has more energy.
        power = np.r_[0., np.cumsum(b*b, dtype=np.float64)]
        norm = np.sqrt(np.dot(a,a)*(power[len(a):]-power[:-len(a)]))
        corr = np.correlate(b, a, 'valid') / np.maximum(norm, 1e-16)
        best = int(corr.argmax())
        lag = best-search
        score = float(np.clip(corr[best], -1., 1.))
        checks.append(dict(event=name, sec=sec, nearest_frame=round(sec*FPS),
                           offset_samples=lag, correlation=round(score, 7),
                           passed=abs(lag)<48 and score>.94))
    if not checks:
        raise ValueError(f'No cue within {path.name}')
    return dict(cue_count=len(checks), cues=checks,
                max_abs_offset_samples=max(abs(c['offset_samples']) for c in checks),
                min_correlation=min(c['correlation'] for c in checks),
                passed=all(c['passed'] for c in checks))


def deliver(visual, mix, movie, preview, report):
    report.parent.mkdir(exist_ok=True)
    events = cue_list(mix.parent/'qa', mix)
    samples = read(mix)
    inputs = FF + ['-y', '-i', str(visual), '-i', str(mix), '-map', '0:v:0', '-map', '1:a:0']
    subprocess.run(inputs + ['-c:v', 'copy', *AAC, str(movie)], check=True)
    fps = verified_fps(movie)
    result = compare(movie, samples, events)
    result.update(movie=movie.name, fps=fps, frames=FRAMES, sample_rate=SR)

    # Decode and trim at the exact frame, independent of GOP boundaries.
    # Both encodes use the original PCM so no AAC priming is inherited.
    subprocess.run(inputs + [
        '-vf', f'trim=start_frame={FIRST}:end_frame={FRAMES},setpts=PTS-STARTPTS',
        '-af', f'atrim=start_sample={FIRST*SAMPLES_PER_FRAME},asetpts=PTS-STARTPTS',
        '-fps_mode', 'passthrough', '-c:v', 'libx264', '-threads', '4',
        '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', *AAC, str(preview)
    ], check=True)
    count, duration = imageio_ffmpeg.count_frames_and_secs(str(preview))
    last = compare(preview, samples, events, FIRST)
    last.update(movie=preview.name, first_frame=FIRST, frames=count, duration_s=duration,
                start_s=FIRST/fps, expected_frames=FRAMES-FIRST)
    last['passed'] &= count == FRAMES-FIRST and abs(duration-count/fps)<1/fps
    result['last_cut'] = last
    result['passed'] &= last['passed']
    report.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(f"{movie.name} {FRAMES} frames, {result['cue_count']} cues, "
          f"max lag {result['max_abs_offset_samples']} samples, "
          f"min correlation {result['min_correlation']}")
    print(f"{preview.name} {count} frames, {duration:.3f}s, {last['cue_count']} cues")
    if not result['passed']:
        raise RuntimeError(f'Export audit failed. See {report.name}.')
    return result


if __name__ == '__main__':
    deliver(ROOT/'visual.mp4', ROOT/'mix.wav', ROOT/'SlimeDuel.mp4',
            ROOT/'LastCut.mp4', ROOT/'qa'/'sync.json')
