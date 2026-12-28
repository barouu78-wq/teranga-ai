const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {session}=require('../src/chat');
const {documentScript,draft,documentHTML}=require('../src/documentModel.js');
const form={nom:'Saliou',contact:'Dakar',poste:'Comptable',entreprise:'Société',offre:'',parcours:'Stage en comptabilité de 6 mois.'};

test('Le PDF échappe le texte et garde les accents et les sauts de ligne',()=>{
  const html=documentHTML('École & stages\n<img src=x>');
  assert.ok(html.includes('École &amp; stages\n&lt;img src=x&gt;'));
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
  assert.match(letter,/class="objet"/);
  assert.match(letter,/class="signature"/);
  assert.ok(!letter.includes('<script>'));
  for(const doc of [cv,letter])assert.match(doc,/size:A4/);
});
