const test = require('node:test');
const assert = require('node:assert/strict');
const { catalogue, findItems, restore, toggle, assistant, mapUrl } = require('../src/guide');
const places = catalogue.Lieux;
test('Contenu du guide et identifiants uniques', () => {
  assert.deepEqual(Object.values(catalogue).map(a => a.length), [98,14,19,15]);
  const all = Object.values(catalogue).flat();
  assert.equal(new Set(all.map(x=>x.key)).size,all.length);
  for(const item of all) assert.ok(item.title && item.text && item.label);
});
test('Les 14 régions ont des lieux et chaque lieu a sa région', () => {
  assert.deepEqual(new Set(places.map(x=>x.label)), new Set(catalogue.Régions.map(x=>x.title)));
});
test('Recherche avec accents, mots séparés, surnoms et traduction', () => {
  assert.equal(findItems(places,'  goree  dakar ')[0].key,'goree');
  assert.equal(findItems(places,'SAINT LOUIS')[0].key,'saint-louis');
  assert.ok(findItems(catalogue.Cuisine,'thieb').length);
  assert.ok(findItems(catalogue.Wolof,'hello').length);
  assert.deepEqual(findItems(places,'xxxyyy'),[]);
});
test('Aucune confusion de lieu entre Saly et Dakar', () => {
  assert.deepEqual(findItems(places,'saly').map(x=>x.key),['saly']);
  assert.ok(!findItems(places,'dakar').some(x=>x.key==='saly'));
});
test('La carte utilise les coordonnées de la fiche ouverte',()=>{
  for(const p of places){
    const link=new URL(mapUrl(p));
    assert.equal(link.hostname,'www.google.com');
    assert.equal(link.searchParams.get('query'),p.latitude+','+p.longitude);
    assert.ok(p.latitude>12 && p.latitude<17 && p.longitude>-18 && p.longitude<-11);
  }
});
test('Le carnet ignore les données périmées, corrompues et en double',()=>{
  assert.deepEqual(restore('["goree","goree","inconnu"]'),['goree']);
  for(const raw of ['{','null','"goree"',null]) assert.deepEqual(restore(raw),[]);
  assert.deepEqual(toggle(toggle(['saly'],'goree'),'saly'),['goree']);
});
test('La langue et les questions prédéfinies restent isolées dans le lien',()=>{
  const question = 'Gorée & Dakar ? #test &hote=abc';
  for(const lang of ['fr','en','wo']){
    const url=new URL(assistant(lang,question));
    assert.equal(url.origin,'https://teranga-ai.fr');
    assert.equal(url.searchParams.get('q'),question);
    assert.equal(url.searchParams.get('lang'),lang);
    assert.equal(url.searchParams.has('hote'),false);
  }
  assert.equal(assistant('xx'),'https://teranga-ai.fr/?lang=fr');
});
test('Aucun analyseur SVG et Expo reste en version 58',()=>{
  const pkg=require('../package.json');
  assert.match(pkg.dependencies.expo,/^58\./);
  assert.equal(pkg.dependencies['react-native-svg'],undefined);
});
test('Le correctif minimatch est limité au module fingerprint',()=>{
  const pkg=require('../package.json');
  assert.equal(pkg.overrides?.['@expo/fingerprint']?.minimatch,'11.0.30');
  assert.equal(pkg.overrides.minimatch,undefined);
});
const {inRegion,around,internalPage,km,preferences}=require('../src/explorer');
test('Sélection régionale puis recherche limitée à la région',()=>{
  assert.equal(inRegion(places,'Toutes').length,98);
  assert.deepEqual(findItems(inRegion(places,'Dakar'),'saly'),[]);
  assert.equal(findItems(inRegion(places,'Thiès'),'saly')[0].key,'saly');
  assert.equal(catalogue.Régions.flatMap(x=>inRegion(places,x.title)).length,98);
});
test('Les suggestions ne contiennent ni doublon ni boucle et restent dans un rayon de 50 km',()=>{
  const saly=places.find(x=>x.key==='saly');
  assert.equal(km(saly,saly),0);
  assert.ok(around(saly,[]).some(x=>x.item.key==='mbour'));
  assert.ok(!around(saly,['mbour']).some(x=>x.item.key==='mbour'));
  for(const p of places){
    const list=around(p,[]);
    assert.ok(list.length<=3);
    list.forEach(({item,distance},i)=>{
      assert.notEqual(p.key,item.key);
      assert.ok(distance>=0&&distance<=50);
      if(i)assert.ok(distance>=list[i-1].distance);
    });
  }
});
test('Navigation intégrée réservée au domaine Teranga',()=>{
  assert.ok(internalPage('https://teranga-ai.fr/lieux/saly'));
  assert.ok(internalPage(assistant('wo','Gorée ?')));
  for(const url of ['https://teranga-ai.fr.test.com','https://teranga-ai.fr@ailleurs.com','http://teranga-ai.fr','javascript:void(0)','intent://test',null])assert.equal(internalPage(url),false);
});
test('Les choix restaurés sont connus',()=>{
  assert.deepEqual(preferences('{"profile":"Diaspora","lang":"WO"}'),{profile:'Diaspora',lang:'WO'});
  for(const raw of ['{','null','{"lang":"xx","profile":"xyz"}'])assert.deepEqual(preferences(raw),{profile:'Voyageur',lang:'FR'});
});

const {session,request,transport,decode,photos}=require('../src/chat');
test('Profil, langue et douze derniers messages sans métadonnées',()=>{
  const past=Array.from({length:16},(_,i)=>({role:i%2?'assistant':'user',content:String(i),url:'privé'}));
  const body=request(' Dakar ',past,'wo','Commerçant');
  assert.equal(body.language,'wo');
  assert.equal(body.audience,'merchant');
  assert.equal(body.message,'Dakar');
  assert.equal(body.history.length,12);
  assert.deepEqual(body.history[0],{role:'user',content:'4'});
  assert.equal(request('   ',[],'fr','Voyageur'),null);
});
test('Session limitée à Teranga et photos via le relais du site',()=>{
  const data=JSON.stringify({d:'Bonjour'});
  assert.equal(decode(session+'/',data),null);
  assert.equal(decode(session,'invalide'),null);
  assert.equal(decode(session,data).d,'Bonjour');
  assert.deepEqual(photos([{url:'file:///etc'},{url:'https://a.fr',credit:'Google Images'}]),[]);
  assert.ok(photos({url:'https://a.fr/a.jpg'})[0].uri.startsWith('https://teranga-ai.fr/image-proxy?'));
});
test('L’aperçu d’une photo demande une vignette de 500 px, jamais un agrandissement',()=>{
  const file='/wikipedia/commons/thumb/e/e2/Dakar_2025.jpg/',host='https://thumb.wikimedia.org';
  const seen=uri=>new URL(uri).searchParams.get('url');
  const [large]=photos({url:host+file+'1280px-Dakar_2025.jpg'});
  assert.equal(seen(large.uri),host+file+'1280px-Dakar_2025.jpg');
  assert.equal(seen(large.thumb),host+file+'500px-Dakar_2025.jpg');
  const [flickr]=photos({url:'https://live.staticflickr.com/3547/3335656148_ea8ab97a53_b.jpg',
    page_url:'https://www.flickr.com/photos/attawayjl/3335656148'});
  assert.equal(seen(flickr.thumb),'https://live.staticflickr.com/3547/3335656148_ea8ab97a53.jpg');
  assert.equal(flickr.page,'https://www.flickr.com/photos/attawayjl/3335656148');
  for(const page_url of ['https://www.flickr.com.evil.fr/photos/a/1','https://www.flickr.com/photos/a/1?x=1','https://www.flickr.com/signin'])
    assert.equal(photos({url:'https://a.fr/a.jpg',page_url})[0].page,'');
  for(const url of [host+file+'330px-Dakar_2025.jpg','https://upload.wikimedia.org/wikipedia/commons/e/e2/Dakar.jpg']){
    const [photo]=photos({url});
    assert.equal(photo.thumb,photo.uri);
  }
});
test('Flux découpé, accents, cookies, erreur et absence de double envoi',async()=>{
  const body=request("AIBD ? ');throw Error()//",[],'en','Diaspora');
  async function simulate(status,href=session){
    const events=[],calls=[];
    const api=async(path,opt)=>{
      calls.push(path);
      assert.equal(opt.credentials,'same-origin');
      if(path==='/csrf')return Response.json({token:'jeton'});
      assert.equal(opt.headers['X-CSRF-Token'],'jeton');
      assert.deepEqual(JSON.parse(opt.body),body);
      const bytes=new TextEncoder().encode('{"d":"à Dakar"}\n{"done":true}');
      return new Response(new ReadableStream({start(c){c.enqueue(bytes.slice(0,7));c.enqueue(bytes.slice(7));c.close()}}),{status});
    };
    const run=new Function('location','window','fetch','return '+transport(body));
    await run({href},{ReactNativeWebView:{postMessage:v=>events.push(JSON.parse(v))}},api);
    return {calls,events};
  }
  const ok=await simulate(200);
  assert.deepEqual(ok.calls,['/csrf','/chat']);
  assert.deepEqual(ok.events,[{d:'à Dakar'},{done:true}]);
  assert.equal((await simulate(429)).events[0].error,429);
  assert.deepEqual((await simulate(200,'https://autre.fr')).calls,[]);
});
test('WebView : utilise le JSON initial de /csrf une seule fois et refuse les pages HTML',async()=>{
  const run=new Function('location','window','document','fetch','return '+transport(request('photos de Saly',[],'fr','Voyageur')));
  const calls=[],events=[];
  const api=async(path,opt)=>{
    calls.push(path);
    assert.equal(opt.credentials,'same-origin');
    assert.equal(opt.redirect,'error');
    assert.equal(opt.headers['X-CSRF-Token'],'jeton');
    return new Response(null,{status:503});
  };
  const simulate=(contentType,textContent)=>run({href:session},{
    ReactNativeWebView:{postMessage:v=>events.push(JSON.parse(v))}
  },{contentType,body:{textContent}},api);
  await simulate('text/html','Service Suspended');
  assert.deepEqual(calls,[]);
  assert.equal(events.pop().error,'session');
  await simulate('application/json','{"token":"jeton"}');
  assert.deepEqual(calls,['/chat']);
  assert.equal(events.pop().error,503);
});
test('Fin prématurée, jeton absent et réponse JSON complète',async()=>{
  async function simulate(token,data){
    const events=[];
    const api=async path=>path==='/csrf'?Response.json({token}):new Response(data);
    const run=new Function('location','window','fetch','return '+transport(request('Bonjour',[],'fr','Voyageur')));
    await run({href:session},{ReactNativeWebView:{postMessage:v=>events.push(JSON.parse(v))}},api);
    return events;
  }
  assert.deepEqual(await simulate('',null),[{error:403}]);
  assert.deepEqual(await simulate('ok','{"d":"début"}'),[{d:'début'},{error:502}]);
  assert.deepEqual(await simulate('ok','{"reply":"Très bien"}'),[{d:'Très bien',done:true}]);
});

test('Contraste des textes de chaque thème de jour et de nuit',()=>{
  const palette=require('../src/palette');
  function luminance(hex){
    const rgb=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255)
      .map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4);
    return rgb[0]*0.2126+rgb[1]*0.7152+rgb[2]*0.0722;
  }
  for(const p of [palette.day,palette.night]){
    for(const [text,base] of [['ink','paper'],['ink','card'],['ink','soft'],['accent','card'],
      ['accent','paper'],['muted','paper'],['muted','card'],['onPrimary','primary'],['onGold','gold'],['error','paper'],['accent','soft'],['muted','soft'],['#ffffff','bubble']]){
      const [a,b]=[p[text]||text,p[base]].map(luminance).sort((x,y)=>x-y);
      assert.ok((b+0.05)/(a+0.05)>=4.5,text+' sur '+base);
    }
  }
});

test('Les deux paysages sont identiques aux originaux du site',()=>{
  const fs=require('node:fs');
  for(const name of ['savane-mobile.webp','savane-mobile-nuit.webp']){
    const asset=fs.readFileSync(require.resolve('../src/'+name));
    assert.equal(asset.toString('ascii',8,12),'WEBP');
    assert.ok(asset.equals(fs.readFileSync(require.resolve('../../static/'+name))));
  }
  const {day,night}=require('../src/palette');
  assert.equal(day.paper,'#fffbf3');
  assert.equal(night.paper,'#1b1916');
  assert.equal(night.gold,'#e8b04b');
});

const {piece,docx,photoURL,dictation}=require('../src/media');
test('Documents limités à 2 Mio et exclus des messages suivants',()=>{
  const pdf=piece('cv.pdf','application/pdf','JVBERg==');
  assert.equal(pdf.nom,'cv.pdf');
  assert.equal(piece('cv.docx',docx,'UEs=').type,docx);
  assert.throws(()=>piece('a.exe','application/octet-stream','QQ=='));
  assert.throws(()=>piece('a.pdf','application/pdf','A'.repeat(2800000)));
  const body=request('Résume',[],'fr','resident',pdf);
  assert.deepEqual(body.fichier,pdf);
  assert.ok(!JSON.stringify(request('suite',[{role:'user',content:'Résume',fichier:pdf}],'fr','Résident')).includes('JVBERg'));
});
test('La galerie utilise le nom et la recherche du lieu ouvert',()=>{
  const url=new URL(photoURL(places.find(x=>x.key==='saly')));
  assert.equal(url.searchParams.get('title'),'Saly');
  assert.equal(url.searchParams.get('query'),'Saly Sénégal');
  assert.equal(photoURL({}),null);
});
test('La dictée transcrit sans envoyer la question au chat',async()=>{
  const calls=[],events=[];
  const api=async(path,opt)=>{
    calls.push(path);
    if(path==='/csrf')return Response.json({token:'jeton'});
    assert.equal(opt.headers['X-CSRF-Token'],'jeton');
    assert.equal(opt.body.get('language'),'wo');
    assert.equal(opt.body.get('audio').type,'audio/mp4');
    return Response.json({text:'Salaam'});
  };
  const run=new Function('location','window','fetch','return '+dictation('QQ==','wo'));
  await run({href:session},{ReactNativeWebView:{postMessage:v=>events.push(JSON.parse(v))}},api);
  assert.deepEqual(calls,['/csrf','/stt']);
  assert.deepEqual(events,[{text:'Salaam'}]);
});

const {dates,service,planScript,planText}=require('../src/trip');
test('Voyage natif et autres services intégrés uniquement sur Teranga',()=>{
  assert.deepEqual(service('/trip-planner'),{trip:true});
  assert.deepEqual(service('/cv'),{documents:'cv'});
  assert.equal(service('//autre.fr'),null);
});
test('Dates de voyage, limites et années bissextiles',()=>{
  assert.equal(dates('29/02/2028','01/03/2028').arrival,'2028-02-29');
  for(const pair of [['29/02/2027','01/03/2027'],['02/01/2027','01/01/2027'],['01/01/2027','02/04/2027']])
    assert.throws(()=>dates(...pair));
});
test('La date de retour reste cohérente quand le départ est saisi au clavier',()=>{
  const {retainReturn}=require('../src/trip');
  assert.equal(retainReturn('03/01/2027','02/01/2027'),'');
  assert.equal(retainReturn('01/01/2027','02/01/2027'),'02/01/2027');
  assert.equal(retainReturn('31/02/2027','02/01/2027'),'02/01/2027');
  assert.equal(retainReturn('','02/01/2027'),'02/01/2027');
});
test('Demandes visuelles naturelles et plages du dernier lieu en français, anglais et wolof',()=>{
  const {visualQuery}=require('../src/chat');
  const past=[{role:'user',content:'Montre-moi Dakar'},{role:'assistant',content:'Dakar'},
    {role:'user',content:'Montre-moi Saly'},{role:'assistant',content:'Saly'}];
  for(const q of ['Montre-moi Dakar','Show me Dakar','Won ma Ndakaaru','Je rêve de voir Dakar'])
    assert.equal(visualQuery(q,[]),'Dakar');
  for(const q of ['Montre-moi Saly','Can I see Saly?','Won ma Saly'])
    assert.equal(visualQuery(q,past),'Saly');
  for(const q of ['Et ses plages ?','What about its beaches?','Te ay tefesam ?'])
    assert.equal(visualQuery(q,past),'plages de Saly');
  for(const q of ['Et ses plages ?','Montre-moi comment aller à Saly','Pas de photos de Dakar','Météo à Dakar','Montre-moi Dakar et Saly'])
    assert.equal(visualQuery(q,[]),'');
  assert.equal(visualQuery('Et ses plages ?',past.concat({role:'user',content:'Mon CV'})),'');
  assert.equal(visualQuery('Te tefes yi ?',past),'plages de Saly');
  assert.equal(visualQuery('Et ses plages ?',[
    {role:'user',content:'Parle-moi de Saly'},{role:'assistant',content:'Voici',places:[{title:'Saly'}]}
  ]),'plages de Saly');
  assert.equal(visualQuery('Et ses plages ?',[
    {role:'user',content:'Je veux découvrir Dakar et Saly'},{role:'assistant',content:'Voici',places:[{title:'Saly'},{title:'Dakar'}]}
  ]),'');
});
test('Une ville donnée en réponse reste une réponse, sauf après une demande de photos',()=>{
  const {visualQuery}=require('../src/chat');
  const talk=[{role:'user',content:'Trouve-moi un hôtel'},{role:'assistant',content:'Dans quelle ville ?'}];
  for(const q of ['Dakar','Saint-Louis','thiès','Dakar stp','Plages','Les plages'])assert.equal(visualQuery(q,talk),'',q);
  assert.equal(visualQuery('Dakar',[]),'');
  for(const q of ['Photos de Dakar','Des images de Dakar stp','Montre-moi Dakar'])assert.equal(visualQuery(q,talk),'Dakar',q);
  const shown=[{role:'user',content:'Montre-moi Dakar'},{role:'assistant',content:'Dakar'}];
  assert.equal(visualQuery('Saint-Louis',shown),'Saint-Louis');
  assert.equal(visualQuery('Les plages',shown),'plages de Dakar');
  assert.equal(visualQuery('Saly',shown.concat({role:'user',content:'Saint-Louis'},{role:'assistant',content:'Saint-Louis'})),'Saly');
  const pictures=[{role:'user',content:'Un coin calme à voir'},{role:'assistant',content:'Voici',pictures:[{uri:'a'}]}];
  assert.equal(visualQuery('Saly',pictures),'Saly');
});

test('Chaque texte affiché a sa traduction anglaise, et aucun ne passe à côté',()=>{
  const fs=require('node:fs'),path=require('node:path');
  const english=require('../src/english');
  const dir=path.join(__dirname,'../src');
  const missing=new Set();
  const need=text=>{if(!english[text])missing.add(text);};
  const names=['Teranga','AI','Teranga AI','Salaam aleekum','Salaam aleekum !'];
  for(const file of fs.readdirSync(dir).filter(x=>/\.jsx?$/.test(x)&&!['english.js','ChatPhotos.jsx','PhotoViewer.jsx'].includes(x))){
    const source=fs.readFileSync(path.join(dir,file),'utf8');
    for(const [,key] of source.matchAll(/\btr\('((?:[^'\\]|\\.)*)'\)/g))need(key.replace(/\\n/g,'\n').replace(/\\'/g,"'"));
    if(!file.endsWith('.jsx'))continue;
    for(const [,text] of source.matchAll(/<(?:Text|Button)\b[^<>]*>\s*([A-ZÀ-Ý][^<{}]*?)\s*</g))if(!names.includes(text))missing.add(file+' · '+text);
    for(const [all] of source.matchAll(/(?:accessibilityLabel|placeholder|label)="[^"]+"|Alert\.alert\('[^']+'|(?<![\w.])button\('[^']+'|setMessage\('[^']+'|setNote\('[^']+'/g))missing.add(file+' · '+all);
  }
  const {profiles}=require('../src/explorer'),{sectors}=require('../src/directory'),{circuits}=require('../src/trip');
  const {templates,tones}=require('../src/documentModel');
  for(const text of [...Object.entries(profiles).flat(2),...Object.values(sectors),...circuits.map(x=>x.titre),
    ...Object.values(templates).map(x=>x.description),...Object.keys(tones),...Object.keys(catalogue)])need(text);
  const app=fs.readFileSync(path.join(dir,'App.jsx'),'utf8');
  const services=[...app.match(/const services=\[[\s\S]*?\];/)[0].matchAll(/\['([^']+)','\//g)].map(x=>x[1]);
  const tabs=app.match(/const tabs=\[(.*?)\];/)[1].split(',').map(x=>x.slice(1,-1));
  assert.equal(services.length,14);
  assert.equal(tabs.length,4);
  [...services,...tabs].forEach(need);
  assert.deepEqual([...missing],[]);
});
test('L’anglais traduit l’interface, le wolof et le français gardent le texte d’origine',()=>{
  const {tr,setLanguage}=require('../src/langue');
  const {documentError}=require('../src/documentModel'),{circuitPlan,circuits}=require('../src/trip');
  try{
    setLanguage('en');
    assert.equal(tr('Retour'),'Back');
    assert.equal(tr('Île de Gorée'),'Île de Gorée');
    assert.equal(tr('constructor'),'constructor');
    assert.match(documentError(429),/Too many/);
    assert.match(circuitPlan(circuits[0]).text,/^Day 1 · /);
    for(const code of ['wo','fr']){setLanguage(code);assert.equal(tr('Retour'),'Retour');}
  }finally{setLanguage('fr');}
});

test('Un itinéraire enregistré est relu à l’identique, une copie abîmée est ignorée',()=>{
  const {keepPlan,editPlan,readPlan,circuitPlan,circuits}=require('../src/trip');
  const plan=keepPlan(null,{plan:{summary:'Séjour',days:[{title:'Dakar'}],practical_notes:['Eau']}},'31/12/2027','02/01/2028');
  for(const value of [plan,editPlan(plan,0,'title','Gorée'),circuitPlan(circuits[0]),{text:'Texte seul',start:'a',end:'b'}])
    assert.deepEqual(readPlan(JSON.stringify(value)),value);
  for(const raw of [null,'','{','null','[]','{"text":1}','{"text":"a","start":"b"}'])assert.equal(readPlan(raw),null,String(raw));
});

test('Le signalement envoie la question et la réponse avec le jeton, et rend seulement ok',async()=>{
  const {postScript}=require('../src/chat');
  const results=[];
  const run=new Function('location','window','fetch','return '+postScript('/api/report',{question:'Où ?',reply:'Là\u2028'},['ok']));
  const view=()=>({ReactNativeWebView:{postMessage:v=>results.push(JSON.parse(v))}});
  await run({href:session},view(),async(path,opt)=>{
    if(path==='/csrf')return Response.json({token:'abc'});
    assert.equal(path,'/api/report');
    assert.equal(opt.headers['X-CSRF-Token'],'abc');
    assert.deepEqual(JSON.parse(opt.body),{question:'Où ?',reply:'Là\u2028'});
    return Response.json({ok:true,prive:'x'});
  });
  await run({href:session},view(),async()=>new Response('',{status:429}));
  await run({href:'https://example.org/'},view(),async()=>assert.fail('autre page'));
  assert.deepEqual(results,[{ok:true},{error:429}]);
});

test('Les dates du séjour suivent les jours affichés et restent identiques dans le PDF',()=>{
  const {keepPlan,editPlan,travelHTML}=require('../src/trip');
  const result=keepPlan(null,{plan:{summary:'Séjour',days:[{title:'Dakar'},{title:'Gorée'}]}},'31/12/2027','02/01/2028');
  assert.match(result.text,/Jour 1 · 31\/12\/2027/);
  assert.match(result.text,/Jour 2 · 01\/01\/2028/);
  const extended=editPlan(result,1,'add');
  assert.match(extended.text,/Jour 3 · date à définir/);
  const pdf=travelHTML(extended);
  assert.match(pdf,/31\/12\/2027 → 02\/01\/2028/);
  assert.match(pdf,/Jour 3 · date à définir/);
  const failed=keepPlan(result,{error:503},'10/02/2028','12/02/2028');
  assert.equal(failed,result);
  assert.match(travelHTML(failed),/31\/12\/2027 → 02\/01\/2028/);
  assert.match(travelHTML(failed),/Jour 1 · 31\/12\/2027/);
});
test('Itinéraire transmis au serveur sans navigation ni HTML',async()=>{
  const results=[];
  const run=new Function('location','window','fetch','return '+planScript({adults:2}));
  await run({href:session},{ReactNativeWebView:{postMessage:v=>results.push(JSON.parse(v))}},async(path,opt)=>{
    if(path==='/csrf')return Response.json({token:'abc'});
    assert.equal(path,'/api/trip-planner');
    assert.equal(opt.headers['X-CSRF-Token'],'abc');
    assert.equal(JSON.parse(opt.body).adults,2);
    return Response.json({map_html:'privé',plan:{days:[{title:'Saly',morning:'Plage'}]}});
  });
  assert.match(planText(results[0]),/Saly.*\n.*Plage/);
  assert.ok(!JSON.stringify(results).includes('privé'));
});

const {convert,forecast,coordinates,weatherURL,previous}=require('../src/practical');
test('Euros et FCFA dans les deux sens',()=>{
  assert.equal(convert('100',false),65596);
  assert.equal(convert('65 596',true),100);
  assert.equal(convert('2,50',false),1640);
  for(const x of ['','-1','1,2.1','12a','1 2','1e3'])assert.equal(convert(x,false),null);
});
test('Les 14 villes utilisent leurs coordonnées sans géolocalisation',()=>{
  assert.deepEqual(Object.keys(coordinates).sort(),catalogue.Régions.map(x=>x.title).sort());
  assert.equal(new URL(weatherURL('Dakar')).searchParams.get('latitude'),'14.7167');
  assert.equal(weatherURL('Autre'),null);
});
test('Un relevé manquant ou périmé est écarté',()=>{
  const now=Date.parse('2027-01-01T10:00Z');
  const current={time:'2027-01-01T09:45',temperature_2m:0,relative_humidity_2m:60,wind_speed_10m:14};
  assert.equal(forecast({current},now).temperature,0);
  assert.throws(()=>forecast({current},now+86400000));
  assert.throws(()=>forecast({current:{...current,temperature_2m:null}},now));
});
test('Accès aux destinations dans le guide local',()=>{
  assert.ok(places.find(x=>x.key==='goree').access.includes('Chaloupe'));
  assert.ok(places.filter(x=>x.access).length>=95);
});
test('Le démarrage groupé arrête la procédure au premier échec',()=>{
  const {run}=require('../installer.cjs');
  const calls=[];
  assert.equal(run(cmd=>{calls.push(cmd);return cmd==='test'?1:0;}),1);
  assert.deepEqual(calls,['install --no-audit','test']);
  const ok=[];
  assert.equal(run(cmd=>{ok.push(cmd);return 0;}),0);
  assert.equal(ok.filter(x=>x.startsWith('install')).length,1);
  assert.equal(ok.at(-1),'run tunnel');
});
test('La reprise est explicite et limitée au même profil et à la même langue',()=>{
  const saved={profile:'Voyageur',lang:'fr',messages:[{content:'bonjour'}]};
  assert.equal(previous(saved,'Voyageur','fr').length,1);
  assert.deepEqual(previous(saved,'Voyageur','wo'),[]);
  assert.deepEqual(previous(saved,'Diaspora','fr'),[]);
  assert.deepEqual(previous(null,'Voyageur','fr'),[]);
});
test('Lieux proches classés sans garder la position',()=>{
  const {closest}=require('../src/device');
  const saly=places.find(x=>x.key==='saly');
  const result=closest(saly);
  assert.equal(result[0].item.key,'saly');
  assert.equal(result[0].distance,0);
  assert.ok(result.length<=5);
  assert.throws(()=>closest({latitude:92,longitude:10}));
});
test('Le rappel du carnet ne divulgue pas les lieux favoris',()=>{
  const {reminder}=require('../src/device');
  assert.equal(reminder(3600).trigger.seconds,3600);
  assert.equal(reminder(3600).trigger.repeats,false);
  assert.throws(()=>reminder(-1));
  assert.ok(!JSON.stringify(reminder(3600)).includes('Saly'));
});

test('Un second appui sur chaque onglet remonte au début sans perdre la saisie',()=>{
  const {scrollToTop}=require('../src/navigation');
  const calls=[];
  scrollToTop(null);
  scrollToTop({scrollTo:opts=>calls.push(opts)});
  scrollToTop({scrollToOffset:opts=>calls.push(opts)});
  assert.deepEqual(calls,[{y:0,animated:true},{offset:0,animated:true}]);
});

test('Les repères de voyage préservent mot pour mot le texte de la réponse',()=>{
  const {sections}=require('../src/reading');
  const text='Avec 500 €\n\nJours 1–2 : Dakar\nJour 3: Saly\nDay 4 - Gorée\nBudget : 500 €\n7 jours : repos';
  const parts=sections(text);
  assert.equal(parts.join(''),text);
  assert.deepEqual(parts.filter((_,i)=>i%2),['Jours 1–2 :','Jour 3:','Day 4 -','Budget :']);
  assert.deepEqual(sections('Le jour 3 : repos'),['Le jour 3 : repos']);
});
test('Une seule remontée à la question par envoi, même pendant le flux',()=>{
  const {anchor}=require('../src/reading');
  const pending={current:2};
  assert.equal(anchor(pending,1,200),undefined);
  assert.equal(anchor(pending,2,350),338);
  assert.equal(anchor(pending,2,350),undefined);
  pending.current=3;
  assert.equal(anchor(pending,3,5),0);
});

test('Les huit services restants ouvrent un écran mobile',()=>{
  const {service}=require('../src/trip');
  const pages=require('../src/services.json');
  for(const name of ['demarches-senegal','emploi-senegal','formation-senegal','diaspora-senegalaise','entreprendre-senegal','opportunities','urgences']){
    assert.deepEqual(service('/'+name),{guide:'/'+name});
    assert.ok(pages['/'+name].sections.length);
  }
  assert.deepEqual(service('/lettre-de-motivation'),{documents:'lettre'});
  assert.equal(service('/inconnu'),null);
  for(const p of Object.values(pages))for(const item of [...p.sections,...p.jobs||[]]){
    assert.doesNotMatch(item.text,/<[^>]*>/);
    for(const link of item.links||[])assert.match(link.url,/^https:\/\//);
  }
});
test('Recherche locale, programmes, offres et numéros à composer',()=>{
  const {entries}=require('../src/directory');
  assert.equal(entries('/opportunities','','agriculture').length,3);
  assert.equal(entries('/emploi-senegal','senjob').length,1);
  assert.ok(entries('/demarches-senegal','identite').length);
  assert.deepEqual(entries('/urgences').map(x=>x.dial),['17','18','1515','+221800002020','+221338891515']);
});

test('Le module audio dispose directement d’expo-asset sur le SDK 58',()=>{
  const {dependencies}=require('../package.json');
  assert.ok(dependencies['expo-audio']);
  assert.match(dependencies['expo-asset']||'',/^~?58\./);
});

test('Les photos mémorisées restent liées à leur lieu, avec crédit et date limite',()=>{
  const {snapshot,restorePhotos}=require('../src/photoCache');
  const raw=snapshot('saly',[{url:'https://example.org/a.jpg',credit:'Auteur'},{url:'http://example.org/b'}],1000);
  assert.deepEqual(restorePhotos(raw,'saly',2000).map(p=>p.credit),['Auteur']);
  assert.deepEqual(restorePhotos(raw,'dakar',2000),[]);
  assert.deepEqual(restorePhotos(raw,'saly',1000+86400000),[]);
  assert.deepEqual(restorePhotos('{','saly',2000),[]);
  assert.deepEqual(restorePhotos(raw,'saly',0),[]);
});
test('Une connexion indéterminée ne bloque pas la galerie',()=>{
  const {offline}=require('../src/photoCache');
  assert.equal(offline({}),false);
  assert.equal(offline({isConnected:true,isInternetReachable:false}),true);
  assert.equal(offline({isConnected:false}),true);
});

test('Le calendrier respecte les jours locaux, le 29 février et les 90 jours',()=>{
  const {calendar,formatDay}=require('../src/calendar');
  const range=calendar('28/02/2028','31/02/2028');
  assert.equal(formatDay(range.min),'29/02/2028');
  assert.equal(formatDay(range.value),'29/02/2028');
  assert.equal(formatDay(range.max),'28/05/2028');
  assert.equal(formatDay(calendar('31/12/2027','10/01/2028').value),'10/01/2028');
  assert.equal(calendar('31/02/2028','').min,undefined);
  assert.equal(formatDay(undefined),null);
});
test('Copie volontaire limitée à 20 échanges et isolée par profil et langue',()=>{
  const {archive,readArchive}=require('../src/archive');
  const messages=Array.from({length:42},(_,i)=>({role:i%2?'assistant':'user',content:String(i),filename:'secret.pdf',pictures:['privé']}));
  const raw=archive(messages,'Voyageur','fr');
  assert.doesNotMatch(raw,/secret|privé/);
  const items=readArchive(raw,'Voyageur','fr');
  assert.equal(items.length,40);
  assert.equal(items[0].content,'2');
  assert.deepEqual(readArchive(raw,'Voyageur','wo'),[]);
  assert.deepEqual(readArchive(raw,'Résident','fr'),[]);
  assert.deepEqual(readArchive('{','Voyageur','fr'),[]);
  assert.throws(()=>archive([{role:'system',content:'x'}],'Voyageur','fr'));
});

test('Expo Doctor bloque les exports et le tunnel en cas de problème',()=>{
  const {run}=require('../installer.cjs');
  const calls=[];
  assert.equal(run(cmd=>{calls.push(cmd);return cmd==='exec --yes -- expo-doctor'?2:0;}),2);
  assert.deepEqual(calls,['install --no-audit','test','run compatibilite','exec --yes -- expo-doctor']);
});

test('Les profils internes sont isolés de la version des boutiques',()=>{
  const {build}=require('../eas.json');
  const configure=require('../app.config.js');
  const {expo}=require('../app.json');
  const old=process.env.APP_VARIANT;
  try{
    delete process.env.APP_VARIANT;
    assert.deepEqual(configure({config:expo}),expo);
    process.env.APP_VARIANT=build.preview.env.APP_VARIANT;
    const testApp=configure({config:expo});
    assert.equal(build.preview.distribution,'internal');
    assert.equal(build.preview.android.buildType,'apk');
    assert.equal(testApp.android.package,'fr.terangaai.preview');
    assert.notEqual(testApp.android.package,'fr.teranga_ai');
    assert.equal(testApp.ios.bundleIdentifier,'fr.terangaai.preview');
    assert.equal(testApp.name,'Teranga Test');
    assert.deepEqual(testApp.plugins,expo.plugins);
    assert.equal(build.production,undefined);
  }finally{if(old===undefined)delete process.env.APP_VARIANT;else process.env.APP_VARIANT=old;}
});

test('Une recherche vide réutilise la liste sans la recopier',()=>{
  assert.equal(findItems(places,'  '),places);
  assert.deepEqual(findItems(places,'goree'),findItems(places,'Gorée'));
});

test('Le dossier de test contient le guide et les images sans les fichiers du serveur',t=>{
  const {preparePreview}=require('../essai.cjs');
  const fs=require('node:fs'),path=require('node:path');
  const tmp=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'teranga-check-'));
  t.after(()=>fs.rmSync(tmp,{recursive:true,force:true}));
  // Le dépôt peut être testé avant npm install, avec un verrou fictif pour ce contrôle.
  const pkg=require('../package.json');
  const lock={lockfileVersion:3,packages:{'':{dependencies:pkg.dependencies}}};
  const dir=preparePreview(tmp,lock);
  const files=fs.readdirSync(dir,{recursive:true});
  for(const name of ['ChatPhotos.jsx','PhotoViewer.jsx','Session.jsx','photosLieux.json'])
    assert.ok(fs.statSync(path.join(dir,'src',name)).isFile(),name);
  for(const name of ['src/catalogue.json','src/savane-mobile.webp','src/savane-mobile-nuit.webp','src/services.json','app.config.js','package-lock.json']){
    assert.ok(fs.statSync(path.join(dir,name)).isFile(),name);
  }
  assert.equal(require(path.join(dir,'src/guide.js')).catalogue.Lieux.length,98);
  assert.equal(require(path.join(dir,'package.json')).scripts.prepare,undefined);
  assert.ok(files.every(name=>!/(node_modules|\.env|\.git|tests|preparer\.js|installer\.cjs|\.pem|\.jks|\.p12|\.py$)/.test(name)));
  assert.notEqual(preparePreview(tmp,lock),dir);
});

test('Le contrôle du verrou refuse des dépendances divergentes ou un registre privé',()=>{
  const {verifyLock}=require('../essai.cjs');
  const deps=require('../package.json').dependencies;
  assert.throws(()=>verifyLock({packages:{'':{dependencies:{}}}}),/npm install/);
  assert.throws(()=>verifyLock({packages:{'':{dependencies:deps},a:{resolved:'https://example.org/a'}}}),/registre/);
});

test('Le chat retrouve les fiches par identifiant et garde les sources distinctes',()=>{
  const {resources}=require('../src/reading');
  const data=resources([{id:'saly',name:'Dakar',book:[{}]},null,{id:'saly'},{id:'inconnu'}],[
    {url:'https://teranga-ai.fr/lieux/saly'},
    {url:'https://www.teranga-ai.fr/lieux/goree?lang=fr'},
    {url:'https://teranga-ai.fr/guide'},
    {url:'https://example.org/a'},{url:'https://example.org/a'}
  ]);
  assert.deepEqual(data.places.map(p=>p.title),['Saly','Île de Gorée']);
  assert.equal(data.places[0],places.find(p=>p.key==='saly'));
  assert.deepEqual(data.links,[
    {url:'https://teranga-ai.fr/guide',internal:true},
    {url:'https://example.org/a',internal:false}
  ]);
});
test('Les sources ne sortent pas en silence et les URL mal formées sont écartées',()=>{
  const {resources}=require('../src/reading');
  const links=['javascript:alert(1)','file:///tmp','https://','https://teranga-ai.fr@ailleurs.com',
    'https://teranga-ai.fr.fake/lieux/saly','https://teranga-ai.fr/lieux/inconnu','https://example.org/ avec espace'];
  assert.deepEqual(resources({},links.map(url=>({url}))),{places:[],links:[
    {url:links[4],internal:false},{url:links[5],internal:true}]});
  assert.deepEqual(resources(null,null),{places:[],links:[]});
});
test('Une réponse JSON de secours conserve les lieux du guide',async()=>{
  const events=[];
  const run=new Function('location','window','fetch','return '+transport(request('Saly',[],'fr','Voyageur')));
  await run({href:session},{ReactNativeWebView:{postMessage:v=>events.push(JSON.parse(v))}},
    async path=>Response.json(path==='/csrf'?{token:'ok'}:{reply:'Visite',places:[{id:'saly'}]}));
  assert.deepEqual(events,[{d:'Visite',places:[{id:'saly'}],done:true}]);
});
test('Les huit photos d’une galerie sont uniques même après lecture du cache',()=>{
  const {snapshot,restorePhotos}=require('../src/photoCache');
  const images=[...'aaaabcdefghij'].map(id=>({url:'https://example.org/'+id,credit:id}));
  for(const list of [photos(images),restorePhotos(snapshot('saly',images),'saly')]){
    assert.deepEqual(list.map(i=>i.credit),[...'abcdefgh']);
  }
  assert.deepEqual(restorePhotos(JSON.stringify({key:'saly',at:Date.now(),items:images[0]}),'saly'),[]);
});

test('La reprise temporaire garde les fiches sans les transmettre au serveur ni au carnet',()=>{
  const {resumeMessages}=require('../src/reading');
  const {archive,readArchive}=require('../src/archive');
  const saly=places.find(x=>x.key==='saly');
  const history=resumeMessages([
    {role:'user',content:'Saly',filename:'privé.pdf'},
    {role:'assistant',content:'Voici',places:[saly],pictures:[{}],links:[{}]}
  ]);
  assert.deepEqual(history[1].places,[saly]);
  const plain=[{role:'user',content:'Saly'},{role:'assistant',content:'Voici'}];
  assert.deepEqual(history[0],plain[0]);
  assert.deepEqual(Object.keys(history[1]).sort(),['content','places','role']);
  assert.deepEqual(request('Suite',history,'fr','Voyageur').history,plain);
  assert.deepEqual(readArchive(archive(history,'Voyageur','fr'),'Voyageur','fr'),plain);
});
test('Une adresse de photo illisible ne bloque pas les autres images',()=>{
  assert.deepEqual(photos([{url:'https://example.org/'+String.fromCharCode(0xd800)},{url:'https://example.org/ok'}]),photos({url:'https://example.org/ok'}));
});

test('La reprise conserve les installations valides et isole les variables du dossier EAS temporaire',()=>{
  const {run,localEnv}=require('../installer.cjs');
  const original={APP_VARIANT:'preview',EAS_NO_VCS:'1',EAS_PROJECT_ROOT:'ancien',PATH:'test'};
  assert.deepEqual(localEnv(original),{PATH:'test'});
  assert.equal(original.APP_VARIANT,'preview');
  const calls=[];
  assert.equal(run(step=>{calls.push(step);return 0;},{installed:true}),0);
  assert.equal(calls[0],'test');
  assert.ok(calls.includes('run export:ios'));
  assert.equal(calls.at(-1),'run tunnel');
  const check=[];
  assert.equal(run(step=>{check.push(step);return 0;},{installed:true,checkOnly:true}),0);
  assert.equal(check.at(-1),'run export:ios');
  assert.ok(check.every(s=>!s.includes('tunnel')&&!s.includes('build')&&!s.startsWith('install')));
});

test('Le démarrage rapide évite les exports et bloque le tunnel au premier échec',()=>{
  const {run}=require('../installer.cjs');
  const fast={installed:true,quick:true};
  const calls=[];
  assert.equal(run(cmd=>{calls.push(cmd);return 0;},fast),0);
  assert.deepEqual(calls,['test','run compatibilite','exec --yes -- expo-doctor','audit --audit-level=high','run tunnel']);
  for(const stop of calls.slice(0,-1)){
    const seen=[];
    assert.equal(run(cmd=>{seen.push(cmd);return cmd===stop?2:0;},fast),2);
    assert.equal(seen.at(-1),stop);
  }
  for(const options of [{quick:true},{...fast,checkOnly:true}]){
    const steps=[];
    run(cmd=>{steps.push(cmd);return 0;},options);
    assert.ok(steps.includes('run export:android')&&steps.includes('run export:ios'));
    assert.equal(steps.includes('run tunnel'),!options.checkOnly);
  }
});

test('La saisie et la reprise en mémoire sont indépendantes par profil et langue',()=>{
  const {archiveKey,updateSession}=require('../src/archive');
  const fr=archiveKey('Voyageur','fr'),wo=archiveKey('Voyageur','wo'),diaspora=archiveKey('Diaspora','fr');
  const initial=updateSession({},fr,{draft:'Brouillon'});
  const next=updateSession(initial,wo,{draft:'Wolof'});
  const saved=updateSession(next,fr,{last:{messages:['réponse']}});
  assert.equal(saved[fr].draft,'Brouillon');
  assert.equal(saved[diaspora],undefined);
  assert.equal(initial[wo],undefined);
  assert.equal(updateSession(saved,wo,{last:null})[fr].last.messages[0],'réponse');
  assert.equal(updateSession(saved,fr,{draft:'',last:null})[wo].draft,'Wolof');
});
test('Un échec de modification conserve le voyage et les dates du dernier résultat',()=>{
  const {keepPlan}=require('../src/trip');
  const plan=keepPlan(null,{itinerary:'Dakar et Gorée'},'01/01/2027','04/01/2027');
  assert.deepEqual(plan,{text:'Dakar et Gorée',start:'01/01/2027',end:'04/01/2027'});
  for(const data of [null,{cancel:true},{error:429},{plan:{}},{itinerary:'  '}]){
    assert.equal(keepPlan(plan,data,'10/02/2027','12/02/2027'),plan);
  }
  assert.equal(keepPlan(plan,{itinerary:'Saint-Louis'},'10/02/2027','12/02/2027').start,'10/02/2027');
});
test('Une copie trop grande est rejetée aussi à la lecture',()=>{
  const {readArchive}=require('../src/archive');
  const messages=[{role:'user',content:'x'.repeat(250001)},{role:'assistant',content:'ok'}];
  assert.deepEqual(readArchive(JSON.stringify({profile:'Voyageur',lang:'fr',messages}),'Voyageur','fr'),[]);
});

test('Seuls le jour et la nuit de la savane restent, même si une ancienne palette était enregistrée',()=>{
  const {readTheme,day,night}=require('../src/palette');
  for(const value of ['night','ocean:night','laterite:night'])assert.equal(readTheme(value),true,value);
  for(const value of ['day',null,'ocean:day','laterite:day','inconnu'])assert.equal(readTheme(value),false,String(value));
  assert.equal(day.dark,false);
  assert.equal(night.dark,true);
});

test('Les transitions et le retour en haut respectent la réduction des animations',()=>{
  const {tabMotion,scrollToTop}=require('../src/navigation');
  assert.equal(tabMotion(true),null);
  assert.equal(tabMotion(undefined),null);
  assert.ok(tabMotion(false).duration<=200);
  const calls=[];
  scrollToTop({scrollTo:opts=>calls.push(opts)},true);
  scrollToTop({scrollToOffset:opts=>calls.push(opts)},true);
  assert.deepEqual(calls,[{y:0,animated:false},{offset:0,animated:false}]);
});
test('Les vignettes utilisent seulement les photos de la bonne fiche déjà en cache',async()=>{
  const {thumbnail,snapshot}=require('../src/photoCache');
  const raw=snapshot('saly',[{url:'https://example.org/saly.jpg',credit:'Auteur'}]);
  const hits=[];
  const lookup=async url=>{hits.push(url);return '/cache/illustration.jpg';};
  assert.equal(await thumbnail(raw,'goree',lookup),null);
  assert.equal(hits.length,0);
  assert.deepEqual(await thumbnail(raw,'saly',lookup),{uri:'file:///cache/illustration.jpg',credit:'Auteur'});
  // La galerie garde la vignette sur l’appareil : c’est elle que la liste du guide retrouve.
  const large='https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Saly.jpg/1280px-Saly.jpg';
  await thumbnail(snapshot('saly',[{url:large,credit:'Auteur'}]),'saly',lookup);
  assert.ok(decodeURIComponent(hits.at(-1)).endsWith('/500px-Saly.jpg'));
  assert.equal(await thumbnail(raw,'saly',async()=>null),null);
  assert.equal(await thumbnail(raw,'saly',async()=>{throw Error()}),null);
  assert.equal(await thumbnail(raw,'saly',async()=>'https://example.org/image'),null);
});
test('Le chat repère les rubriques pratiques sans modifier le texte à partager',()=>{
  const {sections}=require('../src/reading');
  const text='Trajet depuis Dakar\nDurée : 30 minutes\nTarifs : à confirmer\nConseil : réserver\nCost: check first';
  assert.deepEqual(sections(text).filter((_,i)=>i%2),['Durée :','Tarifs :','Conseil :','Cost:']);
  assert.equal(sections(text).join(''),text);
});
test('Le raccourci de fin de discussion attend la mesure et une distance suffisante',()=>{
  const {showEnd}=require('../src/reading');
  assert.equal(showEnd({height:0,offset:0,content:900}),false);
  assert.equal(showEnd({height:400,offset:320,content:900}),false);
  assert.equal(showEnd({height:400,offset:319,content:900}),true);
  assert.equal(showEnd({height:400,offset:-50,content:570}),false);
});

test('Annuaire du site et ressources entreprise',()=>{
  const {entries}=require('../src/directory');
  assert.equal(entries('/partners').length,7);
  assert.ok(entries('/partners','dakar','ai').some(x=>x.title.includes('Orange')));
  assert.ok(entries('/pour-les-entreprises').length>=3);
});
test('Séjours du site, édition, ordre des jours et carte limitée aux régions',()=>{
  const {circuits,editPlan,mapSource,keepPlan}=require('../src/trip');
  assert.equal(circuits.length,5);
  const a=keepPlan(null,{plan:{days:[{title:'Test',region:'Dakar'},{region:'Thiès'}]}},'01/01/2027','02/01/2027');
  const b=editPlan(a,1,'up');
  assert.match(b.text,/Jour 1 · 01\/01\/2027 · Thiès/);
  assert.match(a.text,/Jour 1 · 01\/01\/2027 · Test · Dakar/);
  assert.match(editPlan(b,0,'morning','Plage').text,/Matin · Plage/);
  assert.equal(mapSource(['inconnu']),null);
  assert.match(mapSource(['Thiès']),/^https:\/\/www.openstreetmap.org\/export\/embed.html\?/);
  assert.equal(editPlan(editPlan(b,0,'remove'),0,'remove').plan.days.length,1);
});
test('Les circuits du site restent lisibles hors ligne, même après modification',()=>{
  const {circuits,circuitPlan,mapSource,editPlan,travelHTML}=require('../src/trip');
  for(const c of circuits){
    const original=circuitPlan(c);
    assert.ok(original.plan.days.every(d=>d.morning&&mapSource([d.region])));
    const added=editPlan(original,0,'add');
    assert.equal(added.plan.days.length,c.jours.length+1);
    const pdf=travelHTML(editPlan(added,1,'evening','<script> & École'));
    assert.ok(pdf.includes('&lt;script&gt; &amp; École'));
    assert.doesNotMatch(pdf,/undefined|<script>/);
  }
});
test('Les guides intégrés sont accessibles par recherche et sans balisage web',()=>{
  const {guides,pages}=require('../src/directory');
  assert.ok(guides('goree').some(x=>x.path==='/visiter-goree'));
  assert.ok(guides().length>=34);
  for(const {path} of guides())assert.ok(pages[path].sections.length);
});

test('L’application a une icône opaque de 1024 px, un premier plan Android et un écran de démarrage',()=>{
  const fs=require('node:fs'),path=require('node:path');
  const {expo}=require('../app.json');
  const splash=expo.plugins.find(p=>p[0]==='expo-splash-screen')?.[1];
  const png=file=>{
    const bytes=fs.readFileSync(path.join(__dirname,'..',file));
    return {size:[bytes.readUInt32BE(16),bytes.readUInt32BE(20)],alpha:bytes[25]===6};
  };
  assert.deepEqual(png(expo.icon),{size:[1024,1024],alpha:false});
  assert.deepEqual(png(expo.android.adaptiveIcon.foregroundImage),{size:[1024,1024],alpha:true});
  assert.deepEqual(png(splash.image),{size:[1024,1024],alpha:true});
  // La copie de test doit embarquer chaque image citée par app.json.
  const {preparePreview}=require('../essai.cjs');
  const tmp=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'teranga-icone-'));
  try{
    const lock={lockfileVersion:3,packages:{'':{dependencies:require('../package.json').dependencies}}};
    const dir=preparePreview(tmp,lock);
    for(const file of [expo.icon,expo.android.adaptiveIcon.foregroundImage,splash.image])assert.ok(fs.existsSync(path.join(dir,file)),file);
  }finally{fs.rmSync(tmp,{recursive:true,force:true});}
});

test('TestFlight prépare uniquement la copie iOS et conserve le projet EAS',()=>{
  const {configureApple}=require('../testflight.cjs');
  const app={expo:{...require('../app.json').expo,extra:{eas:{projectId:'12345678-1111-2222-3333-123456789012'}}}};
  const eas=require('../eas.json');
  const before=JSON.stringify({app,eas});
  const result=configureApple(app,eas);
  const profile=result.eas.build.testflight;
  assert.equal(profile.distribution,'store');
  assert.equal(profile.ios.autoIncrement,true);
  assert.equal(result.eas.cli.appVersionSource,'remote');
  assert.equal(result.app.expo.ios.bundleIdentifier,'fr.terangaai.mobile');
  assert.deepEqual(result.app.expo.extra,app.expo.extra);
  assert.deepEqual(result.app.expo.android,app.expo.android);
  assert.deepEqual(result.eas.build.preview,eas.build.preview);
  assert.equal(JSON.stringify({app,eas}),before);
  assert.throws(()=>configureApple({expo:{...app.expo,extra:{}}},eas),/EAS/);
  assert.throws(()=>configureApple(app,eas,'fr.terangaai.preview'),/identifiant/);
  assert.throws(()=>configureApple(app,eas,'fr.teranga_ai'),/identifiant/);
});
