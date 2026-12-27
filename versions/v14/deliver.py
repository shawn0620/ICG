"""Run python -B deliver.py for the 51 s master, 4.55 s tail and 1.7x class cut."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
import numpy as np

from soundmix import CUES, FPS, N, SR, read


ROOT = Path(__file__).resolve().parent
FRAMES = (N//SR)*FPS
FIRST = FRAMES-273  # Zero-based frame 2787, 46.45 s.
COMPACT = 30*FPS
SPEED = FRAMES/COMPACT
LIMIT = 85*1024**2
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


def check_video(path, count):
    """Inspect actual presentation times, including reordered H.264 packets."""
    crc = subprocess.check_output(FF+['-copyts', '-i', str(path), '-map', '0:v:0',
                                      '-c:v', 'copy', '-f', 'framecrc', '-'],text=True)
    clock = re.search(r'^#tb 0:\s*(\d+)/(\d+)',crc,re.M)
    if not clock:
        raise ValueError(f'{path.name} missing time base')
    num,den = map(int,clock.groups())
    rows = [r.split(',') for r in crc.splitlines() if r and not r.startswith('#')]
    stamps = sorted((int(r[2]),int(r[3])) for r in rows)
    if len(stamps)!=count:
        raise ValueError(f'{path.name} expected {count} frames, got {len(stamps)}')
    for i,(pts,duration) in enumerate(stamps):
        if pts*num*FPS!=i*den or duration*num*FPS!=den:
            raise ValueError(f'{path.name} irregular timing at frame {i}')
    return dict(movie=path.name,frames=count,fps=FPS,duration_s=count/FPS,
                size_bytes=path.stat().st_size,sample_rate=SR)


def decoded_audio(path, expected_length):
    pcm = subprocess.check_output(FF + ['-i', str(path), '-map', '0:a:0',
                                       '-vn', '-f', 'f32le', 'pipe:1'])
    audio = np.frombuffer(pcm, dtype='<f4').reshape(-1, 2)
    # AAC can have a partially occupied final 1024-sample packet.
    if not expected_length <= len(audio) < expected_length+1024 or not np.isfinite(audio).all():
        raise ValueError(f'Invalid decoded audio in {path.name}')
    if np.abs(audio).max()>=1 or np.abs(audio).max(axis=0).min()<.01:
        raise ValueError(f'{path.name} audio has clipping or a silent channel')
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


def compact_cut(visual, mix, compact, events):
    """Choose the nearest source frame for each compact frame. Compare AAC to the actual
    time-compressed PCM because atempo moves individual waveforms locally.
    """
    length = COMPACT*SAMPLES_PER_FRAME
    chain = f'atempo={SPEED},apad=whole_len={length},atrim=end_sample={length}'
    raw = subprocess.check_output(FF+['-i',str(mix),'-af',chain,'-f','f32le','pipe:1'])
    fast = np.frombuffer(raw,dtype='<f4').reshape(length,2)
    if not np.isfinite(fast).all() or np.max(abs(fast))>=1.:
        raise ValueError('Invalid PCM after time compression')
    # Frame i needs the nearest source frame to 17*i/10, with half frames up.
    # Use an integer output time base to avoid any duplicate timestamps.
    select = f"eq(n,floor(round(n*{COMPACT}/{FRAMES})*{FRAMES}/{COMPACT}+0.5))"
    subprocess.run(FF+[
        '-y','-i',str(visual),'-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0',
        '-map','0:v:0','-map','1:a:0',
        '-vf',f"select='{select}',settb=expr=1/{FPS},setpts=N",
        '-fps_mode','passthrough','-c:v','libx264','-threads','6',
        '-preset','veryfast','-crf','16','-maxrate','21M','-bufsize','16M',
        '-pix_fmt','yuv420p',*AAC,str(compact)
    ],input=raw,check=True)
    data = check_video(compact,COMPACT)
    data.update(compare(compact,fast,[(name,sec/SPEED) for name,sec in events]))
    data.update(tempo=SPEED,reference='atempo PCM',limit_bytes=LIMIT,
                average_bps=data['size_bytes']*8/data['duration_s'])
    data['passed'] &= data['size_bytes'] < LIMIT and data['average_bps'] < 22e6
    return data


def deliver(visual, mix, movie, preview, report, compact=None):
    compact = compact or movie.with_name('Compact.mp4')
    report.parent.mkdir(exist_ok=True)
    events = cue_list(mix.parent/'qa',mix)
    samples = read(mix)
    inputs = FF+['-y','-i',str(visual),'-i',str(mix),'-map','0:v:0','-map','1:a:0']
    subprocess.run(inputs+['-c:v','copy',*AAC,str(movie)],check=True)
    result = check_video(movie,FRAMES)
    result.update(compare(movie,samples,events))

    # Use the original PCM for every output, avoiding successive AAC encodes.
    subprocess.run(inputs+[
        '-vf',f'trim=start_frame={FIRST}:end_frame={FRAMES},setpts=PTS-STARTPTS',
        '-af',f'atrim=start_sample={FIRST*SAMPLES_PER_FRAME},asetpts=PTS-STARTPTS',
        '-fps_mode','passthrough','-c:v','libx264','-threads','4',
        '-preset','veryfast','-crf','15','-pix_fmt','yuv420p',*AAC,str(preview)
    ],check=True)
    last = check_video(preview,FRAMES-FIRST)
    last.update(compare(preview,samples,events,FIRST))
    last.update(first_frame=FIRST,start_s=FIRST/FPS,expected_frames=FRAMES-FIRST)
    short = compact_cut(visual,mix,compact,events)
    result['last_cut'] = last
    result['compact'] = short
    result['passed'] &= last['passed'] and short['passed']
    report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for item in (result,last,short):
        print(f"{item['movie']} {item['frames']} frames, {item['duration_s']:.3f}s, "
              f"{item['size_bytes']/1024**2:.2f} MiB, {item['cue_count']} cues, "
              f"max lag {item['max_abs_offset_samples']} samples, "
              f"min correlation {item['min_correlation']}")
    if not result['passed']:
        raise RuntimeError(f'Export audit failed. See {report.name}.')
    return result


if __name__ == '__main__':
    deliver(ROOT/'visual.mp4',ROOT/'mix.wav',ROOT/'SlimeDuel.mp4',
            ROOT/'LastCut.mp4',ROOT/'qa'/'sync.json')
