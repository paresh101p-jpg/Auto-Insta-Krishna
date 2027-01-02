const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.join(__dirname,'website','public'),out=process.env.KV_PREVIEW_DIR||'';
const origin='https://krishnavibez.in';
const canonical='/articles/man-bar-bar-bhatke-to-gita-ka-ek-shlok';
const legacy='/articles/nakaratmak-vichar-aur-fear-of-unknown-bhagavad-gita-solution';
const fallback='/articles/'+fs.readdirSync(path.join(root,'articles')).find(p=>{const s=fs.readFileSync(path.join(root,'articles',p),'utf8');return !s.includes('mobile-nav.js')&&s.includes('adblock-notice.js')}).replace(/\.html$/,'');
const sharedPages=['/','/articles','/feed','/about','/contact','/privacy-policy','/terms','/disclaimer'];
const types={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.svg':'image/svg+xml','.gif':'image/gif'};
const placeholder='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675"><rect width="1200" height="675" fill="#6c5439"/><text x="600" y="345" fill="#fff1d2" font-size="35" text-anchor="middle">OFFLINE IMAGE PREVIEW</text></svg>';
const key='kv-theme-v1';
for(const file of fs.readdirSync(path.join(root,'articles')).filter(n=>n.endsWith('.html'))){const s=fs.readFileSync(path.join(root,'articles',file),'utf8');assert.ok(s.includes('mobile-nav.js')||s.includes('adblock-notice.js'),file+' cannot receive shared theme');}
async function main(){
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 if(out)fs.mkdirSync(out,{recursive:true});
 async function context(width,height,{mobile=true,motion='reduce',blockedStorage=false,realImages=false}={}){
  const ctx=await browser.newContext({viewport:{width,height},isMobile:mobile,hasTouch:mobile,reducedMotion:motion,serviceWorkers:'block'});
  const requests=[],external=[],themeRequests=[];
  if(blockedStorage)await ctx.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get(){throw new Error('disabled')}});});
  await ctx.route('**/*',async route=>{
   const u=new URL(route.request().url());if(u.origin!==origin){external.push(u.hostname);return route.abort();}
   let p=u.pathname;
   if(p==='/css/theme.css'){
    const before=await route.request().frame().page().evaluate(()=>({mode:document.documentElement.dataset.kvTheme,blocking:document.getElementById('kv-theme-css')?.getAttribute('blocking')}));
    themeRequests.push(before);
   }
   if(/^\/ads\//.test(p)){requests.push(p);return route.fulfill({status:200,contentType:'text/html',body:'<!doctype html><body style="margin:0;color:#fff;background:#344056;font:12px system-ui;display:grid;place-items:center;height:100%">SYNTHETIC AD SLOT — NO NETWORK</body>'});}
   if(p==='/')p='/index.html';
   if(!path.extname(p)&&!p.endsWith('/'))p+='.html';
   const f=path.resolve(root,'.'+p);
   if(!f.startsWith(root+path.sep))return route.abort();
   if(types[path.extname(f)]){
    if(realImages&&fs.existsSync(f))return route.fulfill({status:200,contentType:types[path.extname(f)],body:fs.readFileSync(f)});
    return route.fulfill({status:200,contentType:'image/svg+xml',body:placeholder});
   }
   if((p.endsWith('.html')||['/js/mobile-nav.js','/js/adblock-notice.js','/js/listing-ui.js','/css/style.css','/css/listing-ui.css','/css/theme.css'].includes(p))&&fs.existsSync(f))
    return route.fulfill({status:200,contentType:p.endsWith('.css')?'text/css':p.endsWith('.js')?'application/javascript':'text/html',body:fs.readFileSync(f)});
   return route.fulfill({status:404,body:'offline'});
  });
  return {ctx,requests,external,themeRequests};
 }
 async function goto(page,p){
  const r=await page.goto(origin+p,{waitUntil:'domcontentloaded'});
  assert.equal(r.status(),200);
  await page.locator('#kv-theme-toggle').waitFor({state:'visible',timeout:20000});
 }
 async function state(page,theme){
  assert.equal(await page.locator('html').getAttribute('data-kv-theme'),theme);
  const t=page.locator('#kv-theme-toggle');
  // CSS custom properties settle on the next rendering frame; require the exact
  // final palette promptly, not the transient old computed style after a click.
  await page.waitForFunction(mode=>{const actual=getComputedStyle(document.body).backgroundColor;return mode==='light'?actual==='rgb(255, 248, 236)':actual!=='rgb(255, 248, 236)';},theme,{timeout:1500});
  assert.equal(await t.getAttribute('aria-pressed'),String(theme==='light'));
  assert.ok((await t.getAttribute('aria-label')).includes(theme==='light'?'Dark mode':'Light mode'));
  const g=await page.evaluate(()=>{
   const btn=document.querySelector('#kv-theme-toggle'),b=btn.getBoundingClientRect(),body=getComputedStyle(document.body);
   const nav=document.querySelector('.navbar'),menu=document.getElementById('mobileMenuBtn'),m=menu?.getBoundingClientRect();
   return {width:innerWidth,scrollWidth:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,buttonW:b.width,buttonH:b.height,buttonLeft:b.left,buttonRight:b.right,menu:m?.width?{left:m.left,right:m.right,top:m.top,bottom:m.bottom}:null,btnTop:b.top,btnBottom:b.bottom,navH:nav?.getBoundingClientRect().height,bg:body.backgroundColor,fg:body.color,theme:getComputedStyle(document.documentElement).colorScheme};
  });
  console.log(theme,g);
  assert.ok(g.buttonW>=44&&g.buttonH>=44,'touch target');
  assert.ok(g.buttonLeft>=-1&&g.buttonRight<=g.viewport+1,'theme control outside viewport');
  assert.ok(g.scrollWidth<=g.viewport+1,'horizontal overflow');
  if(g.menu&&g.menu.top<g.btnBottom&&g.menu.bottom>g.btnTop)assert.ok(g.buttonRight<=g.menu.left+1||g.buttonLeft>=g.menu.right-1,'overlap with hamburger');
  assert.equal(g.theme,theme);
  if(theme==='light')assert.equal(g.bg,'rgb(255, 248, 236)');
  if(theme==='dark')assert.notEqual(g.bg,'rgb(255, 248, 236)');
  return g;
 }
 async function contrast(page,selectors){
  const values=await page.evaluate(sels=>{
   function rgb(s){const a=s.match(/[\d.]+/g)?.map(Number)||[];return a.length>=3?a.slice(0,3):null;}
   function l(a){return a.map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4}).reduce((v,x,i)=>v+x*[.2126,.7152,.0722][i],0)}
   return sels.map(s=>{
    const n=document.querySelector(s);if(!n)return {s,missing:true};
    const color=rgb(getComputedStyle(n).color);let p=n,bg=null;
    while(p&&!bg){const c=getComputedStyle(p).backgroundColor;if(c!=='rgba(0, 0, 0, 0)'&&(!c.startsWith('rgba(')||c.endsWith(', 1)')))bg=rgb(c);p=p.parentElement;}
    if(!bg)bg=[255,248,236];
    const a=l(color),b=l(bg);return{s,color,bg,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
   });
  },selectors);
  console.log('light contrast',values);for(const v of values)assert.ok(!v.missing&&v.ratio>=4.5,v.s+' contrast '+v.ratio);
 }
 for(const w of [320,390,430]){
  const {ctx,requests,themeRequests}=await context(w,844,{realImages:true});const page=await ctx.newPage();
  await goto(page,'/');assert.ok((await state(page,'light')).navH<=76,'light default header expanded');
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),null,'default should not overwrite user preference');
  assert.deepEqual(themeRequests.at(-1),{mode:'light',blocking:'render'});
  assert.equal(await page.locator('#kv-theme-css').count(),1);
  await page.locator('#kv-theme-toggle').focus();await page.keyboard.press('Enter');assert.ok((await state(page,'dark')).navH<=76,'dark header expanded');
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),'dark');
  if(out&&w===390)await page.screenshot({path:path.join(out,'home-390-dark.png'),animations:'disabled'});
  await page.reload({waitUntil:'domcontentloaded'});await page.locator('#kv-theme-toggle').waitFor({state:'visible'});await state(page,'dark');
  assert.deepEqual(themeRequests.at(-1),{mode:'dark',blocking:'render'});
  await goto(page,'/articles');await state(page,'dark');
  await goto(page,'/');await state(page,'dark');
  await page.locator('#kv-theme-toggle').click();assert.ok((await state(page,'light')).navH<=76,'light header expanded');
  await contrast(page,['.articles-hero h1','.articles-hero p','#articlesGrid .article-title','#articlesGrid .article-summary','.kv-page-status','#kv-theme-toggle']);
  const animation=await page.locator('#articlesGrid .article-card').first().evaluate(n=>({name:getComputedStyle(n,'::after').animationName,opacity:getComputedStyle(n).opacity}));assert.equal(animation.name,'none');assert.equal(animation.opacity,'1');
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),'light');
  assert.equal(await page.locator('.kv-page-control[data-kv-action="number"]').count(),10);
  assert.equal(await page.locator('.kv-pagination').getAttribute('data-total-pages'),'21');
  if(out&&w===390)await page.screenshot({path:path.join(out,'home-390-light.png'),animations:'disabled'});
  await page.reload({waitUntil:'domcontentloaded'});await page.locator('#kv-theme-toggle').waitFor({state:'visible'});await state(page,'light');
  await goto(page,'/articles');await state(page,'light');
  if(w===390){
   await goto(page,canonical);await state(page,'light');await contrast(page,['.article-content p','.article-content h2','.toc-card a']);
   assert.equal(await page.locator('.hero-img-box').first().evaluate(n=>getComputedStyle(n,'::after').animationName),'none');
   if(out)await page.screenshot({path:path.join(out,'article-390-light.png'),animations:'disabled'});
   await goto(page,legacy);await state(page,'light');assert.ok(await page.locator('.kv-theme-legacy-row #kv-theme-toggle').count());await contrast(page,['.article-content p','.article-content h2','.toc-card a']);
   await goto(page,fallback);await state(page,'light');
  }
  // All calls to owned ad creative endpoints were satisfied synthetically.
  assert.ok(requests.every(p=>p.startsWith('/ads/')));
  await ctx.close();
 }
 for(const w of [1024,1366]){
  const {ctx}=await context(w,900,{mobile:false,motion:'no-preference',realImages:true});const page=await ctx.newPage();
  await goto(page,'/');await state(page,'light');
  await page.locator('#kv-theme-toggle').click();await state(page,'dark');
  const links=await page.locator('.navbar .nav-social-btn').evaluateAll(nodes=>nodes.map(n=>({text:n.textContent.trim(),r:n.getBoundingClientRect().toJSON()})));assert.equal(links.length,5);assert.ok(links.every(x=>x.text&&x.r.width>=44&&x.r.right<=w+1),'desktop social link lost/clipped');
  const wave=await page.locator('.navbar').evaluate(n=>({animation:getComputedStyle(n,'::after').animationName,iterations:getComputedStyle(n,'::after').animationIterationCount}));assert.equal(wave.animation,'kv-accent-wave');assert.equal(wave.iterations,'1');
  if(out&&w===1366)await page.screenshot({path:path.join(out,'home-1366-dark.png'),animations:'disabled'});
  await page.locator('#kv-theme-toggle').click();await state(page,'light');
  if(out&&w===1366)await page.screenshot({path:path.join(out,'home-1366-light.png'),animations:'disabled'});
  await goto(page,canonical);await state(page,'light');
  const aura=await page.locator('.hero-img-box').first().evaluate(n=>({name:getComputedStyle(n,'::after').animationName,iterations:getComputedStyle(n,'::after').animationIterationCount,click:getComputedStyle(n,'::after').pointerEvents}));assert.deepEqual(aura,{name:'kv-divine-aura',iterations:'1',click:'none'});
  await page.keyboard.press('Tab');
  await page.waitForSelector('.kv-desktop-banner-sticky iframe[src]',{timeout:10000});
  // A sticky element must first be scrolled into its sticky state (not its
  // normal-flow position). Same physical assertion as the existing PC suite.
  await page.evaluate(()=>window.scrollTo({top:650,behavior:'instant'}));
  await page.waitForFunction(()=>{const nav=document.querySelector('.navbar'),bar=document.querySelector('.kv-desktop-banner-sticky');return nav&&bar&&Math.abs(bar.getBoundingClientRect().top-nav.getBoundingClientRect().bottom)<4;},null,{timeout:2500});
  const g=await page.evaluate(()=>{const bar=document.querySelector('.kv-desktop-banner-sticky'),nav=document.querySelector('.navbar'),frame=bar.querySelector('iframe').getBoundingClientRect(),close=bar.querySelector('.kv-banner-close').getBoundingClientRect(),toggle=document.querySelector('#kv-theme-toggle').getBoundingClientRect();return {navBottom:nav.getBoundingClientRect().bottom,barTop:bar.getBoundingClientRect().top,frameW:frame.width,frameH:frame.height,closeBottom:close.bottom,frameTop:frame.top,toggleBottom:toggle.bottom}});
  console.log('light sticky geometry',g);assert.equal(g.frameW,728);assert.equal(g.frameH,90);assert.ok(g.closeBottom<=g.frameTop&&g.toggleBottom<=g.frameTop);assert.ok(Math.abs(g.barTop-g.navBottom)<4);
  if(w===1366)for(const p of sharedPages.slice(2)){await goto(page,p);await state(page,'light');}
  await ctx.close();
 }
 const {ctx}=await context(390,844,{blockedStorage:true});const page=await ctx.newPage();await goto(page,'/');await state(page,'light');await page.locator('#kv-theme-toggle').click();await state(page,'dark');await page.reload({waitUntil:'domcontentloaded'});await page.locator('#kv-theme-toggle').waitFor({state:'visible'});await state(page,'light');await ctx.close();
 const invalid=await context(390,844);const invalidPage=await invalid.ctx.newPage();await goto(invalidPage,'/');await invalidPage.evaluate(k=>localStorage.setItem(k,'invalid-mode'),key);await invalidPage.reload({waitUntil:'domcontentloaded'});await invalidPage.locator('#kv-theme-toggle').waitFor({state:'visible'});await state(invalidPage,'light');await invalid.ctx.close();
 await browser.close();console.log('PASS: real browser themes, contrast, local persistence/disabled storage, 320/390/430, 1024/1366, all key routes, reduced motion, and mocked banner regression');
}
main().catch(e=>{console.error(e);process.exitCode=1;process.exit(1);});
