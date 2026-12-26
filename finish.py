"""Combine the rendered shots with their 48 kHz stereo effects track."""
from pathlib import Path
import os,subprocess,wave
import imageio_ffmpeg as iof
os.chdir(Path(__file__).resolve().parent)
with wave.open('foley.wav','rb') as f:
    assert f.getnframes()==30*48000 and f.getnchannels()==2 and f.getframerate()==48000
subprocess.run([iof.get_ffmpeg_exe(),'-loglevel','error','-y','-i','visual.mp4','-i','foley.wav',
    '-map','0:v','-map','1:a','-c:v','copy','-af','afade=t=in:d=0.13,afade=t=out:st=29.46:d=0.54',
    '-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=Starfruit','Starfruit.mp4'],check=True)
print('Starfruit.mp4',Path('Starfruit.mp4').stat().st_size)
