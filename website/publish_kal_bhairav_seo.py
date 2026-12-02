#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builder for: काल भैरव जयंती — पूजा विधि, काला कुत्ता रहस्य, 5 शक्तिशाली मंत्र.
Reuses the existing Hallmark luxury-dark article template (no UI/CSS changes)."""
import json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(BASE, "public")
ART = os.path.join(PUB, "articles")
TEMPLATE = os.path.join(ART, "margashirsha-maah-krishna-vishesh-kripa-5-niyam.html")

SLUG = "kal-bhairav-jayanti-puja-vidhi-5-shaktishali-mantra"
URL = f"https://krishnavibez.in/articles/{SLUG}"
TITLE = "काल भैरव जयंती: पूजा विधि, काला कुत्ता-रोटी का असली रहस्य और 5 शक्तिशाली मंत्र"
META = ("काल भैरव जयंती पर जानिए कौन हैं काल भैरव, ब्रह्मा के पांचवें मुख की पौराणिक कथा, घर पर "
        "पूजा विधि, काला कुत्ता और रोटी की मान्यता का सच, क्या करें-क्या न करें और 5 शक्तिशाली मंत्रों "
        "का जाप विधि।")
KEYWORDS = ("काल भैरव जयंती, Kal Bhairav Jayanti, भैरव अष्टमी, काल भैरव पूजा विधि, काल भैरव मंत्र, "
            "ॐ कालभैरवाय नमः, बटुक भैरव मंत्र, भैरव गायत्री, काला कुत्ता रोटी मान्यता, काशी के कोतवाल, "
            "शनि दोष उपाय, Krishna Vibez")
DATE_STR = "2026-12-02"
NOW_ISO = "2026-12-02T09:30:00+05:30"
HERO = "/images/articles/kal-bhairav-hero.jpg"
HERO_CB = "https://files.catbox.moe/52xpc1.jpg"
SUMMARY = ("काल भैरव जयंती: भय हरने वाले देवता की कथा, घर पर 11 चरणों वाली पूजा विधि, काला कुत्ता-रोटी "
           "की मान्यता का सच और 5 शक्तिशाली मंत्रों का जाप विधि।")

with open(TEMPLATE, encoding="utf-8") as f:
    tpl = f.read()

start = tpl.index('<link rel="preconnect" href="https://fonts.googleapis.com">')
end = tpl.index("</head>")
HEAD_CSS = tpl[start:end]

IMAGES = [
    ("/images/articles/kal-bhairav-temple.jpg", "https://files.catbox.moe/y432uh.jpg",
     "रात्रि में काल भैरव मंदिर प्रांगण, त्रिशूल और दीपों की रोशनी में भक्त"),
    ("/images/articles/kal-bhairav-devotee.jpg", "https://files.catbox.moe/ifqsyj.jpg",
     "भक्त अपने हाथों से काल भैरव जी को सरसों तेल का दीप अर्पित करते हुए"),
    ("/images/articles/kal-bhairav-dog.jpg", "https://files.catbox.moe/n8vd7b.jpg",
     "भैरव जी का वाहन श्वान मंदिर की सीढ़ियों पर रक्षा करता हुआ"),
]

FAQ = [
    ("काल भैरव जयंती कब मनाई जाती है?",
     "काल भैरव जयंती मार्गशीर्ष मास के कृष्ण पक्ष की अष्टमी तिथि (भैरव अष्टमी) को मनाई जाती है। "
     "इस वर्ष यह 2 दिसंबर 2026 को पड़ रही है। तिथि हर वर्ष अंग्रेजी कैलेंडर में बदलती रहती है, "
     "इसलिए पंचांग देखकर अष्टमी तिथि की पुष्टि कर लें।"),
    ("काल भैरव कौन हैं और उनका क्या महत्व है?",
     "काल भैरव भगवान शिव के उग्र एवं रक्षक स्वरूप हैं। शास्त्रों में उन्हें काशी का कोतवाल (नगर रक्षक) "
     "कहा गया है, जो भक्तों की रक्षा करते हैं और अधर्म का दमन करते हैं। 'भैरव' शब्द का अर्थ है भयानक, "
     "परंतु भक्तों के लिए वे भय को हरने वाले देवता हैं।"),
    ("काल भैरव जयंती पर कुत्ते को रोटी क्यों दी जाती है?",
     "श्वान (कुत्ता) भगवान भैरव का वाहन और द्वारपाल माना जाता है। मान्यता है कि भैरव जयंती पर कुत्ते को "
     "रोटी अथवा भोजन अर्पित करने से भैरव जी प्रसन्न होते हैं और घर-परिवार की रक्षा करते हैं। यह परंपरा "
     "जीवों के प्रति दया और अन्न-दान के धर्म को भी दर्शाती है।"),
    ("घर पर काल भैरव जी की पूजा कैसे करें?",
     "स्नान करके स्वच्छ वस्त्र पहनें, पूजा स्थल पर काल भैरव जी का चित्र स्थापित करें, सरसों के तेल का "
     "दीपक जलाएं, गुड़, काली उड़द, काले तिल और नारियल का नैवेद्य अर्पित करें और 'ॐ कालभैरवाय नमः' "
     "मंत्र का 108 बार जाप करें। अंत में कुत्ते या किसी जीव को भोजन अवश्य दें।"),
    ("काल भैरव जयंती पर क्या नहीं करना चाहिए?",
     "इस दिन मांस-मदिरा से दूर रहें, क्रोध, हिंसा और किसी को डराने से बचें, पूजा में अपवित्रता न रखें और "
     "किसी को हानि पहुंचाने के उद्देश्य से तांत्रिक प्रयोग न करें। भैरव जी की उपासना श्रद्धा, सत्य और "
     "प्रेम से ही फल देती है।"),
    ("काल भैरव जयंती पर कौन सा मंत्र जपना सबसे अच्छा है?",
     "सबसे सरल और शास्त्र सम्मत जाप 'ॐ कालभैरवाय नमः' है। यदि समय अधिक हो तो बटुक भैरव मंत्र या काल भैरव "
     "गायत्री का 108 बार जाप करें। जाप के समय पूर्व या उत्तर दिशा की ओर मुख करें।"),
]

article = f"""    <div class="article-badge">🔥 काल भैरव जयंती विशेष</div>
    <h1 class="article-title">{TITLE}</h1>

    <div class="meta-bar">
      <span>✍️ परेश पडसाला (Krishna Vibez)</span>
      <span>📅 02-12-2026</span>
      <span>⏱️ 12 मिनट पठन</span>
    </div>

    <div class="hero-img-box">
      <img src="{HERO}" alt="{TITLE}" loading="eager" width="1200" height="675"
           onerror="this.onerror=null;this.src='{HERO_CB}';">
    </div>

    <article class="article-content">
      <!-- Table of Contents -->
      <div class="toc-box">
        <div class="toc-title">📑 लेख की मुख्य विषय-सूची (Table of Contents)</div>
        <ul class="toc-list">
          <li><a href="#sec-1">1. प्रस्तावना: भय हरने वाले देवता हैं काल भैरव</a></li>
          <li><a href="#sec-2">2. कौन हैं काल भैरव? ब्रह्मा के पांचवें मुख की पौराणिक कथा</a></li>
          <li><a href="#sec-3">3. काल भैरव जयंती: तिथि, मंदिर और अद्भुत मान्यताएँ</a></li>
          <li><a href="#sec-4">4. घर पर पूजा विधि: सामग्री और 11 सरल चरण</a></li>
          <li><a href="#sec-5">5. काल भैरव के 5 शक्तिशाली मंत्र और जाप विधि</a></li>
          <li><a href="#sec-6">6. काला कुत्ता और रोटी की मान्यता: सच क्या है?</a></li>
          <li><a href="#sec-7">7. क्या करें और क्या न करें + शनि-शत्रु-भय के 5 उपाय</a></li>
          <li><a href="#sec-8">8. अक्सर पूछे जाने वाले प्रश्न (FAQ)</a></li>
          <li><a href="#sec-9">9. निष्कर्ष: भय से भरोसे की यात्रा</a></li>
        </ul>
      </div>

      <section id="sec-1">
        <h2>1. प्रस्तावना: भय हरने वाले देवता हैं काल भैरव</h2>
        <p>
          मनुष्य के जीवन में दो ही ताकतें सबसे ज्यादा उथल-पुथल मचाती हैं — एक अधूरी इच्छाएँ और दूसरा
          अनजाना भय। मुकदमे का डर, बीमारी का डर, शत्रु का डर, कर्ज का डर और भविष्य का डर। सनातन परंपरा
          में ऐसे ही भय और अन्याय के नाश के लिए भगवान शिव का एक भयंकर परंतु परम कृपालु स्वरूप विराजमान
          है — <strong>काल भैरव</strong>। जिस दिन शिव के इस रौद्र-करुण रूप का प्राकट्य हुआ, उसी तिथि
          को <strong>काल भैरव जयंती</strong> अथवा भैरव अष्टमी के रूप में मनाया जाता है।
        </p>
        <p>
          लोक-विश्वास में काल भैरव जी काशी के कोतवाल अर्थात् नगर-रक्षक हैं। कोतवाल का काम केवल दंड देना
          नहीं, बल्कि निर्दोष की रक्षा करना है। इसीलिए भैरव जी की पूजा <em>भय से पलायन</em> के लिए नहीं,
          बल्कि <em>भय को जीतने के लिए</em> की जाती है। यह लेख केवल मान्यता का संग्रह नहीं है — इसमें
          शास्त्रों में वर्णित कथा, घर पर की जाने वाली सरल पूजा विधि, काला कुत्ता और रोटी की परंपरा का
          वास्तविक अर्थ तथा पाँच प्रामाणिक मंत्रों का जाप-क्रम विस्तार से दिया गया है।
        </p>
        <blockquote>
          "भैरव" का अर्थ है भयानक — परंतु जो भक्त भयभीत होकर उनके द्वार पर जाता है, वह भयमुक्त होकर लौटता है।
        </blockquote>
      </section>

      <section id="sec-2">
        <h2>2. कौन हैं काल भैरव? ब्रह्मा के पांचवें मुख की पौराणिक कथा</h2>
        <p>
          शिवमहापुराण और स्कंद पुराण की परंपरा के अनुसार, सृष्टि के आरंभ में जब ब्रह्मा जी ने जगत की
          रचना की, तो उनके भीतर अहंकार का बीज पनपा। उन्होंने घोषणा कर दी कि सृष्टि में उनसे श्रेष्ठ कोई
          नहीं। उस समय ब्रह्मा जी के पाँच मुख थे, जो चारों दिशाओं और ऊर्ध्व दिशा की ओर थे। इसी अहंकार का
          विच्छेद करने के लिए भगवान शिव का प्रचंड काल-रूप प्रकट हुआ।
        </p>
        <p>
          शिव के इस उग्र स्वरूप को ही <strong>काल भैरव</strong> कहा गया। भैरव जी ने अपने त्रिशूल से
          ब्रह्मा जी का पाँचवाँ, अर्थात् ऊर्ध्व दिशा की ओर झुका हुआ मुख पृथक कर दिया। इस प्रकार सृष्टि
          में अहंकार के पाँचवें स्तंभ का अंत हुआ और ब्रह्मा जी चार मुख वाले हो गए। परंतु ब्रह्म-हत्या के
          पाप ने भैरव जी को भी यातना दी। पाप के भार से घूमते हुए वे काशी (वाराणसी) पहुँचे, जहाँ उन्हें
          मुक्ति और शिव का आशीर्वाद मिला।
        </p>
        <h3>काशी के कोतवाल: रक्षा का वरदान</h3>
        <p>
          मान्यता है कि काशी में भगवान शिव ने भैरव जी को वरदान दिया कि यह नगरी तुम्हारी शरण में रहेगी
          और जो भक्त काशी आएगा, वह भैरव जी का दर्शन किए बिना अधूरा रहेगा। तभी से भैरव जी
          <strong>काशी के कोतवाल</strong> कहलाए। काशी विश्वनाथ मंदिर से केवल कुछ ही दूरी पर स्थित काल
          भैरव मंदिर आज भी इसी विश्वास का जीता-जागता प्रतीक है — कहा जाता है कि कोतवाल नगरी छोड़कर
          नहीं जाते, इसलिए यहाँ का दीपक भी कभी नहीं बुझता।
        </p>
        <p>
          भैरव जी का वाहन <strong>श्वान (कुत्ता)</strong> है। यह प्रतीक है — द्वार पर बैठा रक्षक।
          कुत्ता श्रवण-शक्ति, सजगता और निष्ठा का प्रतीक है; गुरु द्वारा दी गई शक्ति से भी भैरव सृष्टि
          के गुरु माने जाते हैं। इसी रहस्य से आगे काला कुत्ता और रोटी की परंपरा जुड़ी हुई है, जिसे आगे
          विस्तार से समझाया गया है।
        </p>
      </section>

      <section id="sec-3">
        <h2>3. काल भैरव जयंती: तिथि, मंदिर और अद्भुत मान्यताएँ</h2>
        <p>
          <strong>काल भैरव जयंती मार्गशीर्ष मास के कृष्ण पक्ष की अष्टमी तिथि</strong> को मनाई जाती है,
          जिसे भैरव अष्टमी भी कहा जाता है। इस वर्ष यह पावन तिथि <strong>2 दिसंबर 2026</strong> को पड़
          रही है। उत्तर भारत के कई क्षेत्रों में इसे कार्तिक कृष्ण अष्टमी से जोड़कर भी मनाया जाता है,
          इसलिए स्थानीय पंचांग की पुष्टि करना सर्वोत्तम है। हिंदू कैलेंडर के अनुसार अष्टमी, चतुर्दशी,
          रविवार और मंगलवार भैरव जी की उपासना के सर्वाधिक शुभ दिन माने जाते हैं।
        </p>
        <h3>प्रमुख काल भैरव धाम</h3>
        <p>
          <strong>काशी (वाराणसी) का काल भैरव मंदिर</strong> सबसे प्राचीन और प्रसिद्ध है — यहाँ भैरव जी
          स्वयं नगर की रक्षा करते हैं। इसके अतिरिक्त <strong>उज्जैन का काल भैरव मंदिर</strong> अपनी
          तांत्रिक परंपरा के लिए, तथा दिल्ली के कालकाजी मंदिर परिसर स्थित भैरव मंदिर भी विख्यात है।
          यहाँ सरसों का तेल और उड़द की दाल अर्पित करने की परंपरा है — यह प्रतीक है कि भक्त अपने मन के
          अंधकार (तम) को भगवान के प्रकाश में समर्पित कर देता है।
        </p>
        <p>
          लोक-मान्यता है कि भैरव जी शनि देव के भी अधिष्ठाता हैं; जो भक्त भैरव जी की शरण में आता है, उसके
          शनि-दोष की तीव्रता घटती है। शास्त्रीय दृष्टि से यह मान्यता यह संदेश देती है कि कर्म का भय केवल
          सत्य, संयम और दान से ही शांत होता है। इसीलिए भैरव जयंती पर केवल मंत्र नहीं, बल्कि दान और
          जीव-दया को भी प्रमुख स्थान दिया गया है।
        </p>
        <figure>
          <img src="{IMAGES[0][0]}" alt="{IMAGES[0][2]}" loading="lazy" width="1200" height="675"
               style="width:100%;height:auto;border-radius:14px;border:1px solid rgba(255,255,255,0.12);"
               onerror="this.onerror=null;this.src='{IMAGES[0][1]}';">
          <figcaption style="text-align:center;font-size:0.9rem;color:#94a3b8;margin-top:8px;">काल भैरव जयंती की रात: त्रिशूल, दीप और भक्तों की श्रद्धा</figcaption>
        </figure>
      </section>

      <section id="sec-4">
        <h2>4. घर पर पूजा विधि: सामग्री और 11 सरल चरण</h2>
        <p>
          भैरव जी की पूजा के लिए किसी विशेष तांत्रिक साधना की आवश्यकता नहीं। शुद्ध मन, स्वच्छ स्थान और
          श्रद्धा ही सबसे बड़ी सामग्री है। नीचे दी गई विधि सरल, सुरक्षित और गृहस्थ-अनुकूल है।
        </p>
        <h3>आवश्यक सामग्री</h3>
        <ul>
          <li>सरसों का तेल और काली/पीली रुई की बत्ती (दीपक के लिए)</li>
          <li>काली उड़द की दाल, काले तिल, गुड़, नारियल</li>
          <li>काली मिर्च, लौंग, पान के पत्ते, सुपारी</li>
          <li>चंदन, अक्षत (चावल), पीले या लाल फूल, फूलों की माला</li>
          <li>गंगाजल या शुद्ध जल, घंटी, धूप, काले वस्त्र या आसन</li>
          <li>प्रसाद के लिए गुड़-चना, मिठाई अथवा उड़द की पूरी</li>
        </ul>
        <h3>11 चरणों में पूजा विधि</h3>
        <ol>
          <li><b>स्नान और संकल्प:</b> सुबह स्नान करके स्वच्छ वस्त्र पहनें और मन में संकल्प करें कि पूजा भय-नाश एवं परिवार की रक्षा के लिए की जा रही है।</li>
          <li><b>स्थान की शुद्धि:</b> पूजा स्थल को गंगाजल से शुद्ध करें। भैरव जी की प्रतिमा या चित्र दक्षिण-पश्चिम दिशा की ओर मुख करके स्थापित करें।</li>
          <li><b>आसन और दीप:</b> काले आसन पर बैठें और सरसों के तेल का दीपक जलाएँ। भैरव जी को सरसों का तेल अत्यंत प्रिय माना गया है।</li>
          <li><b>अभिषेक:</b> पहले गंगाजल से, फिर सरसों के तेल से भैरव जी का अभिषेक करें।</li>
          <li><b>तिलक और अक्षत:</b> चंदन का तिलक करें और अक्षत अर्पित करें।</li>
          <li><b>पुष्प अर्पण:</b> पीले या लाल पुष्प तथा माला अर्पित करें।</li>
          <li><b>नैवेद्य:</b> गुड़, काली उड़द, काली मिर्च-लौंग, नारियल और जल अर्पित करें।</li>
          <li><b>धूप-दीप और घंटी:</b> धूप जलाएँ, घंटी बजाएँ और भैरव जी का ध्यान करें।</li>
          <li><b>मंत्र जाप:</b> नीचे दिए किसी एक मंत्र का 108 बार जाप करें। माला रुद्राक्ष या कमलगट्टे की रखें।</li>
          <li><b>जीव-भोजन:</b> पूजा के बाद कुत्ते, गाय, कौए अथवा किसी भूखे जीव को रोटी या भोजन अर्पित करें।</li>
          <li><b>आरती और प्रसाद:</b> आरती करें, क्षमा प्रार्थना करें और प्रसाद बाँटें। जरूरतमंद को अन्न अवश्य दें।</li>
        </ol>
        <p style="background:rgba(245,197,66,0.08);border-left:4px solid #f5c542;padding:14px 16px;border-radius:8px;">
          <b>ध्यान दें:</b> कुछ मंदिरों में भैरव जी को मदिरा अर्पित करने की परंपरा है, परंतु घर पर यह
          आवश्यक नहीं और गृहस्थ के लिए उचित भी नहीं। गुड़, उड़द, नारियल और सरसों का तेल ही पूर्ण भोग हैं।
        </p>
        <figure>
          <img src="{IMAGES[1][0]}" alt="{IMAGES[1][2]}" loading="lazy" width="1200" height="675"
               style="width:100%;height:auto;border-radius:14px;border:1px solid rgba(255,255,255,0.12);"
               onerror="this.onerror=null;this.src='{IMAGES[1][1]}';">
          <figcaption style="text-align:center;font-size:0.9rem;color:#94a3b8;margin-top:8px;">सरसों के तेल का दीप: भैरव जी के प्रति भक्ति का सबसे सरल अर्पण</figcaption>
        </figure>
      </section>

      <section id="sec-5">
        <h2>5. काल भैरव के 5 शक्तिशाली मंत्र और जाप विधि</h2>
        <p>
          मंत्र जाप में संख्या से अधिक महत्व <strong>शुद्ध उच्चारण, भाव और नियमितता</strong> का है।
          नीचे पाँच प्रसिद्ध मंत्र दिए गए हैं — इनमें से किसी एक को चुनकर नियमित जाप करें।
        </p>
        <div class="shlok-card">
          <div class="shlok-sanskrit">ॐ कालभैरवाय नमः</div>
          <div class="shlok-hindi">सबसे सरल मूल मंत्र — भैरव जी के नाम का स्मरण। 108 बार प्रतिदिन जपें।</div>
        </div>
        <table class="kv-table">
          <tr><th>मंत्र</th><th>मुख्य लाभ</th><th>जाप संख्या</th></tr>
          <tr><td>ॐ क्रीं कालभैरवाय नमः</td><td>बाधा एवं अड़चन का नाश</td><td>108</td></tr>
          <tr><td>ॐ भ्रां भ्रीं भ्रौं सः भैरवाय नमः</td><td>भय, नकारात्मक ऊर्जा और शत्रु-भय से रक्षा</td><td>108</td></tr>
          <tr><td>ॐ ह्रीं बटुकाय आपदुद्धारणाय कुरु कुरु बटुकाय ह्रीं</td><td>संकट एवं आपत्ति में तत्काल सहायता</td><td>108</td></tr>
          <tr><td>ॐ कालभैरवाय विद्महे, महाकालाय धीमहि, तन्नो भैरवः प्रचोदयात्</td><td>काल भैरव गायत्री — ज्ञान और रक्षा</td><td>11 या 108</td></tr>
        </table>
        <h3>जाप के 6 नियम</h3>
        <ul>
          <li>स्नान करके स्वच्छ वस्त्र में बैठें; व्यस्त दिन में कम से कम 27 बार अवश्य करें।</li>
          <li>मुख पूर्व अथवा उत्तर दिशा की ओर रखें।</li>
          <li>रुद्राक्ष अथवा कमलगट्टे की माला का उपयोग करें; माला अंगूठे से गिनें।</li>
          <li>जाप का आधा भाग ध्यान में रहे — भैरव जी की शांत, रक्षक मूर्ति की कल्पना करें।</li>
          <li>मंत्र का उद्देश्य केवल रक्षा, शांति और कल्याण रखें — किसी को हानि पहुँचाने का संकल्प न लें।</li>
          <li>भैरव अष्टमी, चतुर्दशी, रविवार और मंगलवार का जाप सर्वाधिक फलदायी माना जाता है।</li>
        </ul>
      </section>

      <section id="sec-6">
        <h2>6. काला कुत्ता और रोटी की मान्यता: सच क्या है?</h2>
        <p>
          भैरव जयंती पर सबसे अधिक पूछा जाने वाला प्रश्न यही है — "काले कुत्ते को रोटी क्यों दी जाती है?"
          शास्त्रों में भगवान भैरव का वाहन श्वान है, जो उनका द्वारपाल और सेवक माना जाता है। उत्तर भारत में
          यह लोक-विश्वास है कि जो कुत्ता या श्वान आपके दरवाजे पर आए और आप उसे भोजन दें, तो वह भैरव जी का
          संदेशवाहक अथवा भैरव जी स्वयं ही आपके द्वार पर पधारा है।
        </p>
        <p>
          इस परंपरा का <strong>पहला अर्थ</strong> है — भैरव जी को भोग अर्पित करना, क्योंकि वे श्वान के रूप
          में प्रकट होकर भक्त की परीक्षा और रक्षा दोनों करते हैं। इसका <strong>दूसरा और अधिक व्यावहारिक
          अर्थ</strong> है — जीव-दया। जो व्यक्ति बिना स्वार्थ भोजन देता है, उसके भीतर का अहंकार घटता है और
          दया-धर्म का पालन होता है। इसीलिए शास्त्रों में जीवों को अन्न देना सबसे सरल दान कहा गया है।
        </p>
        <h3>सही तरीका क्या है?</h3>
        <ul>
          <li>ताजी रोटी (घर के भोजन से पहले) को कुत्ते या किसी भूखे जीव के सामने स्वच्छ स्थान पर रखें।</li>
          <li>रोटी कभी पैरों से न दबाएँ, न किसी को हिट करके डराएँ, न कुत्ते को कष्ट पहुँचाएँ।</li>
          <li>रोटी देते समय मन में "ॐ कालभैरवाय नमः" का 3 बार स्मरण करें — यह भोग और प्रार्थना दोनों है।</li>
          <li>काले कुत्ते का रंग मात्र एक वर्ण है; इसका यह अर्थ कभी न निकालें कि कुत्ता अशुभ है — परंपरा में वह शुभ द्वारपाल है।</li>
        </ul>
        <p>
          यदि घर के पास कुत्ता न हो तो चींटियों, पक्षियों, गौशाला अथवा किसी जरूरतमंद को भोजन दें। भाव ही
          मुख्य है, व्यक्ति नहीं। परंपरा को अंधविश्वास से अलग रखें — भैरव उपासना का सार केवल यह है कि
          "भय के बदले भरोसा, हिंसा के बदले दया"।
        </p>
        <figure>
          <img src="{IMAGES[2][0]}" alt="{IMAGES[2][2]}" loading="lazy" width="1200" height="675"
               style="width:100%;height:auto;border-radius:14px;border:1px solid rgba(255,255,255,0.12);"
               onerror="this.onerror=null;this.src='{IMAGES[2][1]}';">
          <figcaption style="text-align:center;font-size:0.9rem;color:#94a3b8;margin-top:8px;">श्वान — भैरव जी का वाहन, रक्षा और निष्ठा का प्रतीक</figcaption>
        </figure>
      </section>

      <section id="sec-7">
        <h2>7. क्या करें और क्या न करें + शनि-शत्रु-भय के 5 उपाय</h2>
        <h3>क्या करें</h3>
        <ul>
          <li>पूजा से पहले स्नान करें, पूजा स्थल को स्वच्छ रखें और प्रसाद अवश्य ग्रहण करें।</li>
          <li>सरसों का तेल, काले तिल और उड़द का दान करें।</li>
          <li>जरूरतमंद को भोजन दें और किसी एक जीव को रोटी अवश्य अर्पित करें।</li>
          <li>क्रोध पर नियंत्रण रखें — भैरव जी का प्रिय गुण संयम है, क्रोध नहीं।</li>
        </ul>
        <h3>क्या न करें</h3>
        <ul>
          <li>मांस-मदिरा का सेवन न करें और पूजा में अपवित्रता न रखें।</li>
          <li>किसी को डराकर, धमकाकर अथवा हानि पहुँचाने के संकल्प के साथ तांत्रिक प्रयोग न करें।</li>
          <li>कुत्ते या किसी जीव को न मारें, न पीटें, न रोटी फेंकें।</li>
          <li>ऋण या विवाद के अपराध को पूजा से छिपाने की कोशिश न करें — सत्य बोलना ही सबसे बड़ा उपाय है।</li>
        </ul>
        <h3>5 सरल उपाय</h3>
        <ol>
          <li><b>शनि-दोष शांति:</b> शनिवार को सरसों के तेल का दीपक जलाकर 'ॐ कालभैरवाय नमः' का 108 बार जाप करें और काले तिल-उड़द का दान करें।</li>
          <li><b>शत्रु-भय:</b> भैरव जयंती पर 8 काली मिर्च और 8 लौंग नारियल के साथ भैरव जी को अर्पित करें, फिर वही जल में प्रवाहित कर दें।</li>
          <li><b>नकारात्मक ऊर्जा:</b> घर के मुख्य द्वार पर सरसों के तेल का दीपक जलाएँ और 21 दिन तक भैरव नाम का स्मरण करें।</li>
          <li><b>नजर-दोष:</b> मंगलवार को काले तिल और सरसों के तेल का दीपक जलाएँ, 'ॐ भ्रां भ्रीं भ्रौं सः भैरवाय नमः' 108 बार जपें।</li>
          <li><b>आर्थिक तंगी:</b> भैरव चालीसा या भैरव अष्टक का पाठ करें और किसी भूखे व्यक्ति या जीव को भोजन दें।</li>
        </ol>
      </section>

      <section id="sec-8">
        <h2>8. अक्सर पूछे जाने वाले प्रश्न (FAQ)</h2>
"""

for i, (q, a) in enumerate(FAQ, 1):
    article += f"""        <div class="faq-item">
          <div class="faq-q">Q{i}: {q}</div>
          <div class="faq-a">{a}</div>
        </div>
"""

article += f"""      </section>

      <section id="sec-9">
        <h2>9. निष्कर्ष: भय से भरोसे की यात्रा</h2>
        <p>
          भैरव जी की कथा हमें यह सिखाती है कि अहंकार का पाँचवाँ मुख कभी नहीं टिकता — वह अंततः टूटता है।
          जो व्यक्ति अपने भीतर के अहंकार को शिव-तत्व के समक्ष झुका देता है, उसका भय स्वयं शांत हो जाता है।
          काल भैरव केवल दंड देने वाले देवता नहीं, बल्कि द्वार पर खड़े रक्षक हैं। उनका दरवाजा इतना विशाल है
          कि कोई भी भक्त खाली हाथ नहीं लौटता।
        </p>
        <p>
          आज, इस काल भैरव जयंती पर एक दीपक जलाइए, 'ॐ कालभैरवाय नमः' का 108 बार जाप कीजिए और अपने भीतर
          पल रहे एक भय को सच्चाई की रोशनी में रखिए। साथ में यह संकल्प लीजिए कि घर का पहला रोटी का टुकड़ा
          उस जीव को मिलेगा, जो हमारी रक्षा बिना कुछ माँगे करता है। मंत्र को बार-बार पढ़ें, परिवार के साथ
          इस जयंती को मनाएँ और भैरव जी का आशीर्वाद प्राप्त करें।
        </p>
        <p style="text-align:center;font-size:1.3rem;font-weight:700;color:#ff9933;margin-top:2rem;">
          ॐ कालभैरवाय नमः ॐ कालभैरवाय नमः ॐ कालभैरवाय नमः
        </p>
      </section>

      <div class="share-bar">
        <span style="font-weight:700;color:#f1f5f9;font-size:0.95rem;">📲 यह पावन ज्ञान अपनों के साथ साझा करें:</span>
        <a href="https://api.whatsapp.com/send?text={TITLE}%20{URL}" target="_blank" rel="noopener" class="share-btn share-wa">WhatsApp</a>
        <a href="https://www.facebook.com/sharer/sharer.php?u={URL}" target="_blank" rel="noopener" class="share-btn share-fb">Facebook</a>
        <a href="https://t.me/share/url?url={URL}&text={TITLE}" target="_blank" rel="noopener" class="share-btn share-tg">Telegram</a>
      </div>

      <div class="affiliate-disclosure" style="margin:24px 0;padding:12px 16px;border:1px solid rgba(245,197,66,0.25);border-radius:12px;color:var(--text-muted);font-size:0.95rem;">Disclosure: As an Amazon Associate, krishnavibez.in earns from qualifying purchases. (Affiliate links)</div>

      <div class="amazon-affiliate-cta" style="margin:28px 0;padding:20px 22px;border:1px solid rgba(245,197,66,0.35);border-radius:14px;background:linear-gradient(145deg,rgba(245,197,66,0.10),rgba(255,153,0,0.06));text-align:center;">
        <p style="margin:0 0 12px;font-size:1.05rem;color:#FFD966;font-weight:700;">🛒 भैरव जी की कथा, मंत्र संग्रह और शिव-पुराण की पुस्तकें Amazon पर देखें</p>
        <a href="https://www.amazon.in/s?k=Kal+Bhairav+Jayanti+Shiv+Purana+Hindi+Book&tag=krishnavibezweb-21" target="_blank" rel="noopener sponsored nofollow" style="display:inline-block;padding:12px 22px;border-radius:10px;background:#FF9900;color:#111 !important;font-weight:800;text-decoration:none !important;">Amazon पर पुस्तकें देखें</a>
        <p style="margin:10px 0 0;font-size:0.82rem;color:#b9b9b9;">Affiliate link — खरीदारी पर krishnavibez.in को बिना अतिरिक्त शुल्क कमीशन मिल सकता है।</p>
      </div>

      <p style="margin-top:26px;font-size:0.98rem;color:#c9d1d9;">
        <b>यह भी पढ़ें:</b>
        <a href="/articles/margashirsha-maah-krishna-vishesh-kripa-5-niyam">मार्गशीर्ष माह में श्रीकृष्ण की विशेष कृपा: 5 नियम</a> ·
        <a href="/articles/kathin-samay-me-ishwar-par-bharosa-kaise-banaye-rakhe">कठिन समय में ईश्वर पर भरोसा कैसे रखें</a> ·
        <a href="/articles/margasheersha-shukla-ekadashi-mokshada-gita-jayanti-vrat">मोक्षदा एकादशी व्रत विधि</a> ·
        <a href="/articles/krodh-se-bhram-aur-buddhi-vinash-gita-shlok-meaning">क्रोध से बुद्धि नाश: गीता का समाधान</a> ·
        <a href="/articles/man-ki-ashanti-aur-dhyan-ka-sambandh-gita-ke-anusar">मन की अशांति और ध्यान का संबंध</a>
      </p>
    </article>

    <div class="back-home">
      <a href="https://krishnavibez.in/articles">← सभी विशेष आध्यात्मिक लेख पढ़ें</a>
    </div>
  </div>

  <script>window.ezstandalone=window.ezstandalone||{{}};ezstandalone.cmd=ezstandalone.cmd||[];ezstandalone.cmd.push(function(){{var ids=[118,111,112,113,114,115,116,117];var present=ids.filter(function(id){{return document.getElementById('ezoic-pub-ad-placeholder-'+id);}});if(present.length) ezstandalone.showAds.apply(ezstandalone,present);}});</script>
</body>
</html>
"""

faq_json = [{"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]
ld = {
    "@context": "https://schema.org",
    "@graph": [
        {
            "@type": "Article",
            "@id": URL + "#article",
            "isPartOf": {"@type": "WebSite", "@id": "https://krishnavibez.in/#website",
                         "url": "https://krishnavibez.in/", "name": "Krishna Vibez",
                         "description": "श्री कृष्ण सुविचार, भगवद्गीता सार, 4K HD वॉलपेपर & स्टेटस"},
            "headline": TITLE, "description": META, "image": HERO_CB,
            "datePublished": NOW_ISO, "dateModified": NOW_ISO, "inLanguage": "hi-IN",
            "mainEntityOfPage": URL,
            "author": {"@type": "Person", "name": "परेश पडसाला (Krishna Vibez)", "url": "https://krishnavibez.in/about"},
            "publisher": {"@type": "Organization", "name": "Krishna Vibez",
                          "logo": {"@type": "ImageObject", "url": "https://krishnavibez.in/favicon-192.png"}},
        },
        {"@type": "FAQPage", "@id": URL + "#faq", "mainEntity": faq_json},
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "होम", "item": "https://krishnavibez.in/"},
                {"@type": "ListItem", "position": 2, "name": "आर्टिकल्स", "item": "https://krishnavibez.in/articles"},
                {"@type": "ListItem", "position": 3, "name": TITLE, "item": URL},
            ],
        },
    ],
}

head = f"""<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{TITLE} — Krishna Vibez</title>
  <meta name="description" content="{META}">
  <meta name="keywords" content="{KEYWORDS}">
  <meta name="author" content="परेश पडसाला (Krishna Vibez)">
  <link rel="canonical" href="{URL}">

  <meta property="og:site_name" content="Krishna Vibez">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{URL}">
  <meta property="og:title" content="{TITLE}">
  <meta property="og:description" content="{META}">
  <meta property="og:image" content="{HERO_CB}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="675">
  <meta property="og:locale" content="hi_IN">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{TITLE}">
  <meta name="twitter:description" content="{META}">
  <meta name="twitter:image" content="{HERO_CB}">

  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="googlebot" content="index, follow, max-image-preview:large">

  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
  <link rel="apple-touch-icon" href="/favicon-192.png">

  <meta name="google-adsense-account" content="ca-pub-4064462736581300">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4064462736581300" crossorigin="anonymous"></script>

  <script async src="https://www.googletagmanager.com/gtag/js?id=G-M7W6128K1Z"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-M7W6128K1Z');
  </script>

  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
  </script>

"""

body_open = """<body>

  <div class="ezoic-ad-wrap" style="margin:16px auto;max-width:1200px;text-align:center;"><div id="ezoic-pub-ad-placeholder-118"></div></div>

  <div class="article-wrap">
"""

final = head + HEAD_CSS + body_open + article

out = os.path.join(ART, SLUG + ".html")
with open(out, "w", encoding="utf-8") as f:
    f.write(final)

# word count of visible article content
plain = re.sub(r"<[^>]+>", " ", article)
words = len(re.findall(r"[\u0900-\u097F\w]+", plain))
print("written:", out)
print("article words:", words)
print("bytes:", os.path.getsize(out))
