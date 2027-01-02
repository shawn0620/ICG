"""One linear image sequence. The renderer is the only picture source."""
import sys,subprocess,hashlib,json,wave
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.signal import correlate,correlation_lags
import imageio_ffmpeg as lib
root=Path(__file__).resolve().parent
ff=lib.get_ffmpeg_exe()
def run(*cmd):
    subprocess.run([ff,'-nostdin','-loglevel','error','-y',*map(str,cmd)],check=True)
def decode(path,size=None):
    k=lib.read_frames(str(path),pix_fmt='rgb24',output_params=(['-vf','scale='+size] if size else [])+['-fps_mode','passthrough'])
    m=next(k)
    assert m['source_size']==(1280,720) and m['fps']==30 and m['duration']==40,m
    return k,m
def mux(label='GoldenEgg_v11'):
    movie=root/(label+'.mp4')
    audio=root/'still.wav'
    frames=root/'still'
    keys={r[0]:r for r in map(json.loads,(frames/'camera.ndjson').read_text().splitlines())}
    assert sorted(keys)==list(range(1200))
    for i in range(1200):
        x=frames/f'{i:04d}.png'
        assert x.stat().st_size>1000,i
        assert np.isfinite(keys[i]).all()
        with Image.open(x) as p:assert p.size==(1280,720)
    run('-framerate','30','-start_number','0','-i',frames/'%04d.png','-i',audio,'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','5','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ar','48000','-t','40','-movflags','+faststart',movie)
    seq,m=decode(movie,'320:180');last=None;dup=[];flat=[];longest=0;runlen=0
    grid=Image.new('RGB',(1280,1800))
    for i,raw in enumerate(seq):
        a=np.frombuffer(raw,'u1')
        if a.std()<2:flat.append(i)
        if raw==last:
            dup.append(i);runlen+=1;longest=max(longest,runlen)
        else:runlen=0
        last=raw
        if i%30==15:
            grid.paste(Image.frombytes('RGB',(320,180),raw),((i//30%4)*320,(i//120)*180))
    grid.save(root/(label+'-shots.jpg'),quality=95)
    assert i==1199 and m['audio_codec']=='aac'
    mixed=np.frombuffer(subprocess.check_output([ff,'-v','error','-i',str(movie),'-vn','-ac','2','-ar','48000','-f','f32le','-']),'f4').reshape(-1,2)
    with wave.open(str(audio)) as src:ref=np.frombuffer(src.readframes(src.getnframes()),'<i2').reshape(-1,2)/32768.
    assert len(ref)==1920000 and abs(len(mixed)-len(ref))<1025
    offsets=[]
    for j in range(40):
        k=j*48000+24000
        x,y=(a[k-4050:k+4050].mean(axis=1) for a in (mixed,ref))
        if y.std()<.0002:continue
        offsets.append(int(correlation_lags(len(x),len(y))[correlate(x,y).argmax()]))
    out=dict(movie=movie.name,sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),bytes=movie.stat().st_size,source=json.loads((root/'origin.json').read_text(encoding='utf-8-sig'))['commit'],frames=i+1,metadata=m,
        blank_or_flash=flat,duplicate_low_res=dup,longest_repeat=longest,audio_lag_samples=offsets,peak=float(np.amax(abs(mixed))))
    (root/(label+'-verification.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(label,out['frames'],out['bytes'],flat,dup[:6],longest,max(map(abs,offsets)),out['peak'])
    assert len(offsets)>=39 and max(map(abs,offsets))<100 and longest<=2
    # Compare each decoded frame to its expected frame in this scene.
    gen,m=decode(movie,'160:90')
    err=[]
    for i,pix in enumerate(gen):
        with Image.open(frames/f'{i:04d}.png') as pic:
            pic.draft('RGB',(160,90))
            reduced=pic.resize((160,90),Image.Resampling.BILINEAR)
        err.append(float(np.abs(np.array(reduced,dtype='int16').ravel()-np.frombuffer(pix,'u1')).mean()))
    print('3D images vs final encode MAE',np.mean(err),max(err),np.argmax(err))
    assert len(err)==1200 and np.mean(err)<4 and max(err)<12
    out.update(scene_frames=len(keys),pixel_error_mean=float(np.mean(err)),pixel_error_max=max(err))
    (root/(label+'-verification.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':mux()
