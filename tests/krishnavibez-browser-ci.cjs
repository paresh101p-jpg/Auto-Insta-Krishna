// Node + Playwright, actual Chromium geometry; zero external network and zero live ad impressions.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs'); const path = require('node:path');
const root=path.resolve(process.argv[2]||'.','website/public');
const origin='http://krishnavibez-fixture.invalid';
const article='/articles/kharmas-me-na-kare-ye-5-kaam-shri-krishna-niyam';
const pageRoutes=['/',article,'/articles','/feed'];
const MIME={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.ico':'image/x-icon','.woff2':'font/woff2','.txt':'text/plain'};
function resolvePublic(p){const rel=decodeURIComponent(p).replace(/^\/+/, ''); const files=[rel,rel+'.html',path.join(rel,'index.html')]; if(!rel)files.unshift('index.html');for(const f of files){const full=path.resolve(root,f);if(full.startsWith(root+path.sep)&&fs.existsSync(full)&&fs.statSync(full).isFile())return full;}return null;}
(async()=>{const browser=await chromium.launch({headless:true});try{for(const width of [320,360,390,412,768,1024,1280,1440])for(const routePath of pageRoutes){
 const context=await browser.newContext({viewport:{width,height:900},serviceWorkers:'block',hasTouch:width<768,isMobile:width<768});
 const mockHits=[];let externalBlocked=0;await context.route('**/*',async route=>{const req=route.request(),url=new URL(req.url());
   // Every external request, including vendor scripts, trackers, fonts and media, is denied before network.
   if(url.origin!==origin){externalBlocked++;return route.fulfill({status:200,contentType:req.resourceType()==='script'?'application/javascript':'text/plain',body:''});}
   const banner=url.pathname.match(/^\/ads\/ad-(320x50|728x90|160x600)\.html$/); if(banner){mockHits.push({size:banner[1],frame:req.frame()});const [w,h]=banner[1].split('x');return route.fulfill({status:200,contentType:'text/html',body:`<!doctype html><style>body{margin:0}div{width:${w}px;height:${h}px;background:#345;color:white;font:12px sans-serif}</style><div>LOCAL MOCK AD — no network</div>`});}
   if(req.resourceType()==='media'||/\.(mp3|mp4|wav|aac|ogg|m4a|webm)$/i.test(url.pathname))return route.abort();
   const f=resolvePublic(url.pathname),ext=f&&path.extname(f).toLowerCase();if(!f||!MIME[ext])return route.fulfill({status:404,body:''});
   return route.fulfill({status:200,contentType:MIME[ext],body:fs.readFileSync(f)});
 });
 const page=await context.newPage();const err=[];page.on('pageerror',e=>{if(/kvMountExistingBanner|initMobileNav|mountArticleAndHeaderAds/.test(e.stack||e.message))err.push(String(e));});
 try{const res=await page.goto(origin+routePath,{waitUntil:'domcontentloaded'});assert.equal(res.status(),200,routePath);await page.evaluate(()=>window.dispatchEvent(new Event('scroll')));await page.waitForSelector('#kv-top-header-ad iframe',{timeout:8000});
 const state=await page.evaluate(()=>{const top=document.querySelector('#kv-top-header-ad'),ifr=top.querySelector('iframe'),b=ifr.getBoundingClientRect(),slot=top.getBoundingClientRect();return{width:innerWidth,docWidth:document.documentElement.scrollWidth,topCount:document.querySelectorAll('#kv-top-header-ad').length,iframeCount:top.querySelectorAll('iframe').length,frame:{width:b.width,height:b.height,left:b.left,right:b.right},slot:{left:slot.left,right:slot.right,width:slot.width},src:ifr.getAttribute('src'),grid:document.querySelector('#articlesGrid .article-card')?.getBoundingClientRect().width||0,article:document.querySelector('.article-wrap')?.getBoundingClientRect().width||0};});
 assert.equal(state.width,width);assert.equal(state.topCount,1);assert.equal(state.iframeCount,1);assert.ok(state.docWidth<=width+1,`page overflow ${JSON.stringify(state)}`);assert.ok(state.frame.left>=state.slot.left-1 && state.frame.right<=state.slot.right+1,`ad crop ${JSON.stringify(state)}`);const size=width>=768&&state.slot.width>=728?728:320;assert.equal(state.frame.width,size);assert.equal(state.frame.height,size===728?90:50);assert.match(state.src,new RegExp(`ad-${size}x`));if(routePath==='/')assert.ok(state.grid<=width&&state.grid>0);if(routePath===article)assert.ok(state.article<=width&&state.article>0);
 if(width<768){const button=page.locator('#mobileMenuBtn');assert.ok(await button.isVisible());await button.click();await page.waitForSelector('#mobileDrawer.open');assert.equal(await button.getAttribute('aria-expanded'),'true');assert.equal(await page.locator('#mobileDrawer').getAttribute('aria-hidden'),'false');assert.equal(await page.locator('#mobileDrawer a[href="/feed"]').count()>0,true);await page.keyboard.press('Escape');assert.equal(await button.getAttribute('aria-expanded'),'false');assert.equal(await page.locator('#mobileDrawer').getAttribute('aria-hidden'),'true');}
 // Repeated triggers/direct helper calls must not create another top-frame navigation.
 const topFrame=await (await page.locator('#kv-top-header-ad iframe').elementHandle()).contentFrame();const countTop=()=>mockHits.filter(hit=>hit.frame===topFrame).length;const before=countTop();assert.equal(before,1);await page.evaluate(()=>{const wrap=document.getElementById('kv-top-header-ad');for(let n=0;n<5;n++){window.kvMountExistingBanner(wrap);window.dispatchEvent(new Event('scroll'));}});await page.waitForTimeout(500);assert.equal(await page.locator('#kv-top-header-ad iframe').count(),1);assert.equal(countTop(),before,'top ad must never navigate again on repeated triggers');assert.equal(err.length,0,err.join('\n'));
 // An initial sub-320/hidden placement should fail closed, not issue an ad request.
 if(width===320){const small=await page.evaluate(()=>{const w=document.createElement('div');w.id='kv-article-bottom-ad';w.style.cssText='display:none;width:304px';document.body.append(w);const result=window.kvMountExistingBanner(w);const count=w.querySelectorAll('iframe').length;w.remove();return{result,count};});assert.deepEqual(small,{result:false,count:0});}
 console.log('PASS',width,routePath,'top',size,'external blocked',externalBlocked,'mock requests',mockHits.length,'before repeated trigger',before);
 }finally{await context.close();}
 }}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
