// Exercise the public CV's language routing and verify its published file set.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = JSON.parse(fs.readFileSync('assets/data/cv.json', 'utf8'));
const code = fs.readFileSync('assets/js/cv.js', 'utf8');
const expectedFiles = [
  '.nojekyll', 'index.html', 'es/index.html', 'cv-es.html',
  'assets/css/cv.css', 'assets/js/cv.js',
  'PDFs/Franco_Spadoni_general_EN.pdf', 'PDFs/Franco_Spadoni_general_ES.pdf',
  'PDFs/pdfCV.pdf', 'PDFs/pdfCV-ES.pdf'
].sort();
function files(directory, relative = '') {
  return fs.readdirSync(path.join(directory, relative), {withFileTypes:true}).flatMap(entry => {
    const name = relative ? `${relative}/${entry.name}` : entry.name;
    return entry.isDirectory() ? files(directory, name) : [name];
  });
}
assert.deepEqual(files('docs').sort(), expectedFiles, 'Publish only general CV files');
assert.equal(fs.readFileSync('docs/assets/js/cv.js', 'utf8'), code);
for (const language of ['en', 'es']) {
  const relative = language === 'en' ? 'index.html' : 'es/index.html';
  const html = fs.readFileSync(`docs/${relative}`, 'utf8');
  assert.equal(html, fs.readFileSync(relative, 'utf8'));
  assert.ok(!html.includes('role-select'));
  for (const role of source.roleOrder) assert.ok(!html.includes(role), `Specialist profile leaked: ${role}`);
  const embedded = JSON.parse(html.match(/<script id="cv-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
  for (const localized of Object.values(embedded.languages)) assert.deepEqual(Object.keys(localized.profiles), ['general']);
}
const publicData = JSON.parse(fs.readFileSync('docs/index.html','utf8').match(/<script id="cv-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const escape = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
function preview(url, {saved = null, blocked = false} = {}) {
  const location = new URL(url);
  const spanish = /\/es\//.test(location.pathname);
  const nodes = {};
  for (const id of ['cv-data','pdf-download','cv','language-label','skip-link','page-footer']) {
    nodes[id] = {dataset:{},textContent:'',innerHTML:''};
  }
  nodes['cv-data'].textContent = JSON.stringify(publicData);
  nodes['pdf-download'].dataset.prefix = spanish ? '../' : '';
  const buttons = ['en','es'].map(language => ({dataset:{language},attrs:{},events:{},
    setAttribute(key,value){this.attrs[key]=value;},addEventListener(key,fn){this.events[key]=fn;}}));
  const document = {documentElement:{lang:spanish?'es-AR':'en'},
    getElementById(id){assert.ok(nodes[id], `Unknown control: ${id}`);return nodes[id];},
    querySelector(selector){assert.equal(selector,'meta[name="description"]');return {};},
    querySelectorAll(selector){assert.equal(selector,'.language-button');return buttons;}};
  const window = {location,history:{replaceState(state,unused,url){if(blocked)throw Error('History unavailable');location.href=url;}},addEventListener(){}};
  const localStorage = {getItem(){if(blocked)throw Error('Storage unavailable');return saved;},setItem(key,value){if(blocked)throw Error('Storage unavailable');saved=value;}};
  vm.runInNewContext(code,{document,window,localStorage,URL,URLSearchParams});
  return {nodes,buttons,document,location};
}
let checks = 0;
function verify(context, language) {
  const profile = source.languages[language].profiles.general;
  assert.ok(context.nodes.cv.innerHTML.includes(escape(profile.title)));
  assert.ok(context.nodes.cv.innerHTML.includes(escape(profile.summary)));
  assert.equal(context.document.documentElement.lang,language==='es'?'es-AR':'en');
  const filename = `Franco_Spadoni_general_${language.toUpperCase()}.pdf`;
  assert.equal(context.nodes['pdf-download'].download,filename);
  assert.ok(context.nodes['pdf-download'].href.endsWith(`PDFs/${filename}`));
  const resolved = new URL(context.nodes['pdf-download'].href,context.location);
  assert.ok(resolved.pathname.endsWith(`/CVFrancoSpadoni.github.io/PDFs/${filename}`));
  for (const button of context.buttons) assert.equal(button.attrs['aria-pressed'],String(button.dataset.language===language));
  checks++;
}
for (const language of ['en','es']) for (const role of ['general',...source.roleOrder,'__proto__']) {
  const context = preview(`https://chapaman98.github.io/CVFrancoSpadoni.github.io/${language==='es'?'es/':''}?role=${role}&lang=${language}`);
  verify(context,language);
  assert.equal(context.location.searchParams.has('role'),false);
  const other = language==='en'?'es':'en';
  context.buttons.find(button=>button.dataset.language===other).events.click();
  verify(context,other);
}
verify(preview('https://chapaman98.github.io/CVFrancoSpadoni.github.io/es/',{saved:'en'}),'es');
verify(preview('https://chapaman98.github.io/CVFrancoSpadoni.github.io/?lang=constructor'),'en');
const blocked = preview('https://chapaman98.github.io/CVFrancoSpadoni.github.io/',{blocked:true});
blocked.buttons[1].events.click();
verify(blocked,'es');
console.log(`Passed ${checks} language/download checks, public file allowlist and specialist profile isolation.`);
