/* Single source of truth for the citizen profile: used by the browser form AND the server validator.
   Option format: value|English|Hindi ; field `show` = conditional visibility ; `req` = required when visible. */
(function () {
const P = s => s.split(';').map(x => x.split('|'));
const YN = P('yes|Yes|हाँ;no|No|नहीं'), YNU = P('yes|Yes|हाँ;no|No|नहीं;unsure|Not sure|पता नहीं');
const CERT = P('yes|Yes, I have it|हाँ, मेरे पास है;applied|Applied, not received yet|आवेदन किया है, अभी नहीं मिला;no|No|नहीं');
const STATES = P('Andhra Pradesh|आंध्र प्रदेश;Arunachal Pradesh|अरुणाचल प्रदेश;Assam|असम;Bihar|बिहार;Chhattisgarh|छत्तीसगढ़;Goa|गोवा;Gujarat|गुजरात;Haryana|हरियाणा;Himachal Pradesh|हिमाचल प्रदेश;Jharkhand|झारखंड;Karnataka|कर्नाटक;Kerala|केरल;Madhya Pradesh|मध्य प्रदेश;Maharashtra|महाराष्ट्र;Manipur|मणिपुर;Meghalaya|मेघालय;Mizoram|मिज़ोरम;Nagaland|नागालैंड;Odisha|ओडिशा;Punjab|पंजाब;Rajasthan|राजस्थान;Sikkim|सिक्किम;Tamil Nadu|तमिलनाडु;Telangana|तेलंगाना;Tripura|त्रिपुरा;Uttar Pradesh|उत्तर प्रदेश;Uttarakhand|उत्तराखंड;West Bengal|पश्चिम बंगाल;Andaman and Nicobar Islands|अंडमान और निकोबार द्वीपसमूह;Chandigarh|चंडीगढ़;Dadra and Nagar Haveli and Daman and Diu|दादरा और नगर हवेली तथा दमन और दीव;Delhi|दिल्ली;Jammu and Kashmir|जम्मू और कश्मीर;Ladakh|लद्दाख;Lakshadweep|लक्षद्वीप;Puducherry|पुडुचेरी').map(([v, h]) => [v, v, h]);
const MH = P('Ahilyanagar (Ahmednagar)|अहिल्यानगर (अहमदनगर);Akola|अकोला;Amravati|अमरावती;Chhatrapati Sambhajinagar (Aurangabad)|छत्रपति संभाजीनगर (औरंगाबाद);Beed|बीड;Bhandara|भंडारा;Buldhana|बुलढाणा;Chandrapur|चंद्रपुर;Dhule|धुले;Gadchiroli|गडचिरोली;Gondia|गोंदिया;Hingoli|हिंगोली;Jalgaon|जलगाँव;Jalna|जालना;Kolhapur|कोल्हापुर;Latur|लातूर;Mumbai City|मुंबई शहर;Mumbai Suburban|मुंबई उपनगर;Nagpur|नागपुर;Nanded|नांदेड़;Nandurbar|नंदुरबार;Nashik|नाशिक;Dharashiv (Osmanabad)|धाराशिव (उस्मानाबाद);Palghar|पालघर;Parbhani|परभणी;Pune|पुणे;Raigad|रायगढ़;Ratnagiri|रत्नागिरी;Sangli|सांगली;Satara|सातारा;Sindhudurg|सिंधुदुर्ग;Solapur|सोलापुर;Thane|ठाणे;Wardha|वर्धा;Washim|वाशिम;Yavatmal|यवतमाल').map(([v, h]) => [v, v, h]);
const CASTE_DOCS = ['sc', 'st', 'obc', 'vjnt', 'sbc', 'sebc'];
const studying = d => d.currently_studying === 'yes', biz = d => d.owns_business === 'yes', hasLand = d => ['owner', 'tenant', 'sharecropper'].includes(d.land_ownership);
const steps = [
 { id: 'personal', t: { en: 'Personal', hi: 'व्यक्तिगत' } }, { id: 'location', t: { en: 'Location', hi: 'निवास स्थान' } },
 { id: 'category', t: { en: 'Category', hi: 'वर्ग' } }, { id: 'income', t: { en: 'Income & Family', hi: 'आय और परिवार' } },
 { id: 'work', t: { en: 'Work & Education', hi: 'काम और शिक्षा' } }, { id: 'docs', t: { en: 'Documents', hi: 'दस्तावेज़' } }];
const f = (step, k, t, en, hi, x = {}) => ({ step, k, t, l: { en, hi }, ...x });
const h = (en, hi) => ({ en, hi });
const fields = [
 f(0, 'full_name', 'text', 'Full name', 'पूरा नाम', { req: 1, max: 100, re: /^[\p{L}\p{M}][\p{L}\p{M}\s.'’-]*$/u, ac: 'name' }),
 f(0, 'date_of_birth', 'date', 'Date of birth', 'जन्म तिथि', { req: 1, ac: 'bday' }),
 f(0, 'gender', 'select', 'Gender', 'लिंग', { req: 1, o: P('male|Male|पुरुष;female|Female|महिला;other|Other|अन्य') }),
 f(0, 'marital_status', 'select', 'Marital status', 'वैवाहिक स्थिति', { req: 1, o: P('single|Single|अविवाहित;married|Married|विवाहित;widowed|Widowed|विधवा / विधुर;divorced|Divorced|तलाकशुदा;separated|Separated / deserted|अलग रह रहे / परित्यक्त') }),
 f(0, 'is_disabled', 'select', 'Do you have a disability?', 'क्या आप दिव्यांग हैं?', { req: 1, o: YN }),
 f(0, 'disability_type', 'select', 'Type of disability', 'दिव्यांगता का प्रकार', { req: 1, show: d => d.is_disabled === 'yes', o: P('visual|Visual impairment|दृष्टि दिव्यांगता;hearing|Hearing impairment|श्रवण दिव्यांगता;locomotor|Locomotor disability|चलने-फिरने की दिव्यांगता;intellectual|Intellectual disability|बौद्धिक दिव्यांगता;mental|Mental illness|मानसिक रोग;multiple|Multiple disabilities|बहु-दिव्यांगता;other|Other|अन्य') }),
 f(0, 'disability_percentage', 'number', 'Disability percentage', 'दिव्यांगता प्रतिशत', { req: 1, show: d => d.is_disabled === 'yes', min: 1, max: 100, int: 1, help: h('As written on your disability certificate (1–100).', 'जैसा आपके दिव्यांगता प्रमाणपत्र में लिखा है (1–100)।') }),
 f(1, 'state', 'select', 'State / Union Territory', 'राज्य / केंद्र शासित प्रदेश', { req: 1, o: STATES }),
 f(1, 'district', 'district', 'District', 'ज़िला', { req: 1, max: 60, dep: ['state'] }),
 f(1, 'taluka', 'text', 'Taluka / Tehsil', 'तालुका / तहसील', { req: 1, max: 60 }),
 f(1, 'village_city', 'text', 'Village / City / Town', 'गाँव / शहर / कस्बा', { req: 1, max: 80 }),
 f(1, 'area_type', 'select', 'Do you live in a rural or urban area?', 'आप ग्रामीण या शहरी क्षेत्र में रहते हैं?', { req: 1, o: P('rural|Rural|ग्रामीण;urban|Urban|शहरी') }),
 f(1, 'maharashtra_domicile', 'select', 'Are you a domicile of Maharashtra?', 'क्या आप महाराष्ट्र के अधिवासी (डोमिसाइल) हैं?', { req: 1, o: YNU, help: h('Schemes define domicile differently. Choose "Not sure" if you are unsure.', 'योजनाओं में अधिवास की शर्तें अलग होती हैं। पक्का न हो तो "पता नहीं" चुनें।') }),
 f(2, 'caste_category', 'select', 'Caste category', 'जाति वर्ग', { req: 1, o: P('general|General / Open|सामान्य / खुला;sc|SC (Scheduled Caste)|अनुसूचित जाति (SC);st|ST (Scheduled Tribe)|अनुसूचित जनजाति (ST);obc|OBC (Other Backward Class)|अन्य पिछड़ा वर्ग (OBC);vjnt|VJNT (Vimukta Jati / Nomadic Tribes)|विमुक्त जाति एवं घुमंतू जनजाति (VJNT);sbc|SBC (Special Backward Class)|विशेष पिछड़ा वर्ग (SBC);sebc|SEBC (Socially & Educationally Backward Class)|सामाजिक एवं शैक्षिक पिछड़ा वर्ग (SEBC);ews|EWS (Economically Weaker Section)|आर्थिक रूप से कमज़ोर वर्ग (EWS);other|Other / prefer not to say|अन्य / बताना नहीं चाहते') }),
 f(2, 'vjnt_group', 'select', 'VJNT group', 'VJNT समूह', { req: 1, show: d => d.caste_category === 'vjnt', o: P('vj_a|VJ (A)|VJ (A);nt_b|NT (B)|NT (B);nt_c|NT (C)|NT (C);nt_d|NT (D)|NT (D);unsure|Not sure|पता नहीं') }),
 f(2, 'sub_caste', 'text', 'Sub-caste (optional)', 'उप-जाति (वैकल्पिक)', { max: 80, show: d => CASTE_DOCS.includes(d.caste_category), help: h('Write it exactly as on your caste certificate, if you have one.', 'यदि जाति प्रमाणपत्र है तो उसमें लिखे अनुसार भरें।') }),
 f(2, 'caste_cert', 'select', 'Do you have a Caste Certificate?', 'क्या आपके पास जाति प्रमाणपत्र है?', { req: 1, show: d => CASTE_DOCS.includes(d.caste_category), o: CERT }),
 f(2, 'caste_validity', 'select', 'Do you have a Caste Validity Certificate?', 'क्या आपके पास जाति वैधता प्रमाणपत्र है?', { req: 1, show: d => CASTE_DOCS.includes(d.caste_category), o: CERT }),
 f(2, 'ncl_cert', 'select', 'Do you have a Non-Creamy Layer Certificate?', 'क्या आपके पास नॉन-क्रीमी लेयर प्रमाणपत्र है?', { req: 1, show: d => ['obc', 'vjnt', 'sbc', 'sebc'].includes(d.caste_category), o: CERT }),
 f(3, 'annual_family_income', 'number', 'Annual family income (₹)', 'वार्षिक पारिवारिक आय (₹)', { req: 1, min: 0, max: 1e9, int: 1, money: 1, help: h('Total yearly income of all family members, in rupees.', 'परिवार के सभी सदस्यों की कुल वार्षिक आय, रुपयों में।') }),
 f(3, 'monthly_personal_income', 'number', 'Your monthly personal income (₹)', 'आपकी मासिक व्यक्तिगत आय (₹)', { req: 1, min: 0, max: 1e8, int: 1, money: 1, help: h('Enter 0 if you have no income.', 'आय न हो तो 0 भरें।') }),
 f(3, 'family_members', 'number', 'Number of family members', 'परिवार के सदस्यों की संख्या', { req: 1, min: 1, max: 30, int: 1 }),
 f(3, 'bpl', 'select', 'Is your family Below Poverty Line (BPL)?', 'क्या आपका परिवार गरीबी रेखा से नीचे (BPL) है?', { req: 1, o: YNU }),
 f(3, 'ration_card', 'select', 'Ration card category', 'राशन कार्ड श्रेणी', { req: 1, o: P('none|No ration card|राशन कार्ड नहीं है;aay|Antyodaya (AAY)|अंत्योदय (AAY);phh|Priority Household (PHH) / BPL|प्राथमिकता परिवार (PHH) / BPL;apl_saffron|APL – Saffron|APL – केसरी;apl_white|APL – White|APL – सफेद;unsure|Not sure|पता नहीं'), help: h('Choose as printed on your ration card.', 'जैसा आपके राशन कार्ड पर लिखा है वैसा चुनें।') }),
 f(4, 'occupation', 'select', 'Occupation', 'व्यवसाय', { req: 1, o: P('student|Student|विद्यार्थी;unemployed|Unemployed / job seeker|बेरोज़गार / नौकरी की तलाश में;farmer|Farmer|किसान;agri_labour|Agricultural labourer|खेतिहर मज़दूर;self_employed|Self-employed / business owner|स्वरोज़गार / व्यवसायी;private_job|Private sector employee|निजी क्षेत्र कर्मचारी;govt_job|Government employee|सरकारी कर्मचारी;unorganised|Daily-wage / unorganised worker|दिहाड़ी / असंगठित श्रमिक;homemaker|Homemaker|गृहिणी / गृहस्थ;retired|Retired / pensioner|सेवानिवृत्त / पेंशनभोगी;other|Other|अन्य') }),
 f(4, 'education_level', 'select', 'Highest education completed', 'पूर्ण की गई उच्चतम शिक्षा', { req: 1, o: P('none|No formal education|कोई औपचारिक शिक्षा नहीं;below_10|Below 10th|10वीं से कम;ssc|10th pass (SSC)|10वीं पास (SSC);hsc|12th pass (HSC)|12वीं पास (HSC);iti|ITI / certificate course|आईटीआई / प्रमाणपत्र पाठ्यक्रम;diploma|Diploma|डिप्लोमा;graduate|Graduate (Bachelor’s)|स्नातक;postgraduate|Postgraduate (Master’s)|स्नातकोत्तर;doctorate|Doctorate (PhD)|डॉक्टरेट (PhD)') }),
 f(4, 'currently_studying', 'select', 'Are you currently studying?', 'क्या आप अभी पढ़ाई कर रहे हैं?', { req: 1, o: YN }),
 f(4, 'current_course', 'text', 'Current course / class', 'वर्तमान पाठ्यक्रम / कक्षा', { req: 1, max: 100, show: studying, help: h('For example: 11th Science, B.Sc., ITI Electrician, MBA.', 'जैसे: 11वीं विज्ञान, B.Sc., ITI इलेक्ट्रीशियन, MBA।') }),
 f(4, 'academic_year', 'select', 'Current year of study', 'वर्तमान अध्ययन वर्ष', { req: 1, show: studying, o: P('1|1st year|पहला वर्ष;2|2nd year|दूसरा वर्ष;3|3rd year|तीसरा वर्ष;4|4th year|चौथा वर्ष;5|5th year|पाँचवाँ वर्ष;6|6th year or above|छठा वर्ष या अधिक') }),
 f(4, 'college_type', 'select', 'Type of college / institution', 'कॉलेज / संस्था का प्रकार', { req: 1, show: studying, o: P('govt|Government|सरकारी;govt_aided|Government-aided|सरकारी अनुदानित;private|Private (unaided)|निजी (विनाअनुदानित);university|University department / deemed|विश्वविद्यालय विभाग / डीम्ड;other|Other|अन्य') }),
 f(4, 'land_ownership', 'select', 'Agricultural land', 'कृषि भूमि', { req: 1, show: d => ['farmer', 'agri_labour'].includes(d.occupation), o: P('owner|I own land|मेरी अपनी ज़मीन है;tenant|Tenant / leased land|किराए / पट्टे की ज़मीन;sharecropper|Sharecropper|बटाईदार;landless|No land (landless)|भूमिहीन') }),
 f(4, 'land_acres', 'number', 'Land area (acres)', 'भूमि क्षेत्र (एकड़)', { req: 1, show: d => ['farmer', 'agri_labour'].includes(d.occupation) && hasLand(d), min: 0.01, max: 10000, help: h('1 hectare ≈ 2.47 acres. 1 acre = 40 guntha.', '1 हेक्टेयर ≈ 2.47 एकड़। 1 एकड़ = 40 गुंठा।') }),
 f(4, 'owns_business', 'select', 'Do you run a business?', 'क्या आप कोई व्यवसाय चलाते हैं?', { req: 1, o: P('yes|Yes, I run a business|हाँ, मेरा व्यवसाय है;planning|Planning to start one|शुरू करने की योजना है;no|No|नहीं') }),
 f(4, 'business_type', 'select', 'Type of business (current or planned)', 'व्यवसाय का प्रकार (वर्तमान या प्रस्तावित)', { req: 1, show: d => ['yes', 'planning'].includes(d.owns_business), o: P('manufacturing|Manufacturing|विनिर्माण;trade|Trade / shop|व्यापार / दुकान;services|Services|सेवाएँ;agri_allied|Agriculture-allied (dairy, poultry…)|कृषि-संबंधी (डेयरी, पोल्ट्री आदि);food|Food / hospitality|खाद्य / होटल;other|Other|अन्य') }),
 f(4, 'business_registration', 'select', 'Business registration', 'व्यवसाय पंजीकरण', { req: 1, show: biz, o: P('udyam|Udyam registered|उद्यम पंजीकृत;gst|GST only|केवल GST;shop_act|Shop Act / local licence|शॉप एक्ट / स्थानीय लाइसेंस;none|Not registered|पंजीकृत नहीं') }),
 f(4, 'business_years', 'number', 'Years in business', 'व्यवसाय के वर्ष', { req: 1, show: biz, min: 0, max: 100, int: 1 }),
 f(4, 'business_employees', 'number', 'Number of employees', 'कर्मचारियों की संख्या', { req: 1, show: biz, min: 0, max: 100000, int: 1, help: h('Enter 0 if you work alone.', 'अकेले काम करते हैं तो 0 भरें।') }),
 f(5, 'documents', 'checks', 'Documents I currently have', 'मेरे पास मौजूद दस्तावेज़', { help: h('Tick what you have. We only ask whether you have a document, never its number.', 'जो दस्तावेज़ आपके पास हैं उन्हें चुनें। हम केवल यह पूछते हैं कि दस्तावेज़ है या नहीं, उसका नंबर कभी नहीं।'),
   o: P('aadhaar|Aadhaar card|आधार कार्ड;pan|PAN card|पैन कार्ड;voter|Voter ID|मतदाता पहचान पत्र;bank|Bank account (passbook)|बैंक खाता (पासबुक);ration|Ration card|राशन कार्ड;domicile|Domicile certificate|अधिवास (डोमिसाइल) प्रमाणपत्र;income|Income certificate|आय प्रमाणपत्र;ews_cert|EWS certificate|EWS प्रमाणपत्र;age_proof|Birth certificate / age proof|जन्म प्रमाणपत्र / आयु प्रमाण;school_cert|School leaving certificate / marksheets|स्कूल छोड़ने का प्रमाणपत्र / अंकपत्र;photo|Passport-size photo|पासपोर्ट आकार का फ़ोटो;disability_cert|Disability certificate / UDID card|दिव्यांगता प्रमाणपत्र / UDID कार्ड;land_record|7/12 extract / land record|7/12 उतारा / भूमि अभिलेख;udyam_cert|Udyam / business registration|उद्यम / व्यवसाय पंजीकरण;eshram|e-Shram card|ई-श्रम कार्ड') }),
];
const visible = (fd, d) => !fd.show || !!fd.show(d);
function ageFromDob(s, now = new Date()) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ''); if (!m) return null;
  const [y, mo, da] = [+m[1], +m[2], +m[3]], dt = new Date(Date.UTC(y, mo - 1, da));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== da) return null;
  let a = now.getFullYear() - y; if (now.getMonth() + 1 < mo || (now.getMonth() + 1 === mo && now.getDate() < da)) a--; return a;
}
const isEmpty = v => v == null || v === '' || (Array.isArray(v) && !v.length);
function check(fd, v, d) {
  switch (fd.t) {
    case 'text': { const s = String(v).trim(); return s.length > fd.max || (fd.re && !fd.re.test(s)) ? 'invalid' : null; }
    case 'date': { const a = ageFromDob(String(v)); if (a === null) return 'invalid'; return a < 0 ? 'future' : a > 120 ? 'range' : null; }
    case 'number': { const n = typeof v === 'number' ? v : Number(v); if (!Number.isFinite(n) || (fd.int && !Number.isInteger(n))) return 'invalid'; return n < fd.min || n > fd.max ? 'range' : null; }
    case 'select': return fd.o.some(o => o[0] === v) ? null : 'invalid';
    case 'district': return d.state === 'Maharashtra' ? (MH.some(o => o[0] === v) ? null : 'invalid') : (String(v).trim().length > fd.max ? 'invalid' : null);
    case 'checks': return Array.isArray(v) && v.every(x => fd.o.some(o => o[0] === x)) ? null : 'invalid';
  } return 'invalid';
}
/** validate(data,{strict:true}) → all required visible fields; {only:[keys]} → just those keys. Returns {key:code}. */
function validate(d, { strict = false, only = null } = {}) {
  const errs = {};
  for (const fd of fields) {
    if (only && !only.includes(fd.k)) continue; if (!visible(fd, d)) continue;
    const v = d[fd.k];
    if (isEmpty(v)) { if (strict && fd.req) errs[fd.k] = 'required'; continue; }
    const c = check(fd, v, d); if (c) errs[fd.k] = c;
  } return errs;
}
function clean(d) {
  const o = {}; for (const fd of fields) { if (!(fd.k in (d || {}))) continue; let v = d[fd.k];
    if (fd.t === 'checks') o[fd.k] = Array.isArray(v) ? v.map(String) : [];
    else if (v == null || (typeof v === 'string' && !v.trim())) o[fd.k] = null;
    else if (fd.t === 'number') { const n = Number(v); o[fd.k] = Number.isFinite(n) ? n : v; } else o[fd.k] = String(v).trim(); }
  return o;
}
const API = { steps, fields, MH, visible, ageFromDob, validate, clean };
if (typeof module !== 'undefined' && module.exports) module.exports = API; else window.PROFILE_SCHEMA = API;
})();
