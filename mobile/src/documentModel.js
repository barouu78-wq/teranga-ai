const {session}=require('./chat');
const clean=value=>typeof value==='string'?value.trim():'';
const list=value=>Array.isArray(value)?value:[];
const join=(parts,sep='\n\n')=>parts.map(clean).filter(Boolean).join(sep);
const section=(label,text)=>clean(text)&&label+'\n'+clean(text);
const extras=[['formation','Formation'],['competences','Compétences'],['langues','Langues']];

function fileOnly(form){
  return !!form.fichier&&!clean(form.parcours)&&extras.every(([key])=>!clean(form[key]));
}

function career(mode,form,ai){
  const fields=mode==='cv'?extras:[['precision','Points à mettre en avant']];
  const parts=[form.parcours,...fields.map(([key])=>form[key])].map(clean);
  const parcours=join([parts[0],...fields.map(([key,label])=>section(label,form[key]))],'\n');
  if(ai){
    if(!(mode==='cv'&&form.fichier)&&Array.from(mode==='cv'?parts.join(''):parts[0]).length<20)
      throw Error('Décris ton parcours en au moins 20 caractères.');
    if(Array.from(parcours).length>6000)
      throw Error('Raccourcis ton parcours et ses rubriques pour rester sous 6 000 caractères, titres compris.');
  }else if(!parcours){
    throw Error(form.fichier?'Sans IA, le fichier ne sera pas lu. Ajoute une formation ou une expérience.':'Ajoute ton parcours, une formation, une compétence ou une langue.');
  }
  return parcours;
}

function manualLetter(form){
  if(!form.guide){
    if(!clean(form.corps))throw Error('Écris le texte de ta lettre pour la prévisualiser sans IA.');
    return clean(form.corps);
  }
  if(!clean(form.motivation))throw Error('Explique pourquoi ce poste t’intéresse.');
  if(!clean(form.exemple))throw Error('Ajoute un exemple concret de ton parcours.');
  const sentence=value=>{
    const text=clean(value);
    return !text||/[.!?…»]$/.test(text)?text:text+'.';
  };
  return join([sentence(form.motivation),sentence(form.exemple),sentence(form.disponibilite),
    'Je me tiens à votre disposition pour un entretien.']);
}

// Conserver seulement les champs qui identifient la candidature, jamais le fichier.
function applicationContext(mode,form){
  return JSON.stringify([form.nom,form.contact,form.poste,form.offre,mode==='lettre'?form.entreprise:''].map(clean));
}

function saveDraft(previous,target,value){
  const next={...previous,[target]:{...value,original:value.text}};
  const cv=previous.cv;
  if(target==='cv'&&cv?.letter&&!previous.lettre&&cv.letter!==value.letter){
    next.lettre={text:cv.letter,original:cv.letter,notes:cv.notes,context:cv.context,origin:'cv'};
  }
  return next;
}

function validateForm(mode,form,ai){
  if(!clean(form.nom))throw Error('Indique ton prénom et ton nom.');
  if(!clean(form.poste))throw Error('Indique le poste visé.');
  if(!ai&&mode==='lettre')manualLetter(form);
  else career(mode,form,ai);
}

function documentScript(mode,form){
  const letter=mode==='lettre';
  const offre=clean(form.offre);
  const body={
    poste:clean(form.poste),parcours:career(mode,form,true),offre,
    ...(!letter&&form.fichier?{fichier:form.fichier}:{}),
    ...(letter?{entreprise:clean(form.entreprise),type:offre?'offre':'spontanee'}:{})
  };
  return `(async function(){
    if(location.href!==${JSON.stringify(session)}||window.documentStarted)return;
    window.documentStarted=true;
    const emit=x=>window.ReactNativeWebView.postMessage(JSON.stringify(x));
    try{
      const opt={credentials:'same-origin',cache:'no-store',redirect:'error'};
      const csrf=await fetch('/csrf',opt);
      if(!csrf.ok)return emit({error:csrf.status});
      const {token}=await csrf.json();
      if(!token)return emit({error:403});
      const res=await fetch('/api/${letter?'lettre':'cv'}',{...opt,method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':token},
        body:${JSON.stringify(JSON.stringify(body))}});
      if(!res.ok)return emit({error:res.status});
      try{emit(await res.json());}
      catch{emit({error:'invalid'});}
    }catch{emit({error:'network'});}
  })()`;
}

const empty='Réponse incomplète. Réessaie ou rédige ton document sans IA.';
function draft(mode,form,result){
  const header=join([form.nom,form.contact],'\n');
  const poste=clean(form.poste);
  if(mode==='lettre'){
    const body=clean(result===undefined?manualLetter(form):result?.corps);
    if(!body)throw Error(result===undefined?'Écris le texte de ta lettre.':empty);
    const date=new Date().toLocaleDateString('fr-FR',{year:'numeric',month:'long',day:'numeric'});
    const type=clean(form.offre)?'Candidature':'Candidature spontanée';
    return join([header,clean(form.entreprise)||result?.employeur,date,'Objet : '+type+' au poste de '+poste,
      'Madame, Monsieur,',body,
      'Je vous prie d’agréer, Madame, Monsieur, mes salutations distinguées.',form.nom]);
  }
  if(result===undefined){
    career('cv',form,false);
    return join([header,poste,section('Parcours',form.parcours),...extras.map(([key,label])=>section(label,form[key]))]);
  }
  const line=parts=>join(parts,' · ');
  const content=join([
    section('Profil',result?.profil),
    section('Expérience',join(list(result?.experiences).map(e=>join([
      line([e?.poste,e?.employeur,e?.lieu,e?.dates]),
      ...list(e?.taches).map(clean).filter(Boolean).map(t=>'– '+t)],'\n')))),
    section('Formation',join(list(result?.formations).map(f=>line([f?.diplome,f?.etablissement,f?.dates])),'\n')),
    section('Compétences',join(list(result?.competences),', ')),
    section('Langues',join(list(result?.langues),', '))
  ]);
  if(!content)throw Error(empty);
  return join([header,clean(result.titre)||poste,content]);
}

function documentError(status){
  switch(status){
    case 'network':return 'Connexion interrompue. Vérifie le réseau ou prépare ton document sans IA.';
    case 'invalid':return 'Réponse illisible. Ton brouillon précédent reste disponible si tu en avais un.';
    case 400:return 'Vérifie ton parcours, ton annonce et le format du fichier joint.';
    case 401:case 403:return 'Session expirée. Relance la rédaction pour ouvrir une nouvelle session.';
    case 413:return 'Le fichier est trop volumineux. Choisis un fichier de 2 Mo maximum.';
    case 429:return 'Trop de demandes. Réessaie plus tard.';
    case 'timeout':return 'Délai dépassé. Vérifie ta connexion avant de réessayer.';
    case 503:return 'L’IA est momentanément indisponible. Tu peux continuer sans IA.';
    default:return 'Rédaction indisponible. Réessaie ou continue sans IA.';
  }
}

function documentResult(mode,form,data){
  if(!data||data.error)throw Error(documentError(data?.error));
  const result=data[mode];
  if(!result)throw Error(empty);
  return {
    text:draft(mode,form,result),
    notes:join([result.alerte,...list(result.a_verifier),...list(result.manque)],'\n'),
    letter:mode==='cv'&&clean(result.lettre)?draft('lettre',{...form,entreprise:''},{corps:result.lettre}):null
  };
}

const tones={prune:'#64365c',sapin:'#115347',indigo:'#283e78',brique:'#903e29',encre:'#20242a'};
function storedDraft(value){
  if(typeof value?.text!=='string'||!value.text.trim()||value.text.length>100000)return null;
  return {text:value.text,style:Object.hasOwn(templates,value.style)?value.style:'teranga',
    tone:Object.hasOwn(tones,value.tone)?value.tone:''};
}
// Variantes imprimables à partir des styles du site. Une colonne pour les textes corrigés.
function variant(label,color,description,css){
  return {label,color,description,css:'header::first-line,h2,.poste,.objet{color:'+color+'}'+css};
}
const siteStyles={
  sobre:variant('Sobre','#0f6a43','Titres verts et filets fins','header{border-color:#0f6a43}h2{border:0;border-bottom:1px solid #ddd;padding:0 0 4pt}'),
  campus:variant('Campus','#115e59','Formation en premier pour les stages et débuts de carrière','header{padding:10pt;background:#e2f5ee;border:0;border-top:5pt solid #115e59}h2{border:0;border-bottom:1pt solid #8cc4b6}'),
  parcours:variant('Parcours','#183853','Expériences soulignées par une frise','header{border-left:6pt solid #f7ac45;border-bottom:none;padding-left:12pt}h2+p{border-left:2pt solid #183853;padding-left:12pt}'),
  signature:variant('Signature','#752540','Initiales et titres bordeaux','header{border-color:#752540}header::first-line,h2{font-family:Georgia,serif}.mono{float:left;padding:8pt;margin-right:10pt;background:#752540;color:white;border-radius:50% 50% 4pt 4pt;font:italic 16pt Georgia}'),
  moderne:variant('Moderne','#795200','Anthracite et doré','header{border-top:7pt solid #14110d;padding-top:10pt;border-color:#14110d #14110d #e8b04b}h2{background:#f8eed7;padding:5pt;border:0}'),
  minimal:variant('Minimal','#454545','Titres fins et espacés','header,h2{border:none}header::first-line{font-weight:500;letter-spacing:-.4pt}h2{font-size:10pt;letter-spacing:2pt}'),
  creatif:variant('Créatif','#5b2a86','Dégradé violet et corail','header{border:0;padding-top:16pt;background:linear-gradient(120deg,#5b2a86,#e05a47) top/100% 7pt no-repeat}h2{border:0;border-left:4pt solid #e05a47;padding:0 6pt}'),
  baobab:variant('Baobab','#a2462b','Brun et terre cuite','header{border-bottom:4pt solid #a2462b}header::first-line{color:#4a2a1a}h2{border:0;padding:5pt;background:#faede2}'),
  elegant:variant('Élégant','#1d2b4f','Bleu marine et or fin','header{border:1pt solid #c9a24d;padding:12pt}header::first-line{font:normal 21pt Georgia,serif}h2{border:0;border-bottom:1pt solid #c9a24d;padding:0 0 4pt}'),
  'passe-partout':variant('Passe-partout','#111111','Noir et blanc sur une seule colonne','body{font-family:Arial,sans-serif}header{border-bottom:1px solid #111}header::first-line{font-size:16pt}h2{border:0;font-size:11pt;letter-spacing:.6pt;padding:0}'),
  sahel:variant('Sahel','#23305e','Indigo et jaune sable','header{border-left:8pt solid #23305e;border-bottom:0;padding:12pt;background:#f6ecd9}h2{border:0;border-bottom:2pt solid #e9c46a;padding:0 0 4pt}')
};
const templates={
  ...siteStyles,
  atlas:{color:'#283e78',label:'Atlas',description:'En-tête encadré et titres espacés',css:`
    header{border:1.5pt solid #283e78;padding:12pt;border-radius:6pt}
    header::first-line,h2,.poste,.objet{color:#283e78}
    h2{border:0;letter-spacing:1pt;padding:0}
    .poste,.objet{border-left:3pt solid currentColor;padding-left:9pt}`},
  teranga:{color:'#0c3836',label:'Teranga',description:'Titres verts et filet doré',css:''},
  classique:{color:'#222222',label:'Classique',description:'Noir et blanc, en-tête centré',css:`
    body{font-family:Georgia,"Times New Roman",serif;font-size:12pt;color:#111}
    header{text-align:center;border-bottom:1pt solid #222}
    header,header::first-line,h2,.poste,.objet{color:#111}
    .poste{text-align:center}h2{border:0;padding:0;font-size:13pt}`},
  ocean:{color:'#135b85',label:'Océan',description:'En-tête bleu et rubriques soulignées',css:`
    header{border:0;border-top:4pt solid #135b85;padding-top:10pt}
    header::first-line,h2,.poste,.objet{color:#135b85}
    h2{border:0;border-bottom:1pt solid #91baca;padding:0 0 4pt;letter-spacing:.5pt}`},
  argile:{color:'#903e29',label:'Argile',description:'Titres en terre cuite et typographie à empattements',css:`
    header{border:0;border-bottom:1pt solid #903e29}
    header::first-line,h2,.poste,.objet{font-family:Georgia,serif;color:#903e29}
    h2{border:0;border-left:3pt solid #903e29;padding:0 0 0 8pt;font-size:13pt}`},
  compact:{color:'#183e63',label:'Compact',description:'Espacements réduits pour un parcours détaillé',css:`
    @page{margin:14mm}
    body{font-size:10.5pt;line-height:1.32}
    header{border:0;border-left:3pt solid #234d76;padding:0 0 0 10pt;margin-bottom:8pt}
    header::first-line,h2,.poste,.objet{color:#183e63}
    header::first-line{font-size:16pt}.poste{font-size:13pt}
    h2{margin:8pt 0 3pt;padding:0;border:none;font-size:11pt}
    p{margin-bottom:6pt}.objet{margin:12pt 0}`}
};

function documentHTML(text,mode='cv',template='teranga',screen=false,{tone,portrait}={}){
  const color=Object.hasOwn(tones,tone)?tones[tone]:null;
  const hasPhoto=mode==='cv'&&typeof portrait==='string'&&portrait.length<=500000&&/^\/9j\/[A-Za-z0-9+/]+={0,2}$/.test(portrait);
  const photo=hasPhoto?'<img alt="" width="90" height="90" src="data:image/jpeg;base64,'+portrait+'">':'';
  const style=Object.hasOwn(templates,template)?templates[template]:templates.teranga;
  const escaped=text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\r\n?/g,'\n');
  const blocks=escaped.split(/(\n{2,})/);
  if(mode==='cv'&&template==='campus'){
    const training=blocks.findIndex(b=>b.startsWith('Formation\n'));
    const work=blocks.findIndex(b=>/^(Expérience|Parcours)\n/.test(b));
    if(work>0&&training>work) [blocks[training],blocks[work]]=[blocks[work],blocks[training]];
  }
  const initials=text.trim().split('\n')[0].split(/\s+/).slice(0,2).map(w=>Array.from(w)[0]).join('').replace(/[^\p{L}]/gu,'').toUpperCase();
  const badge=template==='signature'&&!hasPhoto&&initials?'<span class="mono">'+initials+'</span>':'';
  const body=blocks.map((block,i)=>{
    if(i%2)return block.length>2?'<div>'+block.slice(2)+'</div>':'';
    if(!i&&blocks.length>1)return '<header>'+block+'</header>';
    if(mode==='cv'){
      const match=/^(Profil|Expérience|Formation|Compétences|Langues|Parcours)\n/.exec(block);
      if(match)return '<h2>'+match[1]+'</h2><p>'+block.slice(match[0].length)+'</p>';
      if(i===2)return '<p class="poste">'+block+'</p>';
    }else{
      if(block.startsWith('Objet :'))return '<p class="objet">'+block+'</p>';
      if(i===blocks.length-1&&i>0)return '<p class="signature">'+block+'</p>';
      if(/^\d{1,2} \S+ \d{4}$/.test(block))return '<p class="date">'+block+'</p>';
    }
    return '<p>'+block+'</p>';
  }).join('');
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
    ${screen?'<meta name="viewport" content="width=794">':''}
    <style>@page{size:A4;margin:18mm}
    *{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
    body{margin:0;color:#212a2a;font:11pt/1.45 Arial,sans-serif;overflow-wrap:anywhere;white-space:pre-wrap}
    header{border-bottom:2pt solid #ba8429;color:#344949;padding-bottom:9pt;margin-bottom:12pt;break-after:avoid}
    header::first-line{font-size:19pt;font-weight:bold;color:#0c3836}
    h2,.poste,.objet{color:#0c3836;break-after:avoid;font-weight:bold}
    h2{border-top:1px solid #cedad7;padding-top:7pt;font-size:12pt;margin:14pt 0 5pt}
    .poste{font-size:15pt}.objet{margin:20pt 0 15pt}.date,.signature{text-align:right}
    .signature{break-before:avoid;font-weight:bold}
    p{margin:0 0 10pt;orphans:3;widows:3}
    ${style.css}
    ${color?'header,header::first-line,h2,.poste,.objet{color:'+color+';border-color:'+color+'}':''}
    ${hasPhoto?'img{float:right;object-fit:cover;border-radius:50%;margin:0 0 6pt 12pt}header{min-height:76pt;break-inside:avoid}':''}
    ${screen?'html{background:#e2e4e6}body{background:white;margin:10px;padding:55px;min-height:1100px}':''}
    </style></head><body>${badge}${photo}${body}</body></html>`;
}
module.exports={storedDraft,tones,fileOnly,saveDraft,applicationContext,templates,documentScript,draft,documentHTML,documentResult,documentError,validateForm};
