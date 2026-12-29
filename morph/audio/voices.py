"""Records the spoken lines with Microsoft's online voices (edge-tts) -> audio/raw.   python audio/voices.py [line ...]
The creatures only say "meta" and "metamon". CREATURE: voice, text, semitones (played faster, like tape, so no phase artefacts), seconds the line may take;
the speaking rate is searched so that the voice itself fits, nothing is stretched afterwards."""
import asyncio, os, subprocess, sys
import numpy as np
BLUE, PINK = 'ja-JP-NanamiNeural', 'en-US-AnaNeural'
CREATURE = dict(b1=(BLUE, 'メタモン、メタメタ！', 4., 1.10), b2=(BLUE, 'メ〜タ、メタモーン！', 4., 1.04), b3=(BLUE, 'メタモーン。', 4., .72),
                p1=(PINK, 'Metta!', 2.5, .40), p2=(PINK, 'Metta metta, metta-mohn!', 2.5, 1.32), p3=(PINK, 'Metta-mon, metta metta?', 2.5, 1.50), c1=(BLUE, 'メ〜タ、メタモーン。', 1.5, 1.32))
OTHER = dict(n1=('en-US-AndrewNeural', 'While they were out partying, by the way.', '-20%', '-6Hz'), h1=('en-US-AnaNeural', 'Huss!', '+15%', '+40Hz'))


def take(k, f=1.):
    """one recording as samples at 48 kHz, played f times faster, silence trimmed"""
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'audio/raw/{k}.mp3', '-af', f'aresample=48000,asetrate={round(48000 * f)},aresample=48000', '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.
    e = np.convolve(np.abs(y), np.ones(480) / 480, 'same'); i = np.flatnonzero(e > .02 * e.max()); return y[max(i[0] - 480, 0):i[-1] + 1200]


async def creature(k):
    import edge_tts
    v, text, semis, want = CREATURE[k]; rate = 0
    for _ in range(5):
        await edge_tts.Communicate(text, v, rate=f'{rate:+d}%').save(f'audio/raw/{k}.mp3'); d = len(take(k, 2 ** (semis / 12))) / 48000
        if want * .93 <= d <= want: break
        rate = int(np.clip((1 + rate / 100) * d / (want * .965) * 100 - 100, -35, 60))
    print(k, f'{rate:+d}%', round(d, 2), 'of', want, flush=True)


async def main(names):
    import edge_tts
    async def other(k): v = OTHER[k]; await edge_tts.Communicate(v[1], v[0], rate=v[2], pitch=v[3]).save(f'audio/raw/{k}.mp3'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'audio/raw/{k}.mp3', '-ar', '48000', '-ac', '1', f'audio/raw/{k}.wav'], check=True)
    await asyncio.gather(*[creature(k) if k in CREATURE else other(k) for k in names])


if __name__ == '__main__': os.makedirs('audio/raw', exist_ok=True); asyncio.run(main(sys.argv[1:] or [*CREATURE, *OTHER]))
