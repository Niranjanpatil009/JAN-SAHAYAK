const DICT = {
en:{brand:'JAN SAHAYAK',tag:'Government Schemes, Reaching Every Citizen.',skip:'Skip to content',
'nav.home':'Home','nav.find':'Find My Schemes','nav.browse':'Browse Schemes','nav.cats':'Categories','nav.about':'About Us','nav.login':'Login / Register','nav.dash':'My Dashboard','nav.logout':'Logout','nav.menu':'Menu',
'hero.h':'Discover Government Schemes You Are Eligible For','hero.p':'One platform to discover Central and State Government schemes based on your age, income, occupation, education and eligibility.',
'hero.b1':'CHECK MY ELIGIBILITY','hero.b2':'EXPLORE ALL SCHEMES','hero.t1':'Central Schemes','hero.t2':'Maharashtra & All States','hero.t3':'Union Territories','hero.alt':'Illustration of Indian citizens benefiting from welfare services',
'cat.h':'Browse by Category','cat.p':'Find schemes designed for your situation.',
'c.students':'Students and Education','c.business':'Business and Entrepreneurship','c.farmers':'Farmers and Agriculture','c.women':'Women and Child Welfare','c.youth':'Unemployed Youth','c.seniors':'Senior Citizens','c.disability':'Disability Assistance','c.health':'Healthcare','c.housing':'Housing','c.social':'Social Security',
'how.h':'How Jan Sahayak Works','how.p':'Five simple steps from profile to application.',
's1':'Create Your Profile','s2':'Enter Your Details','s3':'Check Your Eligibility','s4':'Discover Matching Schemes','s5':'Apply Through Official Websites',
'leg.h':'Clear eligibility indicators','leg.g':'Eligible','leg.y':'Needs verification','leg.r':'Not eligible',
'p.find':'Find My Schemes','p.schemes':'All Government Schemes','p.students':'Student Schemes','p.business':'Business and Loan Schemes','p.farmers':'Farmer Schemes','p.women':'Women and Child Welfare','p.employment':'Employment and Skill Development','p.seniors':'Senior Citizen Schemes','p.other':'Other Welfare Schemes','p.about':'About Jan Sahayak','p.contact':'Contact and Help','p.auth':'Login / Register','p.dashboard':'Citizen Dashboard','p.admin':'Admin Dashboard','p.404':'Page not found',
'soon.pill':'Coming in the next phase','soon.h':'This section is being built','soon.p':'No scheme information is shown until it has been verified against official government sources.',
'about.p':'Jan Sahayak helps Indian citizens discover Central, State and Union Territory schemes they may be eligible for, and links to the official application websites.',
'contact.p':'Help and contact options will be added soon.',
'src.h':'Official sources used for research','back':'Back to Home',
'a.login':'Login','a.register':'Register','a.name':'Full name','a.email':'Email address','a.pw':'Password (min. 8 characters)','a.submit':'Submit','a.wait':'Please wait…','a.regok':'Account created. Redirecting…',
'e.invalid_input':'Please enter a valid name and email.','e.weak_password':'Password must be at least 8 characters.','e.email_exists':'This email is already registered.','e.invalid_credentials':'Incorrect email or password.','e.unauthorized':'Please log in to continue.','e.forbidden':'You do not have permission to view this page.','e.network':'Could not reach the server. Please try again.','e.server_error':'Something went wrong. Please try again.',
'd.welcome':'Welcome,','d.next':'Your profile is saved. Scheme matching will appear here in a later phase.','d.users':'Registered users','d.schemes':'Schemes in database','p.profile':'My Profile','pf.h':'Complete Your Citizen Profile','pf.intro':'Answer once. Your details are used only to find schemes you may qualify for. You can edit them any time.','pf.priv':'We never ask for your Aadhaar number, OTP or bank details.','pf.step':'Step','pf.of':'of','pf.progress':'Profile progress','pf.next':'Save and continue','pf.back':'Back','pf.save':'Save profile','pf.savech':'Save changes','pf.select':'Select…','pf.age':'Your age','pf.years':'years','pf.saved':'Profile saved. Taking you to your dashboard…','pf.req':'* required','pf.fix':'Please correct the highlighted fields.','pf.edit':'Edit your profile',
'v.required':'This field is required.','v.invalid':'Please enter a valid value.','v.range':'This value is outside the allowed range.','v.future':'Date cannot be in the future.','e.validation':'Some details are invalid. Please check and try again.',
'd.incomplete':'Profile incomplete','d.complete':'Profile complete','d.incomplete_p':'Complete your profile so we can find schemes that match you.','d.finish':'Complete my profile','d.edit':'Edit my profile',
'f.about':'A free platform to help citizens find government schemes.','f.links':'Quick links','f.disc':'Jan Sahayak is an independent information platform and is not an official government website. Always confirm details on the official portal before applying.'},
hi:{brand:'जन सहायक',tag:'सरकारी योजनाएँ, हर नागरिक तक।',skip:'मुख्य सामग्री पर जाएँ',
'nav.home':'होम','nav.find':'मेरी योजनाएँ खोजें','nav.browse':'योजनाएँ देखें','nav.cats':'श्रेणियाँ','nav.about':'हमारे बारे में','nav.login':'लॉगिन / रजिस्टर','nav.dash':'मेरा डैशबोर्ड','nav.logout':'लॉगआउट','nav.menu':'मेनू',
'hero.h':'जानिए कौन-सी सरकारी योजनाओं के आप पात्र हैं','hero.p':'आपकी आयु, आय, व्यवसाय, शिक्षा और पात्रता के आधार पर केंद्र और राज्य सरकार की योजनाएँ खोजने का एक ही मंच।',
'hero.b1':'मेरी पात्रता जाँचें','hero.b2':'सभी योजनाएँ देखें','hero.t1':'केंद्र की योजनाएँ','hero.t2':'महाराष्ट्र और सभी राज्य','hero.t3':'केंद्र शासित प्रदेश','hero.alt':'कल्याणकारी सेवाओं का लाभ लेते भारतीय नागरिकों का चित्र',
'cat.h':'श्रेणी के अनुसार खोजें','cat.p':'अपनी स्थिति के अनुसार बनी योजनाएँ खोजें।',
'c.students':'छात्र और शिक्षा','c.business':'व्यापार और उद्यमिता','c.farmers':'किसान और कृषि','c.women':'महिला एवं बाल कल्याण','c.youth':'बेरोज़गार युवा','c.seniors':'वरिष्ठ नागरिक','c.disability':'दिव्यांग सहायता','c.health':'स्वास्थ्य सेवा','c.housing':'आवास','c.social':'सामाजिक सुरक्षा',
'how.h':'जन सहायक कैसे काम करता है','how.p':'प्रोफ़ाइल से आवेदन तक पाँच आसान चरण।',
's1':'अपनी प्रोफ़ाइल बनाएँ','s2':'अपनी जानकारी भरें','s3':'अपनी पात्रता जाँचें','s4':'मेल खाती योजनाएँ देखें','s5':'सरकारी वेबसाइट से आवेदन करें',
'leg.h':'पात्रता के स्पष्ट संकेत','leg.g':'पात्र','leg.y':'अतिरिक्त जाँच आवश्यक','leg.r':'पात्र नहीं',
'p.find':'मेरी योजनाएँ खोजें','p.schemes':'सभी सरकारी योजनाएँ','p.students':'छात्र योजनाएँ','p.business':'व्यापार और ऋण योजनाएँ','p.farmers':'किसान योजनाएँ','p.women':'महिला एवं बाल कल्याण','p.employment':'रोज़गार और कौशल विकास','p.seniors':'वरिष्ठ नागरिक योजनाएँ','p.other':'अन्य कल्याण योजनाएँ','p.about':'जन सहायक के बारे में','p.contact':'संपर्क और सहायता','p.auth':'लॉगिन / रजिस्टर','p.dashboard':'नागरिक डैशबोर्ड','p.admin':'एडमिन डैशबोर्ड','p.404':'पेज नहीं मिला',
'soon.pill':'अगले चरण में आ रहा है','soon.h':'यह भाग तैयार किया जा रहा है','soon.p':'जब तक योजना की जानकारी सरकारी स्रोतों से सत्यापित नहीं हो जाती, उसे यहाँ नहीं दिखाया जाएगा।',
'about.p':'जन सहायक भारतीय नागरिकों को केंद्र, राज्य और केंद्र शासित प्रदेश की उन योजनाओं को खोजने में मदद करता है जिनके वे पात्र हो सकते हैं, और आधिकारिक आवेदन वेबसाइट का लिंक देता है।',
'contact.p':'सहायता और संपर्क के विकल्प जल्द जोड़े जाएँगे।',
'src.h':'शोध के लिए उपयोग किए गए सरकारी स्रोत','back':'होम पर वापस जाएँ',
'a.login':'लॉगिन','a.register':'रजिस्टर','a.name':'पूरा नाम','a.email':'ईमेल पता','a.pw':'पासवर्ड (कम से कम 8 अक्षर)','a.submit':'जमा करें','a.wait':'कृपया प्रतीक्षा करें…','a.regok':'खाता बन गया। आगे ले जा रहे हैं…',
'e.invalid_input':'कृपया सही नाम और ईमेल दर्ज करें।','e.weak_password':'पासवर्ड कम से कम 8 अक्षर का होना चाहिए।','e.email_exists':'यह ईमेल पहले से रजिस्टर है।','e.invalid_credentials':'ईमेल या पासवर्ड गलत है।','e.unauthorized':'आगे बढ़ने के लिए कृपया लॉगिन करें।','e.forbidden':'आपको यह पेज देखने की अनुमति नहीं है।','e.network':'सर्वर से संपर्क नहीं हो सका। कृपया पुनः प्रयास करें।','e.server_error':'कुछ गड़बड़ हो गई। कृपया पुनः प्रयास करें।',
'd.welcome':'स्वागत है,','d.next':'आपकी प्रोफ़ाइल सहेजी जा चुकी है। मेल खाती योजनाएँ आगे के चरण में यहाँ दिखेंगी।','d.users':'पंजीकृत उपयोगकर्ता','d.schemes':'डेटाबेस में योजनाएँ','p.profile':'मेरी प्रोफ़ाइल','pf.h':'अपनी नागरिक प्रोफ़ाइल पूरी करें','pf.intro':'एक बार जानकारी भरें। इसका उपयोग केवल आपके लिए उपयुक्त योजनाएँ खोजने में होगा। आप इसे कभी भी बदल सकते हैं।','pf.priv':'हम आपसे आधार नंबर, OTP या बैंक विवरण कभी नहीं माँगते।','pf.step':'चरण','pf.of':'/','pf.progress':'प्रोफ़ाइल की प्रगति','pf.next':'सहेजें और आगे बढ़ें','pf.back':'पीछे','pf.save':'प्रोफ़ाइल सहेजें','pf.savech':'बदलाव सहेजें','pf.select':'चुनें…','pf.age':'आपकी आयु','pf.years':'वर्ष','pf.saved':'प्रोफ़ाइल सहेज ली गई। आपके डैशबोर्ड पर ले जा रहे हैं…','pf.req':'* आवश्यक','pf.fix':'कृपया चिह्नित स्थानों को ठीक करें।','pf.edit':'अपनी प्रोफ़ाइल बदलें',
'v.required':'यह जानकारी आवश्यक है।','v.invalid':'कृपया सही जानकारी भरें।','v.range':'यह मान अनुमत सीमा से बाहर है।','v.future':'तिथि भविष्य की नहीं हो सकती।','e.validation':'कुछ जानकारी सही नहीं है। कृपया जाँचकर पुनः प्रयास करें।',
'd.incomplete':'प्रोफ़ाइल अधूरी है','d.complete':'प्रोफ़ाइल पूरी है','d.incomplete_p':'अपनी प्रोफ़ाइल पूरी करें ताकि हम आपके लिए उपयुक्त योजनाएँ खोज सकें।','d.finish':'मेरी प्रोफ़ाइल पूरी करें','d.edit':'मेरी प्रोफ़ाइल बदलें',
'f.about':'नागरिकों को सरकारी योजनाएँ खोजने में मदद करने वाला निःशुल्क मंच।','f.links':'उपयोगी लिंक','f.disc':'जन सहायक एक स्वतंत्र सूचना मंच है, आधिकारिक सरकारी वेबसाइट नहीं। आवेदन से पहले जानकारी आधिकारिक पोर्टल पर अवश्य जाँचें।'}};
const I18N = {
  lang: (() => { try { return localStorage.getItem('js_lang') === 'hi' ? 'hi' : 'en'; } catch { return 'en'; } })(),
  t(k) { return DICT[this.lang][k] ?? DICT.en[k] ?? k; },
  apply(root = document) {
    document.documentElement.lang = this.lang;
    root.querySelectorAll('[data-i18n]').forEach(e => e.textContent = this.t(e.dataset.i18n));
    root.querySelectorAll('[data-i18n-alt]').forEach(e => e.setAttribute('aria-label', this.t(e.dataset.i18nAlt)));
    const h = document.querySelector('[data-title]'); document.title = (h ? this.t(h.dataset.title) + ' – ' : '') + this.t('brand');
    document.querySelectorAll('.lang button').forEach(b => b.setAttribute('aria-pressed', b.dataset.l === this.lang));
  },
  set(l) { this.lang = l; try { localStorage.setItem('js_lang', l); } catch {} this.apply(); document.dispatchEvent(new Event('langchange')); }
};
