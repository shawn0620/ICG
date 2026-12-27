// Run with node qa/player_test.cjs --edge after generating the MP4 and stills.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');

(async()=>{
  const opts={headless:true};
  if(process.argv.includes('--edge'))opts.channel='msedge';
  const browser=await chromium.launch(opts);
  try {
    const context=await browser.newContext({offline:true,viewport:{width:1440,height:910}});
    const page=await context.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',request=>{if(/^https?:/.test(request.url()))errors.push(request.url())});
    await page.goto(pathToFileURL(path.resolve(__dirname,'../storyboard.html')).href);
    const button=name=>page.getByRole('button',{name,exact:true});
    const shot=async i=>{
      await page.locator('.cut').nth(i).click();
      await page.waitForFunction(i=>!video.paused&&!video.seeking&&index===i&&
          video.currentTime*60>=shots[i][0]-.01&&video.currentTime*60<end(i)&&
          document.querySelector('#name').textContent===shots[i][2],i);
    };
    const expected=async n=>{
      await page.waitForFunction(n=>video.paused&&!video.seeking&&frame===n&&
          Math.floor(video.currentTime*60)===n,n,{timeout:5000});
    };
    assert.match(await page.title(),/史萊姆魔法大戰｜新宿斷層 · 版本 12/);
    await page.waitForFunction(()=>video.readyState>=2&&Array.from(document.images).every(x=>x.naturalWidth===480));
    assert.equal(await page.locator('.cut').count(),26);
    assert.equal(await page.locator('#progress button').count(),26);
    assert.equal(await page.locator('#progress .flash').count(),2);
    assert.match(await page.locator('#notice').textContent(),/15\.72.*23\.85.*快速明暗切換/);
    assert(await page.evaluate(()=>Math.abs(video.duration-30)<.05&&video.videoWidth===1920&&
        video.videoHeight===1080&&shots.every(([a,b],i)=>a<b&&b<end(i))&&
        document.documentElement.scrollWidth<=innerWidth+1));
    await page.screenshot({path:path.join(__dirname,'player.png')});
    await page.getByLabel('播放速度').selectOption('.25');
    for(const i of [1,2,3,5,7,9,10,12,13,14,15,16,17,18,19,20,21,22,23,24])await shot(i);
    assert(await page.evaluate(()=>video.playbackRate===.25&&index===24));
    await page.keyboard.press('Space');
    await page.waitForFunction(()=>video.paused);
    const f=await page.evaluate(()=>frame);
    await page.keyboard.press('ArrowRight');
    await expected(f+1);
    await button('上一格').click();
    await expected(f);
    await button('下一格').click();
    await expected(f+1);
    await page.keyboard.press('ArrowLeft');
    await expected(f);
    await page.getByLabel('播放速度').selectOption('1');
    await button('循環本段').click();
    await page.waitForFunction(()=>!video.seeking&&video.currentTime>28.61);
    await page.waitForFunction(()=>!video.seeking&&video.currentTime<28.27&&index===24,null,{timeout:5000});
    await button('從頭播放').click();
    await page.waitForFunction(()=>!video.paused&&!video.seeking&&video.currentTime<1);
    assert.equal(await button('循環本段').getAttribute('aria-pressed'),'false');
    await page.getByLabel('播放速度').selectOption('.25');
    await button('第 11 段').click();
    await page.waitForFunction(()=>!video.seeking&&index===10);
    await page.setViewportSize({width:390,height:844});
    await shot(25);
    assert.equal(await page.locator('#rowid').textContent(),'26 / 26');
    assert.equal(await page.locator('#name').textContent(),'兩半落地');
    await page.keyboard.press('Space');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&
        document.querySelector('#error').hidden));
    assert.deepEqual(errors,[]);
    console.log('PASS. V12 local movie, 26 shots, flash indicators, playback speed, stepping, loop, restart and mobile layout.');
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
