const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.join(__dirname,'website','public');
const canonical='man-bar-bar-bhatke-to-gita-ka-ek-shlok';
const missing='nakaratmak-vichar-aur-fear-of-unknown-bhagavad-gita-solution';
const fallback=fs.readdirSync(path.join(root,'articles')).find(p=>{
 const s=fs.readFileSync(path.join(root,'articles',p),'utf8');
 return !s.includes('mobile-nav.js')&&s.includes('adblock-notice.js');
}).replace(/\.html$/,'');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const mocked=[];
// All existing article HTML must use a shared script (or the guarded adblock fallback).
for (const file of fs.readdirSync(path.join(root,'articles')).filter(n=>n.endsWith('.html'))) {
  const page=fs.readFileSync(path.join(root,'articles',file),'utf8');
  assert.ok(page.includes('adblock-notice.js'),file+' lacks shared banner authority');
  assert.equal(/<iframe\b[^>]*\s+src=["'][^"']*\/ads\/ad-(728x90|320x50|160x600)\.html/i.test(page),false,file+' has an eager fixed banner');
}

(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 async function open(name,width,height,{touch=false,delayNav=false,listing=false,narrowWidth=0}={}){
   const context=await browser.newContext({viewport:{width,height},isMobile:touch,hasTouch:touch,serviceWorkers:'block'});
   const page=await context.newPage(),requests=[],blocked=[];
   await page.route('**/*',async route=>{
     const u=new URL(route.request().url());
     if(u.origin!=='https://krishnavibez.in'){blocked.push(u.hostname);return route.abort();}
     let p=u.pathname;
     if(/^\/ads\/ad-(728x90|320x50|160x600|300x250)\.html$/.test(p)){
       requests.push(p);
       return route.fulfill({status:200,contentType:'text/html',body:'<!doctype html><body style="background:#c3c3c3;margin:0">SYNTHETIC AD — NO NETWORK</body>'});
     }
     if(p==='/articles')p='/articles.html';
     if(/^\/articles\/[^/.]+$/.test(p))p+='.html';
     if(p==='/'||p==='/index.html')p='/index.html';
     if(p==='/js/mobile-nav.js'&&delayNav)await pause(700);
     if(p==='/js/mobile-nav.js'||p==='/js/adblock-notice.js'||p==='/css/style.css'||p==='/js/listing-ui.js'||p==='/css/listing-ui.css'||p==='/css/theme.css'||p.endsWith('.html')){
       const f=path.join(root,p);
       if(fs.existsSync(f)){
         let body=fs.readFileSync(f);
         // Synthetic constraint on the actual legacy slot, not a replacement banner implementation.
         if(narrowWidth&&p.startsWith('/articles/')&&p.endsWith('.html')){
           body=body.toString('utf8').replace('</head>','<style>.kv-owned-horizontal-banner{max-width:'+narrowWidth+'px!important}</style></head>');
         }
         return route.fulfill({status:200,contentType:p.endsWith('.js')?'application/javascript':p.endsWith('.css')?'text/css':'text/html',body});
       }
     }
     return route.fulfill({status:404,body:'offline fixture'});
   });
   await page.goto('https://krishnavibez.in/'+(listing?'articles':'articles/'+name),{waitUntil:'domcontentloaded'});
   await page.keyboard.press('Tab');await page.mouse.move(10,10);await page.mouse.wheel(0,50);await page.waitForTimeout(1600);
   mocked.push({name,width,height,requests,blocked:blocked.length});
   return {context,page,requests};
 }
 function horizontalCounts(requests){return requests.filter(p=>/ad-(728x90|320x50)\.html/.test(p));}
 async function waitForHorizontal(x,format){
   await x.page.waitForFunction(({f})=>[...document.querySelectorAll('iframe[src]')].some(i=>i.getAttribute('src')==='/ads/ad-'+f+'.html'),{f:format},{timeout:10000});
   await x.page.waitForTimeout(150);
   assert.deepEqual(horizontalCounts(x.requests),['/ads/ad-'+format+'.html'],'exactly one horizontal requested');
 }
 async function assertCloseClear(x,label,maxWidth){
   const r=await x.page.evaluate(()=>{
     const bar=document.querySelector('.kv-desktop-banner-sticky');
     const nav=document.querySelector('nav.navbar');
     const close=bar?.querySelector('.kv-banner-close'),frame=bar?.querySelector('iframe'),controls=bar?.querySelector('.kv-banner-controls');
     const b=bar?.getBoundingClientRect(),n=nav?.getBoundingClientRect(),c=close?.getBoundingClientRect(),f=frame?.getBoundingClientRect(),h=controls?.getBoundingClientRect();
     return {barWidth:b?.width,barHeight:b?.height,closeWidth:c?.width,closeHeight:c?.height,
       closeBottom:c?.bottom,frameTop:f?.top,frameWidth:f?.width,headerBottom:h?.bottom,
       position:close&&getComputedStyle(close).position,remaining:b&&n?innerHeight-b.height-n.height:0};
   });
   console.log(label+' close geometry',r);
   assert.ok(r.closeWidth>=44&&r.closeHeight>=44,label+' close touch target too small');
   assert.equal(r.position,'static',label+' close is placed as an overlay');
   assert.ok(r.closeBottom<=r.frameTop&&r.headerBottom<=r.frameTop,label+' close/control overlaps creative');
   assert.equal(r.frameWidth,728);
   if(maxWidth)assert.ok(r.barWidth<=maxWidth+1&&r.barWidth>=728,label+' narrow slot constraint not exercised');
   assert.ok(r.remaining>=220,label+' measured banner leaves too little reading space');
 }
 let x=await open(canonical,1366,900);
 await waitForHorizontal(x,'728x90');
 await x.page.evaluate(()=>window.scrollTo(0,650));await x.page.waitForTimeout(300);
 let geo=await x.page.evaluate(()=>{let b=document.querySelector('.kv-desktop-banner-sticky'),n=document.querySelector('nav.navbar'),f=b?.querySelector('iframe');return {style:b&&getComputedStyle(b).position,top:b?.getBoundingClientRect().top,bottom:n?.getBoundingClientRect().bottom,w:f?.getBoundingClientRect().width,h:f?.getBoundingClientRect().height,hasClose:!!b?.querySelector('button')}});
 console.log('desktop geometry',geo);
 assert.equal(geo.style,'sticky');assert.equal(geo.w,728);assert.equal(geo.h,90);assert.ok(Math.abs(geo.top-geo.bottom)<3,'banner not aligned beneath sticky navbar');
 assert.equal(geo.hasClose,true);
 await assertCloseClear(x,'desktop 1366×900');
 await x.page.setViewportSize({width:390,height:844});await x.page.waitForTimeout(220);
 assert.equal(await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>getComputedStyle(el).display),'none');
 assert.deepEqual(horizontalCounts(x.requests),['/ads/ad-728x90.html']);
 await x.page.setViewportSize({width:1366,height:900});await x.page.waitForTimeout(220);
 assert.equal(await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>getComputedStyle(el).position),'sticky');
 await x.page.locator('.kv-banner-close').click();await x.page.waitForTimeout(250);
 assert.equal(await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>getComputedStyle(el).display),'none');
 await x.page.mouse.wheel(0,200);await x.page.waitForTimeout(250);
 assert.deepEqual(horizontalCounts(x.requests),['/ads/ad-728x90.html'],'close/resize re-requested ad');
 console.log('desktop sticky + close + resize PASS');await x.context.close();

 x=await open(canonical,1024,768);await waitForHorizontal(x,'728x90');
 await x.page.evaluate(()=>window.scrollTo(0,500));await x.page.waitForTimeout(350);
 await assertCloseClear(x,'desktop 1024×768');
 assert.equal(await x.page.locator('#kv-sticky-ad-right').count(),0);
 console.log('1024×768 full-size nonoverlapping close PASS');await x.context.close();

 x=await open(fallback,1024,768,{delayNav:true,narrowWidth:760});await waitForHorizontal(x,'728x90');
 await assertCloseClear(x,'legacy 760px constrained slot at 1024×768',760);
 console.log('narrow legacy slot close separation PASS');await x.context.close();

 x=await open(canonical,1024,768,{narrowWidth:710});
 assert.equal(horizontalCounts(x.requests).length,0,'too narrow legacy slot made an ad request');
 assert.equal(await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>getComputedStyle(el).display),'none');
 console.log('actual slot below 728px requests nothing PASS');await x.context.close();

 x=await open(canonical,1024,450);await waitForHorizontal(x,'728x90');
 assert.equal(await x.page.locator('.kv-desktop-banner-sticky').count(),0);
 console.log('short desktop preserves normal banner and reading area PASS');await x.context.close();

 for(const width of [320,390]){
   x=await open(canonical,width,844,{touch:true});await waitForHorizontal(x,'320x50');
   let f=await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>({pos:getComputedStyle(el).position,w:el.querySelector('iframe').getBoundingClientRect().width,h:el.querySelector('iframe').getBoundingClientRect().height}));
   assert.notEqual(f.pos,'sticky');assert.equal(f.w,320);assert.equal(f.h,50);
   assert.equal(await x.page.locator('.kv-banner-close').count(),0);
   assert.equal(await x.page.locator('#mobileBottomNav').isVisible(),true);
   assert.equal(x.requests.filter(p=>p.includes('160x600')).length,0);
   console.log('phone '+width+' 320×50 normal + bottom nav PASS');await x.context.close();
 }
 x=await open(canonical,1920,1080);await waitForHorizontal(x,'728x90');await x.page.waitForTimeout(400);
 let side=await x.page.locator('#kv-sticky-ad-right').count();
 assert.equal(side,1);assert.equal(await x.page.locator('#kv-sticky-ad-left').count(),0);
 let sr=await x.page.evaluate(()=>{let s=document.querySelector('#kv-sticky-ad-right').getBoundingClientRect(),a=document.querySelector('.article-wrap').getBoundingClientRect(),b=document.querySelector('.kv-desktop-banner-sticky').getBoundingClientRect();return {left:s.left,articleRight:a.right,top:s.top,barBottom:b.bottom,bottom:s.bottom,inner:innerHeight}});
 console.log('wide side geometry',sr);
 assert.ok(sr.left>=sr.articleRight+10&&sr.top>=sr.barBottom&&sr.bottom<=sr.inner,'side ad overlap');
 assert.equal(x.requests.filter(p=>p.includes('160x600')).length,1);
 const sideControls=await x.page.locator('#kv-sticky-ad-right').evaluate(el=>{
   const c=el.querySelector('button').getBoundingClientRect(),f=el.querySelector('iframe').getBoundingClientRect();
   return {w:c.width,h:c.height,gap:f.top-c.bottom};
 });
 assert.ok(sideControls.w>=44&&sideControls.h>=44&&sideControls.gap>=0,'side close overlaps its ad or is too small');
 await x.page.setViewportSize({width:1920,height:650});await x.page.waitForTimeout(300);
 assert.equal(await x.page.locator('#kv-sticky-ad-right').isVisible(),false);
 assert.equal(x.requests.filter(p=>p.includes('160x600')).length,1);
 console.log('wide one-side + short viewport hide PASS');await x.context.close();
 for(const [name,opt] of [[missing,{}],[fallback,{delayNav:true}]]){
   x=await open(name,1366,900,opt);await waitForHorizontal(x,'728x90');assert.equal(await x.page.locator('.kv-desktop-banner-sticky').count(),1);
   console.log((name===missing?'missing-script legacy':'delayed adblock-only fallback')+' PASS');await x.context.close();
 }
 x=await open(canonical,1366,900,{listing:true});await waitForHorizontal(x,'728x90');assert.equal(await x.page.locator('.kv-desktop-banner-sticky').count(),0);
 console.log('nonarticle listing remains nonsticky + unique unit PASS');await x.context.close();
 x=await open(canonical,300,700,{touch:true});
 assert.equal(horizontalCounts(x.requests).length,0);console.log('under 320px no ad request PASS');await x.context.close();
 await browser.close();
 console.log('OFFLINE CHROMIUM PASS; no vendor traffic; mocked creative requests only.');
})().catch(e=>{console.error(e);process.exit(1)});
