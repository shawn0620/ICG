// Run with node qa/player_test.cjs --edge after generating the MP4 and stills.
const fs=require('node:fs');
const vm=require('node:vm');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');

(async()=>{
  const file=path.resolve(__dirname,'../storyboard.html');
  const html=fs.readFileSync(file,'utf8');
  const code=html.match(/<script>([\s\S]+?)<\/script>/)[1];
  new vm.Script(code,{filename:file});
  const table=JSON.parse(code.match(/const shots=(\[[\s\S]+?\]);/)[1]);
  assert.equal(table.length,50);
  assert.equal(table[0][0],0);
  assert.equal(table[0][2],'200%「茈」發射');
  assert.equal(table[1][0],51);
  assert.equal(3060-table[45][0],273);
  for(const [i,[first,poster,title,detail]] of table.entries()){
    assert(Number.isInteger(first)&&Number.isInteger(poster));
    assert(first<poster&&poster<(table[i+1]?.[0]??3060));
    assert(title&&detail);
  }
  const chapters=[...html.matchAll(/<option value="(\d+)">[壹貳參肆伍陸柒捌]/g)].map(match=>Number(match[1]));
  assert.deepEqual(chapters,[0,5,10,16,23,30,35,45]);
  assert.deepEqual(chapters.map(i=>table[i][0]),[0,238,550,981,1444,1894,2179,2787]);
  assert(html.includes('1.7 倍')&&html.includes('51 秒完整版'));
  const flashTimes=[0.00,0.85,1.25,4.35,4.96,5.60,6.32,6.94,7.42,10.12,16.08,17.29,20.49,21.55,22.41,23.22,30.61,32.49,34.17,35.01,39.13,42.92,44.85,48.47];
  assert.deepEqual(JSON.parse(code.match(/const flashes=(\[.*?\]);/)[1]),flashTimes);
  for(const name of ['SlimeDuel','Compact','LastCut'])assert(html.includes('href="'+name+'.mp4"'));
  if(process.argv.includes('--check')){
    console.log('PASS. V14 embedded JavaScript, 50 time ranges, three media links and 24 alert positions.');
    return;
  }
  const {chromium}=require('playwright');
  const opts={headless:true};
  if(process.argv.includes('--edge'))opts.channel='msedge';
  const browser=await chromium.launch(opts);
  try {
    const context=await browser.newContext({offline:true,viewport:{width:1440,height:910}});
    const page=await context.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',request=>{if(/^https?:/.test(request.url()))errors.push(request.url())});
    await page.goto(pathToFileURL(file).href);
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
    assert.match(await page.title(),/新宿斷層・引界 · 版本 14/);
    await page.waitForFunction(()=>video.readyState>=2&&Array.from(document.images).every(x=>x.naturalWidth===480));
    assert.equal(await page.locator('.cut').count(),50);
    assert.equal(await page.locator('#progress button').count(),50);
    assert.equal(await page.locator('#progress .flash').count(),flashTimes.length);
    const warning=await page.locator('#notice').textContent();
    assert(warning.includes('快速明暗切換')&&flashTimes.every(t=>warning.includes(t.toFixed(2))));
    assert.equal(await page.locator('video').getAttribute('src'),'SlimeDuel.mp4');
    for(const name of ['SlimeDuel','Compact','LastCut']){
      assert.equal(await page.locator('a[href="'+name+'.mp4"]').count(),1);
      assert(fs.statSync(path.resolve(__dirname,'../'+name+'.mp4')).size>0);
    }
    assert(await page.evaluate(()=>Math.abs(video.duration-51)<.05&&video.videoWidth===1920&&
        video.videoHeight===1080&&shots.every(([a,b],i)=>a<b&&b<end(i))&&
        document.documentElement.scrollWidth<=innerWidth+1));
    assert.equal(await page.locator('#chapter option').count(),8);
    await page.locator('#notice summary').click();
    assert(await page.locator('#notice p').isVisible());
    await page.locator('#notice summary').click();
    await page.screenshot({path:path.join(__dirname,'player.png')});
    await page.getByLabel('播放速度').selectOption('.25');
    for(const i of [0,1,2,4,5,9,10,11,12,13,15,16,17,19,21,22,23,25,27,29,30,31,32,33,35,37,39,40,41,42,44,45,46,47,48])await shot(i);
    assert(await page.evaluate(()=>video.playbackRate===.25&&index===48));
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
    await page.waitForFunction(()=>!video.seeking&&video.currentTime>49.61);
    await page.waitForFunction(()=>!video.seeking&&video.currentTime<49.27&&index===48,null,{timeout:5000});
    await button('從頭播放').click();
    await page.waitForFunction(()=>!video.paused&&!video.seeking&&video.currentTime<1);
    assert.equal(await button('循環本段').getAttribute('aria-pressed'),'false');
    await page.getByLabel('播放速度').selectOption('.25');
    await button('第 11 段').click();
    await page.waitForFunction(()=>!video.seeking&&index===10);
    await page.getByLabel('跳至章節').selectOption('35');
    await page.waitForFunction(()=>!video.seeking&&index===35);
    assert.equal(await page.locator('#chapter').inputValue(),'35');
    await page.setViewportSize({width:390,height:844});
    await shot(49);
    assert.equal(await page.locator('#rowid').textContent(),'50 / 50');
    assert.equal(await page.locator('#name').textContent(),'兩半落地');
    await page.keyboard.press('Space');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&
        document.querySelector('#error').hidden));
    await page.evaluate(()=>seek(3059));
    await expected(3059);
    await button('下一格').click();
    await expected(3059);
    assert.equal(await page.locator('#time').textContent(),'00:50:59');
    assert.deepEqual(errors,[]);
    console.log('PASS. V14, three local movies, 50 shots, eight chapters, flash indicators, playback speed, stepping, loop, restart and mobile layout.');
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
