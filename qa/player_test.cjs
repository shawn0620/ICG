const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const opts={headless:true};
 if(process.argv.includes('--edge'))opts.channel='msedge';
 const browser=await chromium.launch(opts);
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:910},offline:true});
  try{
   const page=await ctx.newPage();
   const errors=[];
   page.on('pageerror',e=>errors.push(String(e)));
   const btn=name=>page.getByRole('button',{name,exact:true});
   await page.goto(pathToFileURL(path.resolve('storyboard.html')).href);
   console.log(await page.evaluate(()=>[document.querySelector('video').canPlayType('video/mp4; codecs="avc1.64002a"'),document.querySelector('video').error?.message,document.querySelectorAll('img').length]));
   await page.waitForFunction(()=>document.querySelector('video').readyState>=2,null,{timeout:9000});
   assert.match(await page.title(),/餘暉 11/);
   assert.equal(await page.locator('.cut').count(),27);
   await page.waitForFunction(()=>Array.from(document.images).every(x=>x.naturalWidth>0));
   assert(await page.evaluate(()=>shots.length===27 && shots.every(([a,b],i)=>a<b && b<end(i))));
   assert.match(await page.locator('.versions code').textContent(),/--two-beat/);
   await page.screenshot({path:'qa/player.png'});
   await page.getByLabel('播放速度').selectOption('.25');
   await page.getByRole('button',{name:/穿過水環/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=3.66&&video.currentTime<4.18);
   await page.getByRole('button',{name:/山峰炸裂/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=4.88&&video.currentTime<5.60);
   await page.getByRole('button',{name:/法陣鎖定/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=5.6&&video.currentTime<6.25);
   await page.getByRole('button',{name:/水柱衝天/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=6.25&&video.currentTime<7.25);
   await page.getByRole('button',{name:/水刃碎星/}).click();
   await page.waitForFunction(()=>!video.paused&&!video.seeking&&video.currentTime>=18.50&&video.currentTime<19.2);
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=19.22&&video.currentTime<19.53);
   assert(await page.evaluate(()=>document.querySelector('#detail').textContent.includes('26 格內連切八個角度')));
   for(const [label,start,end] of [['眼中的水刃',1213,1260],['一刃分雲',1260,1316],['再來一招',1316,1349],
                                   ['雙龍捲',1349,1399],['紅方施壓',1399,1410],['藍方扳回',1419,1429],
                                   ['融合與爆裂',1439,1531]]){
     await page.getByRole('button',{name:new RegExp(label)}).click();
     await page.waitForFunction(([a,b,name])=>!video.seeking&&video.currentTime*60>=a-.01&&video.currentTime*60<b&&
       document.querySelector('#name').textContent===name,[start,end,label]);
   }
   await page.getByRole('button',{name:/吐出水刃/}).click();
   await page.waitForFunction(()=>!video.paused&&!video.seeking&&video.currentTime>17.25&&video.currentTime<18.50&&video.playbackRate===.25);
   await page.keyboard.press('Space');
   assert(await page.evaluate(()=>video.paused));
   const f=await page.evaluate(()=>frame);
   await page.keyboard.press('ArrowRight');
   await page.waitForFunction(n=>!video.seeking&&frame===n&&Math.floor(video.currentTime*60)===n,f+1,{timeout:4000});
   await btn('上一格').click();
   await page.waitForFunction(n=>!video.seeking&&frame===n&&Math.floor(video.currentTime*60)===n,f,{timeout:4000});
   await page.getByLabel('播放速度').selectOption('1');
   await btn('循環本段').click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>18.12);
   await page.waitForFunction(()=>!video.seeking&&video.currentTime<17.61&&video.currentTime>=17.16,null,{timeout:5000});
   await btn('從頭播放').click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime<1);
   assert.equal(await btn('循環本段').getAttribute('aria-pressed'),'false');
   await page.setViewportSize({width:390,height:844});
   await page.getByRole('button',{name:/小史萊姆誕生/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime>=26.78&&video.currentTime<28.23);
   await page.getByRole('button',{name:/歪掉的皇冠/}).click();
   await page.waitForFunction(()=>!video.seeking&&video.currentTime*60>=1694&&index===26);
   assert.equal(await page.locator('#rowid').textContent(),'27 / 27');
   assert.match(await page.locator('#detail').textContent(),/夕陽/);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await page.keyboard.press('Space');
   assert.deepEqual(errors,[]);
   console.log('PASS. Local MP4, 27 cards, both spell close-ups, crown, 0.25x playback, step +1 and -1, loop, restart and 390px layout.');
  } finally { await ctx.close() }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
