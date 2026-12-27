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
