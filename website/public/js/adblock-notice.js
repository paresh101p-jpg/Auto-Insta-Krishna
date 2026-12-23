(function(){
  function showAdblockPopup(){
    if (document.getElementById('kv-adblock-overlay')) return;
    var overlay = document.createElement('div');
    overlay.id = 'kv-adblock-overlay';
    overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:999999;display:flex;align-items:center;justify-content:center;padding:16px;';
    overlay.innerHTML = '\
      <div style="max-width:420px;width:100%;background:#1a1408;color:#fff7df;border:1px solid #d4a017;border-radius:16px;padding:24px 20px;text-align:center;font-family:system-ui,-apple-system,sans-serif;box-shadow:0 10px 40px rgba(0,0,0,.5)">\
        <div style="font-size:28px;margin-bottom:8px">🙏</div>\
        <h2 style="margin:0 0 10px;font-size:22px;color:#ffd166">AdBlocker चालू है</h2>\
        <p style="margin:0 0 14px;line-height:1.6;font-size:15px;color:#f3e7c3">कृपया इस वेबसाइट के लिए AdBlocker बंद कर दें। इससे आपको विज्ञापन दिखेंगे और आप वेबसाइट बिना रुकावट इस्तेमाल कर पाएँगे।</p>\
        <p style="margin:0 0 18px;line-height:1.5;font-size:13px;color:#d8cfae">AdBlocker बंद करने के बाद नीचे बटन दबाएँ।</p>\
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap">\
          <button id="kv-adblock-recheck" style="background:#f5c542;color:#1a1408;border:none;padding:11px 18px;border-radius:10px;font-weight:700;cursor:pointer;font-size:15px">मैंने AdBlock बंद कर दिया</button>\
          <button id="kv-adblock-close" style="background:transparent;color:#f3e7c3;border:1px solid #8a7a52;padding:11px 18px;border-radius:10px;cursor:pointer;font-size:14px">अभी जारी रखें</button>\
        </div>\
      </div>';
    document.body.appendChild(overlay);
    document.getElementById('kv-adblock-recheck').onclick = function(){
      overlay.remove();
      setTimeout(runCheck, 300);
    };
    document.getElementById('kv-adblock-close').onclick = function(){
      overlay.remove();
      // soft reminder later
      setTimeout(runCheck, 15000);
    };
  }

  function detectedByBait(){
    var bait = document.createElement('div');
    bait.className = 'adsbox ad-banner ad-unit adsbygoogle ad-placement';
    bait.style.cssText = 'position:absolute;left:-9999px;top:-9999px;width:1px;height:1px;pointer-events:none;';
    bait.innerHTML = '&nbsp;';
    document.body.appendChild(bait);
    var blocked = false;
    var style = window.getComputedStyle(bait);
    if (!bait || bait.offsetParent === null || bait.offsetHeight === 0 || style.display === 'none' || style.visibility === 'hidden') blocked = true;
    bait.remove();
    return blocked;
  }

  function runCheck(){
    if (!document.body) return;
    try {
      var blocked = detectedByBait();
      // also check if our ad script was blocked
      var adScript = document.querySelector('script[src*="bicea.org"],script[src*="quge5.com"]');
      var scriptBlocked = false;
      if (adScript) {
        // if script tag exists but global ad container didn't get expected fill, don't over-detect
      }
      if (blocked) showAdblockPopup();
    } catch(e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(runCheck, 1200); });
  else setTimeout(runCheck, 1200);
})();
