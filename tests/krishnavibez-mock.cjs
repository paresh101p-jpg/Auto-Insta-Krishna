const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const root=require('node:path').resolve(process.argv[2] || '.', 'website/public');
const s=fs.readFileSync(root+'/js/mobile-nav.js','utf8');
function surface(viewport, width, hidden=false, id='kv-top-header-ad') {
 const requests=[]; const window={innerWidth:viewport};
 const document={readyState:'loading',addEventListener(){},createElement(tag){let o={tagName:tag.toUpperCase(),style:{},setAttribute(k,v){this[k]=v;}}; if(tag==='iframe')Object.defineProperty(o,'src',{set(v){requests.push(v);this._src=v},get(){return this._src}});return o;}};
 vm.runInNewContext(s,{window,document});
 const wrap={id,dataset:{},style:{},children:[],clientWidth:width,attrs:{},querySelector(sel){return this.children.find(c=>c.tagName==='IFRAME')||null},getClientRects(){return hidden?[]:[{}]},setAttribute(k,v){this.attrs[k]=v},append(...args){this.children.push(...args)}};
 return {window,wrap,requests,mount:()=>window.kvMountExistingBanner(wrap,true)};
}
const cases=[{v:320,w:320,expect:320},{v:360,w:360,expect:320},{v:390,w:390,expect:320},{v:768,w:768,expect:728},{v:1280,w:1280,expect:728},{v:768,w:710,expect:320},{v:320,w:304,expect:0},{v:319,w:319,expect:0},{v:390,w:0,expect:0},{v:390,w:390,expect:0,hidden:true}];
for(const c of cases){const m=surface(c.v,c.w,!!c.hidden,c.id);assert.equal(m.mount(),c.expect>0);assert.equal(m.requests.length,c.expect?1:0);assert.equal(m.wrap.style.paddingLeft,'0');assert.equal(m.wrap.style.paddingRight,'0');if(c.expect){let iframe=m.wrap.querySelector('iframe');assert.equal(iframe.width,c.expect);assert.equal(iframe.height,c.expect===320?50:90);assert.equal(iframe.loading,'lazy');assert.equal(iframe.src,`/ads/ad-${c.expect}x${iframe.height}.html`);assert.equal(iframe.style.height,iframe.height+'px');assert.equal(m.mount(),true);assert.equal(m.requests.length,1);m.window.innerWidth=320; m.wrap.clientWidth=320;assert.equal(m.mount(),true);assert.equal(m.requests.length,1);assert.equal(m.wrap.children.length,2);}console.log('PASS layout',c.v,'outer',c.w,'hidden',!!c.hidden,'creative',c.expect,'mock network requests',m.requests.length);}
const b=surface(390,390,false,'kv-article-bottom-ad');assert.equal(b.mount(),true);assert.equal(b.requests.length,1);
const unknown=surface(390,390,false,'unapproved-placement');assert.equal(unknown.mount(),false);assert.equal(unknown.requests.length,0);
assert(!s.includes('href="/#feed"'));assert(s.includes('href="/feed"'));assert(s.includes("aria-expanded"));assert(s.includes('drawer.inert = true'));assert(s.includes("e.key === 'Tab'"));
const ad=fs.readFileSync(root+'/js/adblock-notice.js','utf8');assert(!ad.includes('ad-320x50.html'));assert(!ad.includes('ad-728x90.html'));assert(ad.includes('window.kvMountExistingBanner(topAd)'));assert(ad.includes('window.kvMountExistingBanner(endAd, true)'));assert(ad.includes('ad-160x600.html'));assert(ad.includes('kv-article-native-ad'));assert(ad.includes("typeof window.kvMountExistingBanner !== 'function'"));
const css=fs.readFileSync(root+'/css/style.css','utf8');assert(css.includes('grid-template-columns:minmax(0,1fr)!important'));assert(css.includes('calc(68px + env(safe-area-inset-bottom))'));assert(css.includes('min-height:44px'));assert(css.includes('prefers-reduced-motion'));
console.log('PASS 10 widths/hidden + second slot + strict placement + dedupe + exact navigation + a11y static checks; mocked DOM, zero real network.');
