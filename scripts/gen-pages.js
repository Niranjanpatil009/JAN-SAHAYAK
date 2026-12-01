// Regenerates placeholder pages. Run: node scripts/gen-pages.js
const fs = require('fs'), path = require('path');
const pages = { 'find-schemes':'find','schemes':'schemes','students':'students','business':'business','farmers':'farmers','women-child':'women','employment':'employment','seniors':'seniors','other-welfare':'other','about':'about','contact':'contact','auth':'auth','profile':'profile','dashboard':'dashboard','admin':'admin' };
const tpl = (slug, key) => `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jan Sahayak</title><meta name="description" content="Government Schemes, Reaching Every Citizen.">
<link rel="stylesheet" href="css/styles.css"></head>
<body data-page="${slug === 'find-schemes' ? 'find' : slug === 'schemes' ? 'schemes' : slug}">
<a class="skip" href="#main" data-i18n="skip">Skip to content</a><div id="hdr"></div>
<div class="page-head"><div class="wrap"><h1 data-i18n="p.${key}" data-title="p.${key}"></h1></div></div>
<main id="main" class="wrap"><noscript>JavaScript is required.</noscript></main><div id="ftr"></div>
<script src="js/i18n.js"></script>${slug === 'profile' ? '<script src="js/profile-schema.js"></script><script src="js/profile.js"></script>' : ''}<script src="js/app.js"></script></body></html>
`;
for (const [slug, key] of Object.entries(pages)) fs.writeFileSync(path.join(__dirname, '..', 'public', slug + '.html'), tpl(slug, key));
const nf = tpl('404', '404').replace('data-page="404"', 'data-page="notfound"'); fs.writeFileSync(path.join(__dirname, '..', 'public', '404.html'), nf);
console.log('generated', Object.keys(pages).length + 1, 'pages');
