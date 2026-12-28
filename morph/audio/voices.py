import asyncio,edge_tts,os
L={'b1':('ja-JP-KeitaNeural','引き寄せる力と、弾く力。','+22%','-6Hz'),'b2':('ja-JP-KeitaNeural','きょしき、むらさき。','+4%','-10Hz'),'b3':('ja-JP-KeitaNeural','ちっちゃくなれ。','+6%','+2Hz'),
'p1':('ja-JP-NanamiNeural','ぷはっ。','+0%','+30Hz'),'p2':('ja-JP-NanamiNeural','今度は、こっちの番だ！','+12%','+35Hz'),'p3':('ja-JP-NanamiNeural','大きければ、いいんだろ？','+4%','+35Hz'),
'c1':('ja-JP-NanamiNeural','争いは、もう終わり。','+4%','-4Hz'),'n1':('en-US-AndrewNeural','While they were out partying, by the way.','-20%','-6Hz'),'n2':('en-US-BrianNeural','While they were out partying, by the way.','-2%','-4Hz'),
'h1':('en-US-AnaNeural','Huss!','+15%','+40Hz'),'h2':('en-US-AnaNeural','Huss! Huss! Huss!','+30%','+50Hz'),'h3':('ja-JP-NanamiNeural','ハス！ハス！ハス！','+40%','+90Hz')}
async def one(k,v): await edge_tts.Communicate(v[1],v[0],rate=v[2],pitch=v[3]).save(f'audio/raw/{k}.mp3')
async def main(): await asyncio.gather(*[one(k,v) for k,v in L.items()])
os.makedirs('audio/raw',exist_ok=True);asyncio.run(main())
