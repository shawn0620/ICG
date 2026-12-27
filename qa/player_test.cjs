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
  assert.deepEqual(table[0].slice(0,2),[0,5]);
  assert(table[0][3].includes('紅的雙眼'));
  assert(table[48][3].includes('2249')&&table[48][0]===2248);
  assert.deepEqual(table[49].slice(0,3),[2322,2382,'瓦礫中的微笑']);
  assert(table[48][3].includes('落地')&&table[49][3].includes('彩色'));
  assert(html.includes('版本 17')&&html.includes('V.17')&&html.includes('舊結尾'));
  assert.equal(table[0][2],'200%「茈」發射');
  assert.equal(table[1][0],51);
  for(const [i,word] of [[0,'正臉'],[5,'格擋'],[10,'法陣'],[14,'裂紋'],[23,'法輪'],[36,'樓面'],[42,'眼神'],[49,'俯視']]){
    assert(table[i][3].includes(word),'Missing V17 cue at shot '+(i+1));
  }
  const compareFile=path.resolve(__dirname,'../selection.html');
  const compare=fs.readFileSync(compareFile,'utf8');
  new vm.Script(compare.match(/<script>([\s\S]+?)<\/script>/)[1],{filename:compareFile});
  assert(compare.includes('V.17')&&compare.includes('https://www.youtube.com/watch?v=dTOT3K7aqD0&t='));
  const pairs=JSON.parse(compare.match(/<script type="application\/json" id="shots">([\s\S]+?)<\/script>/)[1]);
  assert.equal(pairs.length,15);
  assert.deepEqual(pairs.map(row=>row[0]),[33,37,40,46,50,57,63,69,75,80,84,87,91,97,102]);
  assert.equal(pairs[14][1],109.981);
  assert.deepEqual(pairs[14].slice(3,6),[38.7,40,50]);
  assert.doesNotMatch(JSON.stringify(table.concat(pairs.map(p=>p[8]))),/拳頭|手臂|雙手|斷臂|連拳|手掌|指尖/);
  assert.equal(2400-table[45][0],273);
  for(const [i,[first,poster,title,detail]] of table.entries()){
    assert(Number.isInteger(first)&&Number.isInteger(poster));
    assert(first<poster&&poster<(table[i+1]?.[0]??2400));
    assert(title&&detail);
  }
  const chapters=[...html.matchAll(/<option value="(\d+)">[壹貳參肆伍陸柒捌]/g)].map(match=>Number(match[1]));
  assert.deepEqual(chapters,[0,5,10,16,23,30,35,45]);
  assert.deepEqual(chapters.map(i=>table[i][0]),[0,195,402,729,1088,1431,1610,2127]);
  assert(html.includes('4/3 倍')&&html.includes('40 秒主版')&&html.includes('51 秒延長版'));
  const flashTimes=[0.00,0.85,1.25,3.50,3.91,4.33,4.81,5.22,5.54,7.59,11.91,13.01,15.73,16.49,17.05,17.58,23.08,24.60,25.58,26.07,29.28,32.35,34.00,37.47];
  assert.deepEqual(JSON.parse(code.match(/const flashes=(\[.*?\]);/)[1]),flashTimes);
  for(const name of ['SlimeDuel','Compact','LastCut','Extended'])assert(html.includes('href="'+name+'.mp4"'));
  if(process.argv.includes('--check')){
    console.log('PASS. V17 embedded JavaScript, 50 time ranges, 15 comparisons, four media links and 24 alert positions.');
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
    assert.match(await page.title(),/新宿斷層・引界 · 版本 17/);
    await page.waitForFunction(()=>video.readyState>=2&&Array.from(document.images).every(x=>x.naturalWidth===480));
    assert.equal(await page.locator('.cut').count(),50);
    assert.equal(await page.locator('#progress button').count(),50);
    assert.equal(await page.locator('#progress .flash').count(),flashTimes.length);
    const warning=await page.locator('#notice').textContent();
    assert(warning.includes('快速明暗切換')&&flashTimes.every(t=>warning.includes(t.toFixed(2))));
    assert.equal(await page.locator('video').getAttribute('src'),'SlimeDuel.mp4');
    for(const name of ['SlimeDuel','Compact','LastCut','Extended']){
      assert.equal(await page.locator('a[href="'+name+'.mp4"]').count(),1);
      assert(fs.statSync(path.resolve(__dirname,'../'+name+'.mp4')).size>0);
    }
    assert(await page.evaluate(()=>Math.abs(video.duration-40)<.05&&video.videoWidth===1920&&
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
    await page.evaluate(()=>seek(2248));
    await expected(2248);
    await button('下一格').click();
    await expected(2249);
    assert.equal(await page.locator('#time').textContent(),'00:37:29');
    await page.getByLabel('播放速度').selectOption('1');
    await button('循環本段').click();
    await page.waitForFunction(()=>!video.seeking&&video.currentTime*60>2290);
    await page.waitForFunction(()=>!video.seeking&&video.currentTime*60<2268&&index===48,null,{timeout:5000});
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
    assert.equal(await page.locator('#name').textContent(),'瓦礫中的微笑');
    await page.keyboard.press('Space');
    await page.evaluate(()=>seek(2321));
    await expected(2321);
    await button('下一格').click();
    await expected(2322);
    assert.equal(await page.locator('#time').textContent(),'00:38:42');
    assert.equal(await page.locator('#name').textContent(),'瓦礫中的微笑');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&
        document.querySelector('#error').hidden));
    await page.evaluate(()=>seek(2399));
    await expected(2399);
    await button('下一格').click();
    await expected(2399);
    assert.equal(await page.locator('#time').textContent(),'00:39:59');
    assert.deepEqual(errors,[]);
    console.log('PASS. V17, four local movies, 50 shots, eight chapters, flash indicators, playback speed, stepping, loop, restart and mobile layout.');
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
