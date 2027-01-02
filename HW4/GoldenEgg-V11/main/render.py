"""One command to render the whole film on this machine's GPU (Windows, Linux).

    python render.py --check      compile every shader and draw one test frame
    python render.py              full film -> SlimeDuel-Fight.mp4

The film is drawn in short segments. Finished segments are kept in render/, so a run that
was interrupted continues where it stopped. Changing any source file starts over.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'render'
LENGTH, STEP = 40, 4
ENV = dict(os.environ, PYTHONUTF8='1', PYTHONUNBUFFERED='1')


def gpu_name():
    import moderngl
    extra = {'backend': 'egl'} if sys.platform.startswith('linux') else {}
    ctx = moderngl.create_standalone_context(require=330, **extra)
    name = '%s | OpenGL %s' % (ctx.info['GL_RENDERER'], ctx.info['GL_VERSION'])
    ctx.release()
    return name


def ffmpeg():
    found = shutil.which('ffmpeg')
    if found: return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def fingerprint(ss, height, fps):
    h = hashlib.sha1(('ss=%d h=%d fps=%d' % (ss, height, fps)).encode())
    for f in sorted(ROOT.glob('*.py')) + sorted(ROOT.glob('*.wav')) + sorted((ROOT / 'assets').iterdir()):
        if f.name not in ('render.py', 'mix.wav'): h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def run(args, log, tag):
    """Run a child Python, echoing its output and keeping a copy of it."""
    with open(log, 'w', encoding='utf-8') as out:
        p = subprocess.Popen([sys.executable] + args, cwd=ROOT, env=ENV, text=True, encoding='utf-8', errors='replace',
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in p.stdout:
            out.write(line); out.flush()
            if tag: print('  [%s] %s' % (tag, line.rstrip()), flush=True)
        return p.wait()


def fail(log, what):
    print('\n%s失敗。完整訊息在 %s，最後幾行：\n' % (what, log))
    print(''.join(Path(log).read_text(encoding='utf-8', errors='replace').splitlines(True)[-25:]))
    sys.exit(1)


def join(o, starts):
    """Concatenate the segments, add the sound, and only then replace the film."""
    (WORK / 'segs.txt').write_text(''.join("file 'seg%02d.mp4'\n" % a for a in starts))
    final, new = ROOT / 'SlimeDuel-Fight.mp4', ROOT / 'SlimeDuel-Fight.new.mp4'
    mbit = (20 if o.height == 1080 else 12) * (1.25 if o.fps == 60 else 1)
    rate, peak = '%dM' % mbit, '%dM' % (mbit * 1.5)
    code = subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(WORK / 'segs.txt'),
                           '-i', str(ROOT / 'mix.wav'), '-c:v', 'libx264', '-preset', 'slow', '-b:v', rate, '-maxrate', peak,
                           '-bufsize', peak, '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', str(new)]).returncode
    if code: print('合併失敗（ffmpeg 代碼 %d）' % code); sys.exit(1)
    try:
        new.replace(final)
    except PermissionError:
        print('舊影片正在被播放器開著，新影片先放在 %s' % new); sys.exit(1)
    print('\n完成：%s' % final)


def frames_in(path):
    out = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(path), '-map', '0:v:0', '-f', 'framemd5', '-'],
                         capture_output=True, text=True, check=True).stdout
    return sum(1 for line in out.splitlines() if line and not line.startswith('#'))


def patch(o, spec):
    """Redraw only the frames listed in render/patch.json and splice them into the finished film.

    {"ranges": [[first, end], ...]} counts film frames, end not included; a range stays inside one segment.
    """
    ranges = [tuple(r) for r in json.loads(spec.read_text(encoding='utf-8'))['ranges']]
    size = STEP * o.fps
    starts = list(range(0, LENGTH, STEP))
    assert all(0 <= a < b <= LENGTH * o.fps and a // size == (b - 1) // size for a, b in ranges), ranges
    assert all((WORK / ('seg%02d.mp4' % a)).exists() for a in starts), '缺少之前算好的片段'
    assert (ROOT / 'mix.wav').exists(), '缺少 mix.wav'
    keep = WORK / 'before_patch'
    keep.mkdir(exist_ok=True)
    film, old_film = ROOT / 'SlimeDuel-Fight.mp4', ROOT / 'SlimeDuel-Fight.before-patch.mp4'
    if film.exists() and not old_film.exists(): shutil.copy2(film, old_film)
    tag = fingerprint(o.ss, o.height, o.fps)[:8]
    began = time.time()

    def part(r):
        a, b = r
        out = WORK / ('patch%04d_%04d_%s.mp4' % (a, b, tag))
        if not out.exists():
            tmp = out.with_suffix('.part.mp4')
            log = WORK / ('patch%04d.log' % a)
            if run(['fight.py', '--range', repr(a / o.fps), repr(b / o.fps), '--ss', str(o.ss), '--out', str(tmp)],
                   log, '%d-%d' % (a, b - 1)): fail(log, '第 %d 張起的重算' % a)
            tmp.replace(out)
        assert frames_in(out) == b - a, (out, frames_in(out), b - a)
        print('  第 %d-%d 張算好了（開始後 %.1f 分鐘）' % (a, b - 1, (time.time() - began) / 60), flush=True)
        return out

    print('只重算 %d 張，其他畫面沿用' % sum(b - a for a, b in ranges), flush=True)
    with ThreadPoolExecutor(max(1, o.jobs)) as pool:
        parts = list(pool.map(part, ranges))

    for s in sorted({a // size for a, b in ranges}):
        name = 'seg%02d.mp4' % (s * STEP)
        src = keep / name
        if not src.exists(): shutil.copy2(WORK / name, src)          # always splice from the untouched copy
        inputs, chains, at = [], [], 0
        def piece(path, trim):
            chains.append('[%d:v]%ssetpts=PTS-STARTPTS[p%d]' % (len(chains), trim, len(chains)))
            inputs.extend(['-i', str(path)])
        for (a, b), out in sorted(zip(ranges, parts)):
            if a // size != s: continue
            lo, hi = a - s * size, b - s * size
            if lo > at: piece(src, 'trim=start_frame=%d:end_frame=%d,' % (at, lo))
            piece(out, '')
            at = hi
        if at < size: piece(src, 'trim=start_frame=%d:end_frame=%d,' % (at, size))
        graph = ';'.join(chains) + ';' + ''.join('[p%d]' % i for i in range(len(chains))) + 'concat=n=%d:v=1[v]' % len(chains)
        tmp = WORK / (name + '.spliced.mp4')
        code = subprocess.run([ffmpeg(), '-v', 'error', '-y'] + inputs + ['-filter_complex', graph, '-map', '[v]',
                               '-r', str(o.fps), '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p',
                               str(tmp)]).returncode
        if code: print('接合 %s 失敗（ffmpeg 代碼 %d）' % (name, code)); sys.exit(1)
        assert frames_in(tmp) == size, (name, frames_in(tmp))
        tmp.replace(WORK / name)
        print('  %s 接好了' % name, flush=True)

    join(o, starts)
    assert frames_in(film) == LENGTH * o.fps, frames_in(film)
    (WORK / 'stamp.txt').write_text(fingerprint(o.ss, o.height, o.fps))     # the segments now match this code
    spec.replace(WORK / 'patch.done.json')
    print('補算完成，共花了 %.1f 分鐘。原本的影片留在 %s' % ((time.time() - began) / 60, old_film.name), flush=True)


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='draw one test frame, then stop')
    ap.add_argument('--jobs', type=int, default=2, help='segments rendered at the same time (default 2)')
    ap.add_argument('--fps', type=int, choices=(30, 60), default=60, help='frames per second (default 60)')
    ap.add_argument('--ss', type=int, help='sub-frames per frame for motion blur, 1 = off (default 16 at 60 fps, 4 at 30)')
    ap.add_argument('--height', type=int, choices=(720, 1080), default=1080, help='picture height (default 1080)')
    ap.add_argument('--any-gpu', action='store_true', help='render even if the GPU in use is not NVIDIA')
    o = ap.parse_args()
    ENV['DUEL_WIDTH'], ENV['DUEL_FPS'] = str(o.height * 16 // 9), str(o.fps)
    if o.ss is None: o.ss = 16 if o.fps == 60 else 4        # with only two, anything fast came out as two ghosts

    name = gpu_name()
    print('使用的顯示晶片：' + name)
    if 'nvidia' not in name.lower() and not o.any_gpu:
        print('\n目前用的不是 NVIDIA 顯卡。到 Windows「設定 > 系統 > 顯示器 > 圖形」加入下面的 python.exe，'
              '選「高效能」，再重跑一次：\n  %s\n  %s' % (sys.executable, getattr(sys, '_base_executable', sys.executable)))
        print('要照現在的晶片硬算的話，加上 --any-gpu')
        sys.exit(1)

    WORK.mkdir(exist_ok=True)
    if o.check:
        log = WORK / 'check.log'
        if run(['fight.py', '--still', '4.45'], log, 'check'): fail(log, '測試')
        print('\n測試通過，畫面在 %s' % (ROOT / 'qa' / 't00445.png'))
        return

    spec = WORK / 'patch.json'
    if spec.exists() and (o.fps, o.height, o.ss) == (60, 1080, 16):
        return patch(o, spec)

    stamp, now = WORK / 'stamp.txt', fingerprint(o.ss, o.height, o.fps)
    if not stamp.exists() or stamp.read_text() != now:
        for f in WORK.glob('seg*'): f.unlink()
        stamp.write_text(now)

    log = WORK / 'audio.log'
    print('產生音軌 mix.wav')
    if run(['fight.py', '--audio'], log, None): fail(log, '音軌')

    starts = list(range(0, LENGTH, STEP))
    stop = threading.Event()

    def segment(a):
        out = WORK / ('seg%02d.mp4' % a)
        if out.exists():
            print('  [%02d 秒] 之前算好了，跳過' % a); return True
        if stop.is_set(): return False
        part = WORK / ('seg%02d.part.mp4' % a)
        code = run(['fight.py', '--range', str(a), str(a + STEP), '--ss', str(o.ss), '--out', str(part)],
                   WORK / ('seg%02d.log' % a), '%02d 秒' % a)
        if code: stop.set(); return False
        part.replace(out); return True

    began, done_before = time.time(), sum((WORK / ('seg%02d.mp4' % a)).exists() for a in starts)
    print('開始算圖：%d 段，每段 %d 張，同時 %d 段' % (len(starts), STEP * o.fps, o.jobs))
    with ThreadPoolExecutor(max(1, o.jobs)) as pool:
        ok = list(pool.map(segment, starts))
    if not all(ok):
        bad = next(a for a, good in zip(starts, ok) if not good and (WORK / ('seg%02d.log' % a)).exists())
        fail(WORK / ('seg%02d.log' % bad), '第 %d 秒那一段' % bad)
    print('算圖完成（本次 %d 段，花了 %.1f 分鐘）' % (len(starts) - done_before, (time.time() - began) / 60))

    join(o, starts)
    for a in starts:
        log = WORK / ('seg%02d.log' % a)
        for line in (log.read_text(encoding='utf-8', errors='replace').splitlines() if log.exists() else []):
            if line.startswith('warning:'):
                print('\n注意：第 %02d 段有畫面超過半秒沒有變化，請看一下那裡。如果是定格錯誤，刪掉 %s 再跑一次就只會重算這一段。\n  %s'
                      % (a, WORK / ('seg%02d.mp4' % a), line))


if __name__ == '__main__':
    main()
