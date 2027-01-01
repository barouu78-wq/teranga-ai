const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {session}=require('../src/chat');
const {documentScript,draft,documentHTML}=require('../src/documentModel.js');
const form={nom:'Saliou',contact:'Dakar',poste:'Comptable',entreprise:'Société',offre:'',parcours:'Stage en comptabilité de 6 mois.'};

test('Le PDF échappe le texte et garde les accents et les sauts de ligne',()=>{
  const html=documentHTML('École & stages\n<img src=x>');
  assert.ok(html.includes('<h1>École &amp; stages</h1>')&&html.includes('<li>&lt;img src=x&gt;</li>'));
  assert.ok(documentHTML('Awa\n\nVente\n\nProfil\nLigne une\nLigne deux').includes('Ligne une<br>Ligne deux'));
  assert.ok(!html.includes('<img'));
});
test('Le CV local ne contient aucune annonce, la lettre inclut la signature',()=>{
  const cv=draft('cv',{...form,offre:'confidentielle'});
  assert.ok(cv.includes(form.parcours)&&!cv.includes('confidentielle'));
  const lettre=draft('lettre',form,{corps:'Mon texte.'});
  assert.match(lettre,/Société[\s\S]*Comptable[\s\S]*Mon texte.[\s\S]*Saliou$/);
});
test('Les remarques de relecture restent hors du CV',()=>{
  const cv=draft('cv',form,{experiences:[{poste:'Stagiaire',taches:['Saisie']}],formations:[{diplome:'BTS'}],langues:['Wolof'],a_verifier:['Durée ?']});
  assert.match(cv,/Stagiaire[\s\S]*Saisie[\s\S]*BTS[\s\S]*Wolof/);
  assert.ok(!cv.includes('Durée'));
  assert.throws(()=>draft('cv',form,{}));
});
test('La demande IA garde les coordonnées sur le téléphone et utilise le jeton de session',async()=>{
  for(const mode of ['cv','lettre']){
    const calls=[];
    const offre='Annonce " ; throw 1; //';
    const script=documentScript(mode,{...form,offre});
    await vm.runInNewContext(script,{window:{ReactNativeWebView:{postMessage(){}}},location:{href:session},
      fetch:async(url,options)=>{calls.push({url,options});return {ok:true,json:async()=>({token:'test'})};}});
    assert.deepEqual(calls.map(c=>c.url),['/csrf','/api/'+mode]);
    const options=calls[1].options;
    assert.equal(options.headers['X-CSRF-Token'],'test');
    const data=JSON.parse(options.body);
    assert.deepEqual(data,{poste:form.poste,parcours:form.parcours,offre,...(mode==='lettre'?{entreprise:form.entreprise,type:'offre'}:{})});
  }
});
test('La pièce jointe peut remplacer le récit du CV et reste exclue de la lettre',async()=>{
  const fichier={nom:'test.pdf',type:'application/pdf',donnees:'YWJj'};
  for(const mode of ['cv','lettre']){
    let body;
    await vm.runInNewContext(documentScript(mode,{...form,parcours:mode==='cv'?'':form.parcours,fichier}),{
      window:{ReactNativeWebView:{postMessage(){}}},location:{href:session},
      fetch:async(url,opt)=>{if(opt.body)body=JSON.parse(opt.body);return {ok:true,json:async()=>({token:'test'})};}});
    assert.deepEqual(body.fichier,mode==='cv'?fichier:undefined);
  }
});

const {documentResult,documentError,validateForm}=require('../src/documentModel');
test('La lettre locale utilise le texte dédié et jamais le récit du CV',()=>{
  const text=draft('lettre',{...form,corps:'Je souhaite rejoindre votre équipe.'});
  assert.match(text,/Je souhaite rejoindre votre équipe/);
  assert.doesNotMatch(text,/Stage en comptabilité/);
  assert.throws(()=>draft('lettre',form),/lettre/);
  assert.match(text,/Candidature spontanée/);
  assert.doesNotMatch(draft('lettre',{...form,offre:'Offre test',corps:'Mon texte.'}),/spontanée/);
});
test('Un CV local peut présenter une formation sans expérience professionnelle',()=>{
  const data={...form,parcours:'',formation:'BTS gestion',competences:'Excel',langues:'Wolof'};
  validateForm('cv',data,false);
  const text=draft('cv',data);
  assert.match(text,/Formation\nBTS gestion[\s\S]*Compétences\nExcel[\s\S]*Langues\nWolof/);
  assert.doesNotMatch(text,/Parcours|undefined/);
  assert.throws(()=>validateForm('cv',{...form,parcours:'',fichier:{}},false),/fichier/i);
  assert.throws(()=>validateForm('lettre',{...form,parcours:'',fichier:{}},true),/parcours/);
});
test('La lettre fournie avec le CV reste séparée et récupérable sans nouvel appel',()=>{
  const data={...form,offre:'Offre',entreprise:''};
  const result=documentResult('cv',data,{cv:{titre:'Comptable',profil:'Profil de test',lettre:'Une lettre unique.',a_verifier:['Durée ?']}});
  assert.ok(result.text.includes('Profil de test'));
  assert.doesNotMatch(result.text,/Une lettre|Durée/);
  assert.match(result.notes,/Durée/);
  assert.match(result.letter,/Madame, Monsieur,[\s\S]*Une lettre unique.[\s\S]*Saliou$/);
  assert.doesNotMatch(result.letter,/Durée|Profil de test/);
  assert.throws(()=>documentResult('cv',data,{cv:{experiences:[{}]}}));
});
test('Les erreurs de rédaction distinguent fichier, quota, session et délai',()=>{
  assert.match(documentError(413),/fichier/i);
  assert.match(documentError(429),/demandes/i);
  assert.match(documentError(403),/session/i);
  assert.match(documentError('timeout'),/délai/i);
});
test('Les précisions du CV sont envoyées uniquement pour le CV, sans coordonnées',async()=>{
  for(const mode of ['cv','lettre']){
    let payload;
    const script=documentScript(mode,{...form,formation:'BTS',competences:'Excel',langues:'Wolof',corps:'Confidentiel'});
    await vm.runInNewContext(script,{window:{ReactNativeWebView:{postMessage(){}}},location:{href:session},
      fetch:async(url,opt)=>{if(opt.body)payload=JSON.parse(opt.body);return {ok:true,json:async()=>({token:'test'})};}});
    assert.equal(payload.parcours.includes('Wolof'),mode==='cv');
    assert.doesNotMatch(JSON.stringify(payload),/Saliou|Dakar|Confidentiel/);
  }
  assert.throws(()=>documentScript('cv',{...form,parcours:'a'.repeat(6000),formation:'BTS'}),/6 000/);
});
test('Les PDF structurent les rubriques du CV et la lettre sans injecter de HTML',()=>{
  const cv=documentHTML(draft('cv',{...form,formation:'CAP <test>'}),'cv');
  const letter=documentHTML(draft('lettre',{...form,corps:'Une lettre <script>.'}),'lettre');
  assert.match(cv,/<h2>Formation<\/h2>/);
  assert.match(cv,/CAP &lt;test&gt;/);
  assert.match(letter,/<p class="ob">Objet : Candidature/);
  assert.match(letter,/<p class="si">[^<]+<\/p><\/main>/);
  assert.ok(!letter.includes('<script>'));
  for(const doc of [cv,letter])assert.match(doc,/size:A4/);
});

const six=['corniche','kedougou','saloum','manjak','goree','plateau'];
const words=html=>html.split('<body>')[1].replace(/<br>|<[^>]+>/g,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&').split(/[\s·,;:()–-]+/).filter(Boolean);
test('Six modèles distincts, sans adresse externe, et un nom inconnu revient au premier',()=>{
  const {templates}=require('../src/documentModel');
  assert.deepEqual(Object.keys(templates),six);
  const text='Saliou\nDakar\n\nComptable\n\nFormation\nBTS & stage <script>';
  for(const mode of ['cv','lettre']){
    const pages=six.map(id=>documentHTML(text,mode,id));
    assert.equal(new Set(pages).size,6);
    for(const html of pages){
      assert.match(html,/BTS &amp; stage &lt;script&gt;/);
      assert.match(html,/default-src 'none'; img-src data:; font-src data:/);
      assert.doesNotMatch(html,/<script|https?:|url\((?!data:font)/);
    }
    for(const name of ['</style><script>','constructor',undefined,null])assert.equal(documentHTML(text,mode,name),pages[0]);
  }
  for(const id of six){
    assert.match(templates[id].color,/^#[a-f0-9]{6}$/i);
    assert.ok(require('node:fs').statSync(require.resolve('../src/cv-'+id+'.png')).size<30000,id);
  }
});
test('Aucun mot du CV ne disparaît, même quand sa forme est imprévue',()=>{
  const samples=[draft('cv',{...form,parcours:'2022-2024 : Vendeur chez Exemple\nAccueil et caisse.\n\n* Inventaire\n• Livraison',formation:'BTS, Institut X, 2021\nBac G 2019',
      competences:'Excel (tableaux, graphiques); Word\nune phrase vraiment très longue qui décrit une habitude de travail en équipe',langues:'Français : courant, wolof - lu, anglais'}),
    'Awa\n\nVente\n\nRubrique libre\nUn texte\n\nExpérience\n\nFormation\n\nBTS\n\nLangues\nWolof\n\nAutre bloc','Awa','Awa\n\nVente\n\n– Une tâche seule\n\nParcours\n– Sans titre\nPoste · 2020'];
  for(const text of samples)for(const id of six){
    const found=words(documentHTML(text,'cv',id));
    for(const word of text.replace(/^[–•*-] /gm,'').split(/[\s·,;:()–-]+/).filter(Boolean))assert.ok(found.includes(word),id+' · '+word);
  }
});
test('Poste, lieu, dates et tâches sont séparés, sans deviner une date absente',()=>{
  const html=documentHTML('Awa\n\nVente\n\nExpérience\nVendeuse · Marché · Thiès · 2022 – 2024\n– Caisse\nStage · Accueil des clients','cv','saloum');
  assert.match(html,/<b>Vendeuse<\/b> <span>2022 – 2024<\/span><\/p><p class="l">Marché, Thiès<\/p><ul><li>Caisse<\/li>/);
  assert.match(html,/<b>Stage<\/b><\/p><p class="l">Accueil des clients<\/p>/);
});
test('Un CV court tient sur une page, un léger dépassement est réduit, un long CV garde des marges',()=>{
  const cv=n=>'Awa\nDakar\n\nVente\n\nExpérience\n'+Array.from({length:n},(_,i)=>'Poste '+i+' · Société · 2020\n– Accueil\n– Caisse').join('\n\n');
  const pages=Array.from({length:16},(_,i)=>documentHTML(cv(i+1),'cv','plateau'));
  const kind=html=>html.includes('0 0 14mm')?'longue':/zoom:0\.9/.test(html)?'réduite':'simple';
  assert.deepEqual([...new Set(pages.map(kind))],['simple','réduite','longue']);
  for(const html of pages)for(const [,zoom] of html.matchAll(/zoom:([\d.]+)/g))assert.ok(+zoom>=0.9);
  const screen=documentHTML(cv(16),'cv','plateau',true);
  assert.doesNotMatch(screen,/zoom:/);
  const ios=documentHTML(cv(16),'cv','plateau',false,{ios:true,pages:'plusieurs'});
  assert.match(ios,/@page\{size:A4;margin:0\}/);
  assert.doesNotMatch(ios,/min-height:1122/);
});

test('Lettre guidée hors ligne avec exemple concret et disponibilité facultative',()=>{
  const guided={...form,guide:true,corps:'Autre version',motivation:'Votre offre correspond à mon projet',exemple:'J’ai suivi les factures.',disponibilite:'Je suis disponible en mars.'};
  validateForm('lettre',guided,false);
  const letter=draft('lettre',guided);
  assert.match(letter,/Votre offre correspond à mon projet\.\n\nJ’ai suivi les factures\.\n\nJe suis disponible en mars\./);
  assert.doesNotMatch(letter,/Autre version|Stage en comptabilité/);
  assert.throws(()=>validateForm('lettre',{...guided,exemple:' '},false),/exemple/);
  assert.doesNotMatch(draft('lettre',{...guided,guide:false}),/factures/);
  assert.doesNotMatch(documentScript('lettre',guided),/factures|Autre version|disponible en mars/);
});

test('Les précisions IA restent limitées à la lettre et respectent le plafond',()=>{
  const data={...form,precision:'Mettre en avant la relation client'};
  assert.match(documentScript('lettre',data),/relation client/);
  assert.doesNotMatch(documentScript('cv',data),/relation client/);
  assert.throws(()=>documentScript('lettre',{...data,parcours:'x'.repeat(6000)}),/6 000/);
});

test('Une entreprise saisie dans une autre lettre ne contamine pas la lettre jointe au CV',()=>{
  const result=documentResult('cv',{...form,offre:'Nouveau poste'},{cv:{profil:'Profil',lettre:'Je vous propose ma candidature.'}});
  assert.doesNotMatch(result.letter,/Société/);
});

test('Les liens de candidature ouvrent un formulaire natif uniquement sur Teranga',()=>{
  const {resources}=require('../src/reading');
  const links=resources([],['https://teranga-ai.fr/cv?source=chat','https://www.teranga-ai.fr/lettre-de-motivation/#intro',
    'https://teranga-ai.fr/cv/autre','https://teranga-ai.fr.example.com/cv','https://teranga-ai.fr/go/cv'].map(url=>({url}))).links;
  assert.deepEqual(links.map(l=>l.documents),['cv','lettre',undefined,undefined,undefined]);
});

test('Les changements de candidature sont signalés sans recopier la pièce jointe',()=>{
  const {applicationContext}=require('../src/documentModel');
  const before=applicationContext('lettre',form);
  assert.notEqual(before,applicationContext('lettre',{...form,entreprise:'Autre'}));
  assert.notEqual(before,applicationContext('lettre',{...form,poste:'Autre'}));
  assert.equal(before,applicationContext('lettre',{...form,fichier:{donnees:'test'},poste:' Comptable '}));
  assert.equal(applicationContext('cv',form),applicationContext('cv',{...form,entreprise:'Autre'}));
  assert.notEqual(applicationContext('cv',form),applicationContext('cv',{...form,offre:'Autre'}));
});

test('Une coupure ou une réponse illisible ne provoque aucun second envoi',async()=>{
  for(const error of ['network','invalid',429,403]){
    let count=0;
    const messages=[];
    const context=vm.createContext({window:{ReactNativeWebView:{postMessage:v=>messages.push(JSON.parse(v))}},location:{href:session},
      fetch:async url=>{
        if(url==='/csrf')return {ok:true,json:async()=>({token:'test'})};
        count++;
        if(error==='network')throw Error('offline');
        return {ok:error==='invalid',status:error,json:async()=>{throw Error('json')}};
      }});
    const script=documentScript('lettre',form);
    await Promise.all([vm.runInContext(script,context),vm.runInContext(script,context)]);
    assert.equal(count,1);
    assert.deepEqual(messages,[{error}]);
  }
  assert.match(documentError('network'),/connexion/i);
  assert.match(documentError('invalid'),/illisible/i);
});

test('Remplacer un CV conserve la lettre jointe non ouverte et les corrections existantes',()=>{
  const {saveDraft}=require('../src/documentModel');
  const old={text:'CV initial',letter:'Lettre initiale',notes:'À vérifier',context:'ancienne offre'};
  const replacement={text:'Autre CV',context:'nouvelle offre'};
  const result=saveDraft({cv:old,lettre:null},'cv',replacement);
  assert.equal(result.lettre.text,old.letter);
  assert.equal(result.lettre.context,old.context);
  assert.equal(result.lettre.origin,'cv');
  assert.equal(result.cv.text,replacement.text);
  const lettre={original:old.letter,text:'Lettre corrigée'};
  assert.equal(saveDraft({cv:old,lettre},'cv',replacement).lettre,lettre);
  assert.equal(saveDraft({cv:old,lettre:null},'cv',{...old}).lettre,null);
});

test('CV joint seul ou avec saisie, le choix local dépend du texte et non du fichier',()=>{
  const {fileOnly}=require('../src/documentModel');
  const input={nom:'Test',poste:'Vente',fichier:{nom:'test.pdf'},parcours:'  '};
  assert.equal(fileOnly(input),true);
  assert.throws(()=>validateForm('cv',input,false),/fichier/i);
  assert.doesNotThrow(()=>validateForm('cv',input,true));
  assert.equal(fileOnly({...input,fichier:null}),false);
  for(const key of ['parcours','formation','competences','langues']){
    const filled={...input,[key]:'Exemple'};
    assert.equal(fileOnly(filled),false);
    assert.doesNotThrow(()=>validateForm('cv',filled,false));
    assert.doesNotMatch(draft('cv',filled),/test\.pdf/);
  }
});
test('Portrait local réservé au CV et choix de couleur borné',()=>{
  const text='Test\n\nVente';
  const options={portrait:'/9j/AAAA',tone:'prune'};
  for(const screen of [false,true]){
    const html=documentHTML(text,'cv','plateau',screen,options);
    assert.match(html,/data:image\/jpeg;base64,\/9j\/AAAA/);
    assert.match(html,/#64365c/);
    assert.doesNotMatch(documentHTML(text,'lettre','plateau',screen,options),/<img/);
    assert.equal(documentHTML(text,'cv','plateau',screen,{portrait:'" onerror="x',tone:'</style>'}),documentHTML(text,'cv','plateau',screen));
  }
  assert.doesNotMatch(documentScript('cv',{...form,...options}),/9j\/AAAA/);
});
test('Les copies temporaires sont ciblées sans toucher aux originaux ni aux PDF récents',()=>{
  const {pickerCopy,expiredExport}=require('../src/media');
  const root='file:///cache/';
  assert.ok(pickerCopy(root,root+'DocumentPicker/ab12-34.pdf'));
  for(const path of ['../test.pdf','DocumentPicker/../test.pdf','DocumentPicker/a%2fb.pdf','Documents/ab12-34.pdf'])
    assert.equal(pickerCopy(root,root+path),false);
  const now=1800000000000;
  assert.ok(expiredExport('CV-1799900000000.pdf',now));
  for(const name of ['CV-1800000000000.pdf','Lettre-1799999999999.pdf','autre.pdf','../CV-1799900000000.pdf'])
    assert.equal(expiredExport(name,now),false);
});

test('Les documents enregistrés avec un ancien modèle gardent leur texte et prennent un nouveau modèle',()=>{
  const {storedDraft}=require('../src/documentModel');
  const old='sobre campus parcours signature moderne teranga classique minimal creatif ocean baobab elegant passe-partout compact sahel atlas argile'.split(' ');
  for(const style of old){
    const data=storedDraft({text:'Mon texte',style,tone:'sapin'});
    assert.equal(data.text,'Mon texte');
    assert.ok(six.includes(data.style),style);
  }
  assert.equal(storedDraft({text:'a',style:'passe-partout'}).style,'plateau');
  assert.equal(storedDraft({text:'a',style:'manjak'}).style,'manjak');
});
test('Copie volontaire du résultat sans fichier, photo, offre ou contexte',()=>{
  const {storedDraft}=require('../src/documentModel');
  const data=storedDraft({text:'Texte corrigé',style:'saloum',tone:'prune',portrait:'privé',fichier:'privé',offre:'privé',context:'privé'});
  assert.deepEqual(data,{text:'Texte corrigé',style:'saloum',tone:'prune'});
  assert.equal(storedDraft({text:1}),null);
  assert.equal(storedDraft({text:'Test',style:'constructor'}).style,'corniche');
});

test('Le brouillon gardé exclut les fichiers et ne reprend que des valeurs connues',()=>{
  const {packDraft,readDraft}=require('../src/brouillon');
  const base={nom:'Awa',poste:'',guide:false,fichier:{nom:'cv.pdf',donnees:'SECRET'}};
  const drafts={cv:{text:'Mon CV',original:'Mon CV',origin:'cv',context:'[]',letter:null},lettre:null};
  const raw=packDraft({form:base,drafts,styles:{cv:'ocean',lettre:'teranga'},colors:{cv:'prune',lettre:''}});
  assert.doesNotMatch(raw,/SECRET|cv\.pdf/);
  const saved=readDraft(raw);
  assert.equal(saved.form.nom,'Awa');
  assert.equal(saved.drafts.cv.text,'Mon CV');
  assert.deepEqual(saved.styles,{cv:'corniche',lettre:'corniche'});
  assert.deepEqual(saved.colors,{cv:'prune',lettre:''});
  assert.equal(packDraft({form:{nom:'  ',guide:true},drafts:{cv:null,lettre:null},styles:{},colors:{}}),null);
  for(const bad of [null,'{','[]','null','{"form":3,"drafts":{"cv":"x"}}'])assert.equal(readDraft(bad),null);
  const odd=readDraft(JSON.stringify({form:{nom:'Awa',poste:4,intrus:'x'},drafts:{cv:{text:5}},styles:{cv:'inconnu'},colors:{cv:'constructor'}}));
  assert.deepEqual(odd.form,{nom:'Awa'});
  assert.equal(odd.drafts.cv,null);
  assert.deepEqual(odd.styles,{cv:'corniche',lettre:'corniche'});
  assert.deepEqual(odd.colors,{cv:'',lettre:''});
});
