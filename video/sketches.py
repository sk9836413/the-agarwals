"""Comedy Short scripts -> video/specs/<slug>.json (built by make_launch.py).

Each line: (who, shot, sfx, hindi_for_tts, roman_caption). shot "" means the speaker's close-up.
Run: python video/sketches.py   (rewrites the spec files listed here)
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = {  # name: (voice, rate, pitch)
    "seth": ("hi-IN-MadhurNeural", "+0%", "-8Hz"), "rajat": ("hi-IN-MadhurNeural", "+16%", "+6Hz"),
    "munim": ("hi-IN-MadhurNeural", "-10%", "-16Hz"), "bablu": ("hi-IN-MadhurNeural", "+20%", "+22Hz"),
    "pinky": ("hi-IN-SwaraNeural", "+16%", "+10Hz"), "chinki": ("hi-IN-SwaraNeural", "+14%", "+18Hz"),
    "golu": ("hi-IN-SwaraNeural", "+22%", "+38Hz"), "kamla": ("hi-IN-SwaraNeural", "+4%", "-4Hz"),
    "amma": ("hi-IN-SwaraNeural", "-8%", "-12Hz"), "fufa": ("hi-IN-MadhurNeural", "-4%", "-14Hz"),
    "damad": ("hi-IN-MadhurNeural", "+6%", "+2Hz"), "chacha": ("hi-IN-MadhurNeural", "+12%", "-2Hz"),
    "mausi": ("hi-IN-SwaraNeural", "+10%", "+2Hz"),
}
C = {  # name: (display name, role line, image)
    "seth": ("Seth ji", "Ghar ke mukhiya", "seth-ji"), "kamla": ("Kamla Devi", "Ghar ki finance minister", "kamla-devi"),
    "rajat": ("Rajat", "Bada beta | MBA", "rajat"), "pinky": ("Pinky", "Badi bahu | Reel queen", "pinky"),
    "golu": ("Golu", "Chhota beta | Calculator se tez", "golu"), "chinki": ("Chinki", "Beti | CA ki taiyari", "chinki"),
    "amma": ("Amma ji", "Ghar ki asli boss", "amma-ji"), "munim": ("Munim ji", "35 saal se bahi-khata", "munim-ji"),
    "bablu": ("Bablu", "Dukaan ka helper | Filmy", "bablu"), "fufa": ("Fufa ji", "Hamesha naraz", "fufa-ji"),
    "damad": ("Damad ji", "Sabse VIP mehmaan", "damad-ankit"), "chacha": ("Chacha ji", "Share market 'expert'", "chacha-ji"),
    "mausi": ("Mausi ji", "Rishte wali mausi", "mausi-ji"),
}
TAGS = ["the agarwals", "agarwal family comedy", "marwari family", "joint family comedy", "hindi animated comedy",
        "hinglish shorts", "seth ji"]
HASH = "#TheAgarwals #FamilyComedy #HindiComedy #Shorts #JointFamily"

S = [
 dict(slug="04-golu-byaaj", badge="GOLU KA BYAAJ", kind="seekh",
  title="Golu ne Papa se 10 saal ki pocket money maang li 😂 | The Agarwals #Shorts",
  desc="Seth ji ne Golu ko byaaj ka funda samjhaya... aur Golu ne usi funda se Papa ko ghuma diya! 😂\nSeekh: paisa jaldi bachana shuru karo, byaaj pe byaaj milta hai (compounding).",
  tags=["golu", "pocket money", "compound interest hindi", "paise ki seekh", "byaaj"],
  lines=[
  ("golu", "", "", "पापा, मेरी पॉकेट मनी बढ़ाओ! सौ रुपये बहुत कम हैं।", "Papa, meri pocket money badhao! Sau rupaye bahut kam hain."),
  ("seth", "", "", "बेटा, सौ रुपये खर्च मत कर। बैंक में रख, ब्याज मिलेगा।", "Beta, sau rupaye kharch mat kar. Bank mein rakh, byaaj milega."),
  ("golu", "", "", "एक मिनट, हिसाब लगाता हूँ... कितना ब्याज?", "Ek minute, hisaab lagata hoon... kitna byaaj?"),
  ("seth", "", "", "सात परसेंट साल का। दस साल में लगभग दोगुना!", "7% saal ka. Das saal mein lagbhag doguna!"),
  ("golu", "", "", "दस साल? तब तक तो मैं कॉलेज में होऊँगा!", "Das saal? Tab tak to main college mein hounga!"),
  ("seth", "", "rim", "हाँ, और तब तू मुझसे पैसे नहीं माँगेगा।", "Haan, aur tab tu mujhse paise nahi maangega."),
  ("golu", "", "", "ठीक है पापा। तो दस साल की पॉकेट मनी अभी दे दो, मैं बैंक में रख दूँगा!", "Theek hai Papa. To das saal ki pocket money abhi de do, main bank mein rakh dunga!"),
  ("munim", "", "rim", "सेठ जी... लड़का आपसे आगे निकल गया।", "Seth ji... ladka aapse aage nikal gaya."),
  ("seth", "wide", "", "सीख: पैसा जल्दी बचाना शुरू करो। ब्याज पर भी ब्याज मिलता है!", "SEEKH: Paisa jaldi bachana shuru karo. Byaaj pe bhi byaaj milta hai!"),
 ]),
 dict(slug="05-fufa-samosa", badge="FUFA JI KA SAMOSA", kind="masti",
  title="Aakhri samosa Damad ji kha gaye... Fufa ji naraz 😂 | The Agarwals #Shorts",
  desc="Har parivaar mein ek Fufa ji hote hain. Hamare wale ko samosa aadha mila! 😂\nTag karo apne Fufa ji ko.",
  tags=["fufa ji", "fufa ji naraz", "damad ji", "samosa", "shaadi comedy"],
  lines=[
  ("kamla", "", "", "फूफा जी आ गए! सब तैयार हो जाओ!", "Fufa ji aa gaye! Sab taiyaar ho jao!"),
  ("fufa", "", "", "राम राम। हम तो बस ऐसे ही आ गए...", "Ram Ram. Hum to bas aise hi aa gaye..."),
  ("seth", "", "", "अरे फूफा जी, बैठिए! बहू, फूफा जी के लिए समोसा लाओ!", "Arre Fufa ji, baithiye! Bahu, Fufa ji ke liye samosa lao!"),
  ("pinky", "", "", "जी पापा जी! पर आखिरी समोसा तो जमाई जी ने खा लिया।", "Ji Papa ji! Par aakhri samosa to Damad ji ne kha liya."),
  ("fufa", "", "", "देखा! जमाई जी को समोसा, और फूफा को सिर्फ नमस्ते!", "Dekha! Damad ji ko samosa, aur Fufa ko sirf namaste!"),
  ("damad", "", "", "फूफा जी, आधा आपके लिए बचा रखा है!", "Fufa ji, aadha aapke liye bacha rakha hai!"),
  ("fufa", "", "rim", "आधा? मैं फूफा हूँ, आधा फूफा नहीं!", "AADHA? Main Fufa hoon, aadha Fufa nahi!"),
  ("amma", "", "", "अरे लड्डू खाओ फूफा जी। पूरा लड्डू!", "Arre laddoo khao Fufa ji. Poora laddoo!"),
  ("fufa", "", "rim", "...ठीक है। पर दो।", "...Theek hai. Par DO."),
  ("seth", "wide", "", "फूफा जी नाराज़ हों, तो लड्डू तैयार रखो!", "Fufa ji naraz hon, to laddoo taiyaar rakho!"),
 ]),
 dict(slug="06-chacha-share-tip", badge="CHACHA JI KI TIP", kind="seekh",
  title="Chacha ji ki share tip: 'ek mahine mein paisa double' 😂 | The Agarwals #Shorts",
  desc="Chacha ji ke WhatsApp group ka admin kaun hai? Kisi ko nahi pata. Par uski DP mein Lamborghini hai! 😂\nSeekh: jo company samajh na aaye, usme paisa mat daalo. 'Paisa double' suno, to phone rakh do.\n(Ye comedy hai, investment advice nahi.)",
  tags=["chacha ji", "share market comedy", "stock tips scam", "paise ki seekh", "whatsapp tips"],
  lines=[
  ("chacha", "", "", "भाई साहब! इस बार पक्का मल्टीबैगर है! एक महीने में पैसा डबल!", "Bhai sahab! Is baar pakka multibagger hai! Ek mahine mein paisa double!"),
  ("seth", "", "", "कौन सी कंपनी है? क्या बनाती है?", "Kaunsi company hai? Kya banati hai?"),
  ("chacha", "", "", "वो तो पता नहीं... पर व्हाट्सऐप ग्रुप में सब ले रहे हैं!", "Wo to pata nahi... par WhatsApp group mein sab le rahe hain!"),
  ("rajat", "", "", "चाचा जी, उस ग्रुप का एडमिन कौन है?", "Chacha ji, us group ka admin kaun hai?"),
  ("chacha", "", "rim", "पता नहीं, पर उसकी डीपी में लैम्बोर्गिनी है!", "Pata nahi, par uski DP mein Lamborghini hai!"),
  ("munim", "", "rim", "सेठ जी, पिछली बार चाचा जी की टिप को बही-खाते में लिखा था... शिक्षा खर्च।", "Seth ji, pichhli baar Chacha ji ki tip ko khaate mein likha tha... SHIKSHA KHARCH."),
  ("seth", "wide", "", "सीख: जो कंपनी समझ ना आए, उसमें पैसा मत डालो। और 'पैसा डबल' सुनो, तो फोन रख दो!", "SEEKH: Jo company samajh na aaye, usme paisa mat daalo. 'Paisa double' suno, to phone rakh do!"),
 ]),
 dict(slug="07-pinky-reel", badge="PINKY KI REEL", kind="masti",
  title="Bahu ki reel pe 300 views, Amma ji ki pe 10 lakh 😂 | The Agarwals #Shorts",
  desc="Pinky ne perfect dal-baati reel banayi... par viral ho gayi Amma ji! 😂",
  tags=["pinky", "amma ji", "reel comedy", "dal baati", "saas bahu comedy"],
  lines=[
  ("pinky", "", "", "हाय गाइज़! आज मैं बनाऊँगी परफ़ेक्ट दाल-बाटी की रील!", "Hi guys! Aaj main banaungi PERFECT dal-baati ki reel!"),
  ("amma", "", "", "बहू, बाटी में घी कम है।", "Bahu, baati mein ghee kam hai."),
  ("pinky", "", "", "अम्मा जी, कैमरा चल रहा है! प्लीज़ फ़्रेम से बाहर!", "Amma ji, camera chal raha hai! Please frame se bahar!"),
  ("amma", "", "", "मैं तो बस घी डालने आई थी, बेटा।", "Main to bas ghee daalne aayi thi, beta."),
  ("pinky", "", "", "गाइज़... मेरी रील पे सिर्फ तीन सौ व्यूज़...", "Guys... meri reel pe sirf 300 views..."),
  ("golu", "", "", "भाभी! अम्मा जी वाला हिस्सा किसी ने अलग से डाल दिया। दस लाख व्यूज़!", "Bhabhi! Amma ji wala hissa kisi ne alag se daal diya. 10 LAAKH views!"),
  ("pinky", "", "rim", "क्या?!", "KYAAA?!"),
  ("amma", "", "rim", "बेटा, घी कम हो तो बाटी नहीं चलती... और रील भी नहीं।", "Beta, ghee kam ho to baati nahi chalti... aur reel bhi nahi."),
  ("pinky", "wide", "", "अम्मा जी, कल से आप मेरी रील में। और घी भी आप ही डालेंगी!", "Amma ji, kal se aap meri reel mein. Aur ghee bhi aap hi daalengi!"),
 ]),
 dict(slug="08-munim-upi", badge="MUNIM JI KA UPI", kind="seekh",
  title="Munim ji ne UPI se paise galat Ramesh ko bhej diye 😂 | The Agarwals #Shorts",
  desc="35 saal bahi-khata, par UPI ne Munim ji ko hila diya! 😂\nSeekh: paise bhejne se pehle naam aur number dono milao. Koi 'galti se bhej diya, wapas karo' bole, to pehle apne bank app mein check karo.",
  tags=["munim ji", "upi comedy", "upi fraud awareness", "paise ki seekh", "wrong upi transfer"],
  lines=[
  ("munim", "", "", "सेठ जी, यूपीआई से पाँच सौ भेजे थे... गलत आदमी को चले गए।", "Seth ji, UPI se 500 bheje the... galat aadmi ko chale gaye."),
  ("seth", "", "", "मुनीम जी! नाम नहीं देखा?", "Munim ji! Naam nahi dekha?"),
  ("munim", "", "", "देखा था सेठ जी। लिखा था रमेश। अपने सप्लायर भी तो रमेश हैं।", "Dekha tha Seth ji. Likha tha Ramesh. Apne supplier bhi to Ramesh hain."),
  ("golu", "", "rim", "मुनीम जी, इस देश में लाखों रमेश हैं!", "Munim ji, is desh mein laakhon Ramesh hain!"),
  ("rajat", "", "", "मुनीम जी, पहले एक रुपया भेजकर चेक करो, फिर पूरी रकम।", "Munim ji, pehle 1 rupaya bhej ke check karo, phir poori rakam."),
  ("munim", "", "rim", "एक रुपया भी भेज दिया... वो भी उसी रमेश को गया।", "1 rupaya bhi bhej diya... wo bhi usi Ramesh ko gaya."),
  ("seth", "wide", "", "सीख: पैसे भेजने से पहले नाम और नंबर दोनों मिलाओ। कोई 'गलती से भेज दिया' बोले, तो पहले अपना बैंक ऐप देखो!", "SEEKH: Bhejne se pehle naam aur number dono milao. Koi 'galti se bhej diya' bole, to pehle apna bank app dekho!"),
 ]),
 dict(slug="09-mausi-rishta", badge="MAUSI JI KA RISHTA", kind="masti",
  title="Mausi ji rishta laayi, CA beti ne audit kar diya 😂 | The Agarwals #Shorts",
  desc="Ladka engineer, apna ghar, apni gaadi... par Chinki ko chahiye balance sheet! 😂",
  tags=["mausi ji", "rishta comedy", "chinki", "ca student", "shaadi comedy"],
  lines=[
  ("mausi", "", "", "चिंकी के लिए रिश्ता लाई हूँ! लड़का इंजीनियर, अपना घर, अपनी गाड़ी!", "Chinki ke liye rishta laayi hoon! Ladka engineer, apna ghar, apni gaadi!"),
  ("chinki", "", "", "मौसी, गाड़ी लोन पे है या कैश में?", "Mausi, gaadi loan pe hai ya cash mein?"),
  ("mausi", "", "", "ऐं? ...लोन पे।", "Ain? ...Loan pe."),
  ("chinki", "", "", "और घर की ईएमआई कितनी है? पिछले तीन साल का इनकम टैक्स रिटर्न लेकर आना!", "Aur ghar ki EMI kitni hai? Pichhle 3 saal ka ITR lekar aana!"),
  ("mausi", "", "rim", "ये रिश्ता है या ऑडिट?", "Ye rishta hai ya AUDIT?"),
  ("kamla", "", "", "सीए बनने वाली है, बैलेंस शीट तो देखेगी ही!", "CA banne wali hai, balance sheet to dekhegi hi!"),
  ("chinki", "", "", "और वेरिफ़िकेशन के लिए मुनीम जी आएँगे।", "Aur verification ke liye Munim ji aayenge."),
  ("munim", "", "rim", "पेन तैयार है, बिटिया।", "Pen taiyaar hai, bitiya."),
  ("seth", "wide", "", "बेटी समझदार हो, तो रिश्ता भी पक्का और हिसाब भी!", "Beti samajhdaar ho, to rishta bhi pakka aur hisaab bhi!"),
 ]),
 dict(slug="10-kamla-dabba", badge="AATE KA DABBA", kind="seekh",
  title="Aate ke dabbe mein 2000 rupaye kiske hain? 😂 | The Agarwals #Shorts",
  desc="Seth ji ko aate ke dabbe mein Kamla Devi ka 'emergency fund' mil gaya! 😂\nSeekh: kam se kam 6 mahine ka kharcha alag rakho. Kahan rakhna hai... wo Kamla Devi se poochho.",
  tags=["kamla devi", "emergency fund hindi", "paise ki seekh", "mummy savings", "aate ka dabba"],
  lines=[
  ("seth", "", "", "कमला! आटे के डिब्बे में ये दो हज़ार रुपये किसके हैं?", "Kamla! Aate ke dabbe mein ye 2000 rupaye kiske hain?"),
  ("kamla", "", "", "रखो वापस! वो मेरा इमरजेंसी फ़ंड है।", "Rakho wapas! Wo mera EMERGENCY FUND hai."),
  ("seth", "", "", "इमरजेंसी फ़ंड? आटे में?", "Emergency fund? AATE mein?"),
  ("kamla", "", "", "पिछली बार दुकान का पेमेंट अटका था, तब किसने बचाया था?", "Pichhli baar dukaan ka payment atka tha, tab kisne bachaya tha?"),
  ("seth", "", "rim", "...आटे के डिब्बे ने।", "...Aate ke dabbe ne."),
  ("chinki", "", "", "मम्मी सही हैं पापा। छह महीने का खर्चा अलग रखना चाहिए। बस आटे में नहीं, बैंक में!", "Mummy sahi hain Papa. 6 mahine ka kharcha alag rakhna chahiye. Bas aate mein nahi, bank mein!"),
  ("kamla", "", "rim", "बैंक में रखूँगी, तो तुम्हारे पापा को पता चल जाएगा।", "Bank mein rakhungi, to tumhare Papa ko pata chal jayega."),
  ("seth", "wide", "", "सीख: इमरजेंसी फ़ंड ज़रूरी है। कहाँ रखना है... वो कमला से पूछो!", "SEEKH: Emergency fund zaroori hai. Kahan rakhna hai... wo Kamla se poochho!"),
 ]),
 dict(slug="11-bablu-bonus", badge="BABLU KA BONUS", kind="masti",
  title="Bablu ka bonus 5000... kharcha 20,000 😂 | The Agarwals #Shorts",
  desc="Diwali bonus mila nahi ki Bablu ne poori shopping list bana li! Golu ka calculator chala... 😂\nSeekh: pehle bachao, phir kharcho.",
  tags=["bablu", "diwali bonus", "budget comedy", "paise ki seekh", "golu"],
  lines=[
  ("seth", "", "", "बबलू, ये लो दिवाली का बोनस। पाँच हज़ार।", "Bablu, ye lo Diwali ka bonus. 5000."),
  ("bablu", "", "", "सेठ जी ज़िंदाबाद! नया फ़ोन, नया चश्मा, और तीन फ़िल्में!", "Seth ji zindabaad! Naya phone, naya chashma, aur teen filmein!"),
  ("golu", "", "", "एक मिनट, हिसाब लगाता हूँ... बबलू भैया, ये तो बीस हज़ार हो गया!", "Ek minute, hisaab lagata hoon... Bablu bhaiya, ye to 20,000 ho gaya!"),
  ("bablu", "", "rim", "तो बाकी पंद्रह हज़ार अगले साल के बोनस से!", "To baaki 15,000 agle saal ke bonus se!"),
  ("seth", "", "", "बबलू, पहले आधा बचाओ, फिर बाकी में शौक पूरे करो।", "Bablu, pehle aadha bachao, phir baaki mein shauk poore karo."),
  ("bablu", "", "", "तो फ़ोन कैंसल... चश्मा पक्का!", "To phone cancel... chashma pakka!"),
  ("munim", "", "rim", "बबलू, चश्मा तेरे सिर पे पहले से है।", "Bablu, chashma tere sir pe pehle se hai."),
  ("bablu", "wide", "rim", "अरे! तो पूरे ढाई हज़ार बच गए! हो जाएगा सेठ जी, टेंशन नहीं!", "Arre! To poore 2500 bach gaye! Ho jayega Seth ji, tension nahi!"),
 ]),
 dict(slug="12-rajat-startup", badge="RAJAT KA STARTUP", kind="masti",
  title="10 minute mein kachori delivery... har kachori pe ₹20 ghaata 😂 | The Agarwals #Shorts",
  desc="Rajat ka naya startup idea. Seth ji ne sirf ek sawaal poocha: 'kamaoge kitna?' 😂",
  tags=["rajat", "startup comedy", "mba comedy", "kachori", "burn rate"],
  lines=[
  ("rajat", "", "", "पापा, नया स्टार्टअप! ऐप से दस मिनट में कचौड़ी डिलीवरी! ये स्केलेबल है!", "Papa, naya startup! App se 10 minute mein kachori delivery! Ye scalable hai!"),
  ("seth", "", "", "बढ़िया। एक कचौड़ी पे कितना कमाओगे?", "Badhiya. Ek kachori pe kitna kamaoge?"),
  ("rajat", "", "", "पापा, शुरू में थोड़ा घाटा, फिर स्केल!", "Papa, shuru mein thoda ghaata, phir scale!"),
  ("seth", "", "", "घाटा कितना?", "Ghaata kitna?"),
  ("rajat", "", "", "हर कचौड़ी पे बीस रुपये।", "Har kachori pe 20 rupaye."),
  ("golu", "", "rim", "भैया, तो जितनी ज़्यादा बेचोगे, उतना ज़्यादा घाटा!", "Bhaiya, to jitni zyada bechoge, utna zyada ghaata!"),
  ("rajat", "", "", "इसे बर्न रेट कहते हैं, गोलू!", "Ise BURN RATE kehte hain, Golu!"),
  ("seth", "", "rim", "हमारे यहाँ इसे कहते हैं... दुकान बंद।", "Hamare yahan ise kehte hain... dukaan band."),
  ("amma", "wide", "rim", "बेटा, कचौड़ी घर पे बना। मैं खाऊँगी, प्रॉफ़िट मेरा।", "Beta, kachori ghar pe bana. Main khaungi, profit mera."),
 ]),
]


def build(s):
    who = {l[0] for l in s["lines"]}
    spec = {
        "slug": s["slug"], "banner": "cast/banner.jpg", "badge": s["badge"],
        "voices": {w: list(V[w]) for w in sorted(who)},
        "cast": {w: {"x": 1280, "name": C[w][0], "role": C[w][1], "img": f"cast/{C[w][2]}.jpg"} for w in sorted(who)},
        "lines": [{"who": w, "shot": sh or w, "sfx": fx, "hi": hi, "en": en} for w, sh, fx, hi, en in s["lines"]],
        "endcard": ["The Agarwals", "Subah paise ki seekh, shaam ko masti", "@TheAgarwalsShow"],
        "upload": {
            "title": s["title"],
            "description": s["desc"] + "\n\nThe Agarwals: ek Marwari joint family. Roz subah paise ki seekh, shaam ko masti.\nSubscribe karo: @TheAgarwalsShow\n\n" + HASH,
            "tags": TAGS + s["tags"],
        },
    }
    p = os.path.join(ROOT, "video", "specs", s["slug"] + ".json")
    json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return s["slug"]


if __name__ == "__main__":
    for s in S:
        print(build(s))
