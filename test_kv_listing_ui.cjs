const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.join(__dirname,'website','public');
const out=process.env.KV_PREVIEW_DIR||'';
const ORIGIN='https://krishnavibez.in';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const cardsSelector='#articlesGrid > .article-card, #articlesGrid > article';
const mediaTypes={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.svg':'image/svg+xml','.gif':'image/gif','.woff2':'font/woff2'};
const mockPhoto='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675"><rect width="1200" height="675" fill="#192335"/><text x="600" y="345" fill="#b8c5d7" font-size="36" text-anchor="middle">SYNTHETIC IMAGE</text></svg>';

(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 if(out)fs.mkdirSync(out,{recursive:true});
 async function open(routePath,width,height,{mobile=true,emptyAd=false,extraCards=0,realImages=false,js=true}={}){
   const context=await browser.newContext({viewport:{width,height},isMobile:mobile,hasTouch:mobile,javaScriptEnabled:js,serviceWorkers:'block',reducedMotion:'reduce'});
   const page=await context.newPage(),ads=[],aborted=[];
   await page.route('**/*',async route=>{
     const u=new URL(route.request().url());
     // Nothing outside the test origin reaches the network, including ALL real ad/analytics/consent endpoints.
     if(u.origin!==ORIGIN){aborted.push(u.hostname);return route.abort();}
     let p=u.pathname;
     if(/^\/ads\/ad-(728x90|320x50|160x600|300x250)\.html$/.test(p)){
       ads.push(p);
       return route.fulfill({status:200,contentType:'text/html',body:emptyAd?'<!doctype html><body></body>':'<!doctype html><body style="background:#192335;color:#dbe1ec;margin:0;display:grid;place-items:center;height:100%;font:12px system-ui">SYNTHETIC AD SLOT — NO NETWORK</body>'});
     }
     if(p==='/')p='/index.html';
     if(p==='/articles')p='/articles.html';
     if(/^\/articles\/[^/.]+$/.test(p))p+='.html';
     const f=path.resolve(root,'.'+p);
     if(!f.startsWith(root+path.sep))return route.abort();
     if(mediaTypes[path.extname(f)]){
       if(realImages&&fs.existsSync(f))return route.fulfill({status:200,contentType:mediaTypes[path.extname(f)],body:fs.readFileSync(f)});
       return route.fulfill({status:200,contentType:'image/svg+xml',body:mockPhoto});
     }
     const allowed=['/js/mobile-nav.js','/js/adblock-notice.js','/js/listing-ui.js','/css/style.css','/css/listing-ui.css','/css/theme.css'];
     if(allowed.includes(p)||p.endsWith('.html')){
       if(fs.existsSync(f)){
         let body=fs.readFileSync(f);
         if(extraCards&&p==='/index.html'){
           let more='';for(let i=1;i<=extraCards;i++)more+='<article class="article-card"><h2 class="article-title"><a href="/articles/synthetic-'+i+'">SYNTHETIC FUTURE CARD '+i+'</a></h2></article>';
           body=body.toString('utf8').replace('</main>',more+'</main>');
         }
         return route.fulfill({status:200,contentType:p.endsWith('.js')?'application/javascript':p.endsWith('.css')?'text/css':'text/html',body});
       }
     }
     return route.fulfill({status:404,body:'offline fixture'});
   });
   await page.goto(ORIGIN+routePath,{waitUntil:'domcontentloaded'});
   if(js){ await page.keyboard.press('Tab'); await page.waitForTimeout(500); }
   return {page,context,ads,aborted,width,height};
 }
 async function assertCompact(x){
   const {page,width}=x;
   await page.waitForFunction(()=>document.body.classList.contains('kv-compact-nav-ready'));
   const g=await page.evaluate(()=>{const n=document.querySelector('.navbar'),h=document.querySelector('.articles-hero'),m=document.getElementById('mobileMenuBtn'),c=document.querySelector('#articlesGrid > .article-card');return {
     navHeight:n.getBoundingClientRect().height,
     navCenter:getComputedStyle(document.querySelector('.nav-center')).display,
     heroTopPadding:getComputedStyle(h).paddingTop,heroHeight:h.getBoundingClientRect().height,
     heroTextHeight:h.querySelector('h1').getBoundingClientRect().height+h.querySelector('p').getBoundingClientRect().height,
     menuWidth:m.getBoundingClientRect().width,menuHeight:m.getBoundingClientRect().height,
     firstCardWidth:c.getBoundingClientRect().width,columns:getComputedStyle(document.getElementById('articlesGrid')).gridTemplateColumns,
     scrollWidth:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,
     bottomNav:getComputedStyle(document.getElementById('mobileBottomNav')).display
   }});
   console.log('mobile geometry '+width,g);
   assert.ok(g.navHeight<=76,'header not compact');
   assert.equal(g.navCenter,'none','duplicate header links still visible');
   assert.ok(parseFloat(g.heroTopPadding)<=24,'large mobile hero whitespace remains');
   assert.ok(g.heroHeight-g.heroTextHeight<=46,'excess whitespace beyond full title and paragraph copy');
   assert.ok(g.heroHeight<280,'hero layout unexpectedly expanded');
   assert.ok(g.menuWidth>=44&&g.menuHeight>=44,'menu hit target');
   assert.ok(g.firstCardWidth>width-45&&g.firstCardWidth<=width,'card not one readable column');
   assert.equal(g.columns.trim().split(/\s+/).length,1,'listing not one column');
   assert.ok(g.scrollWidth<=g.viewport+1,'horizontal overflow');
   assert.notEqual(g.bottomNav,'none','bottom navigation missing');
   const read=await page.locator('#articlesGrid .read-more-btn').first().boundingBox();
   assert.ok(read.height>=44,'article CTA touch target too small');
 }
 async function assertPage(x,p,total=21,count=187){
   const {page}=x;const nav=page.locator('.kv-pagination');
   await page.waitForFunction(({p})=>document.querySelector('.kv-pagination')?.dataset.currentPage===String(p),{p});
   assert.equal(await nav.getAttribute('data-total-pages'),String(total));
   const info=await page.evaluate(({selector})=>{
     const all=[...document.querySelectorAll(selector)];
     return {count:all.length,visible:all.flatMap((c,i)=>getComputedStyle(c).display==='none'?[]:[i]),
       number:[...document.querySelectorAll('.kv-page-control[data-kv-action="number"]')].map(b=>Number(b.textContent)),
       current:document.querySelector('.kv-page-control[aria-current="page"]')?.textContent,
       btnRows:new Set([...document.querySelectorAll('.kv-page-control')].map(b=>b.getBoundingClientRect().top)).size,
       controlsWidth:document.querySelector('.kv-page-controls').getBoundingClientRect().width,
       targets:[...document.querySelectorAll('.kv-page-control')].every(b=>b.getBoundingClientRect().width>=44&&b.getBoundingClientRect().height>=44)
     };
   },{selector:cardsSelector});
   assert.equal(info.count,count,'source card count changed');
   assert.deepEqual(info.visible,Array.from({length:Math.min(9,count-(p-1)*9)},(_,i)=>(p-1)*9+i),'missing or repeated cards');
   assert.ok(info.number.length<=10&&info.number.includes(p),'number window invalid');
   assert.equal(info.current,String(p),'current page is not announced');
   assert.equal(info.targets,true,'tiny pagination target');
   if(x.width<=430)assert.ok(info.btnRows<=2,'mobile controls exceed two rows');
   assert.equal(await nav.locator('[data-kv-action="prev"]').isDisabled(),p===1);
   assert.equal(await nav.locator('[data-kv-action="next"]').isDisabled(),p===total);
 }
 async function jump(x,n){await x.page.locator('.kv-page-control[data-kv-action="number"][data-page="'+n+'"]').click();}
 async function next(x){await x.page.locator('.kv-page-control[data-kv-action="next"]').click();}
 let x=await open('/',320,760);
 await assertCompact(x);await assertPage(x,1);
 const gridLinks=await x.page.locator('#articlesGrid a[href^="/articles/"]').count();
 assert.ok(gridLinks>187,'original article links absent');
 assert.equal(await x.page.locator('#loadMoreBtn').isVisible(),false);
 // Every one of the 21 original pages, including the final seven cards, is reachable in order.
 for(let p=2;p<=21;p++){await next(x);await assertPage(x,p);}
 assert.equal(await x.page.locator('#articlesGrid a[href^="/articles/"]').count(),gridLinks);
 assert.equal(x.page.url(),ORIGIN+'/');
 await x.page.evaluate(()=>history.back());await assertPage(x,20);
 await x.page.evaluate(()=>history.forward());await assertPage(x,21);
 console.log('all 21 pages / 187 cards / same-URL history / two rows PASS');
 if(out){await x.page.locator('.kv-pagination').scrollIntoViewIfNeeded();await x.page.screenshot({path:path.join(out,'mock-pagination-320-last-page.png')});}
 await x.context.close();

 x=await open('/',390,844,{realImages:true});
 await assertCompact(x);await assertPage(x,1);
 await x.page.waitForTimeout(450);
 if(out){await x.page.evaluate(()=>window.scrollTo(0,0));await x.page.screenshot({path:path.join(out,'mock-home-mobile-390.png')});}
 await jump(x,10);await assertPage(x,10);await next(x);await assertPage(x,11);
 assert.deepEqual(await x.page.locator('.kv-page-control[data-kv-action="number"]').allTextContents(),Array.from({length:10},(_,i)=>String(i+11)));
 if(out){await x.page.locator('.kv-pagination').scrollIntoViewIfNeeded();await x.page.screenshot({path:path.join(out,'mock-pagination-390-pages-11-20.png')});}
 await jump(x,20);await next(x);await assertPage(x,21);
 console.log('ten direct controls + Prev/Next window boundaries PASS');
 await x.page.locator('#mobileMenuBtn').click();
 assert.equal(await x.page.locator('#mobileDrawer').getAttribute('aria-hidden'),'false');
 for(const href of ['/', '/articles', '/feed', '/about', '/contact', '/privacy-policy', '/terms', '/disclaimer'])assert.ok(await x.page.locator('#mobileDrawer a[href="'+href+'"]').count(),'drawer lost '+href);
 await x.page.locator('#mobileDrawer .drawer-close-btn').click();
 assert.equal(await x.page.locator('#mobileDrawer').getAttribute('aria-hidden'),'true');
 console.log('compact menu reaches all original nav destinations PASS');
 await x.context.close();

 x=await open('/',430,900,{emptyAd:true});
 await assertCompact(x);await assertPage(x,1);
 await x.page.waitForFunction(()=>!!document.querySelector('iframe[src="/ads/ad-320x50.html"]'));
 assert.equal(x.ads.filter(p=>p==='/ads/ad-320x50.html').length,1);
 assert.equal(x.ads.filter(p=>p==='/ads/ad-728x90.html').length,0);
 assert.notEqual(await x.page.locator('.kv-owned-horizontal-banner').evaluate(el=>getComputedStyle(el).display),'none');
 console.log('silent empty ad unchanged, no fake fill/re-request PASS');await x.context.close();

 x=await open('/articles',390,844,{realImages:true});await assertCompact(x);
 assert.equal(await x.page.locator(cardsSelector).count(),149);
 assert.equal(await x.page.locator('.kv-pagination').count(),0);
 assert.equal(await x.page.evaluate(s=>[...document.querySelectorAll(s)].filter(c=>getComputedStyle(c).display!=='none').length,cardsSelector),149);
 if(out){await x.page.evaluate(()=>window.scrollTo(0,0));await x.page.screenshot({path:path.join(out,'mock-articles-mobile-390.png')});}
 console.log('direct article listing all links visible and compact layout PASS');await x.context.close();

 x=await open('/',1366,900,{mobile:false});await assertPage(x,1);
 const desk=await x.page.evaluate(()=>({nav:getComputedStyle(document.querySelector('.nav-center')).display,hero:parseFloat(getComputedStyle(document.querySelector('.articles-hero')).paddingTop),grid:getComputedStyle(document.getElementById('articlesGrid')).gridTemplateColumns}));
 assert.notEqual(desk.nav,'none');assert.ok(desk.hero>=50);assert.equal(desk.grid.trim().split(/\s+/).length,3);
 console.log('PC listing retains desktop nav and three columns PASS');await x.context.close();

 x=await open('/',390,844,{extraCards:3});await assertPage(x,1,22,190);
 await jump(x,10);await next(x);await jump(x,20);await next(x);await next(x);await assertPage(x,22,22,190);
 console.log('future inserted article cards automatically create new reachable page PASS');await x.context.close();

 x=await open('/',390,844,{js:false});
 assert.notEqual(await x.page.locator('.nav-center').evaluate(el=>getComputedStyle(el).display),'none');
 assert.equal(await x.page.locator('.kv-pagination').count(),0);
 console.log('no-JS original top links retained PASS');await x.context.close();
 await browser.close();
 console.log('OFFLINE LISTING UI/ALL PAGINATION PASS — no ad/vendor network calls.');
})().catch(e=>{console.error(e);process.exit(1)});
