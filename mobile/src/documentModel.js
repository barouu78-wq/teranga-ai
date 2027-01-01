const {postScript}=require('./chat');
const {templates,templateOf,renderDocument}=require('./cvModeles');
const {tr}=require('./langue');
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
      throw Error(tr('Décris ton parcours en au moins 20 caractères.'));
    if(Array.from(parcours).length>6000)
      throw Error(tr('Raccourcis ton parcours et ses rubriques pour rester sous 6 000 caractères, titres compris.'));
  }else if(!parcours){
    throw Error(form.fichier?tr('Sans IA, le fichier ne sera pas lu. Ajoute une formation ou une expérience.'):tr('Ajoute ton parcours, une formation, une compétence ou une langue.'));
  }
  return parcours;
}

function manualLetter(form){
  if(!form.guide){
    if(!clean(form.corps))throw Error(tr('Écris le texte de ta lettre pour la prévisualiser sans IA.'));
    return clean(form.corps);
  }
  if(!clean(form.motivation))throw Error(tr('Explique pourquoi ce poste t’intéresse.'));
  if(!clean(form.exemple))throw Error(tr('Ajoute un exemple concret de ton parcours.'));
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
  if(!clean(form.nom))throw Error(tr('Indique ton prénom et ton nom.'));
  if(!clean(form.poste))throw Error(tr('Indique le poste visé.'));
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
  return postScript(letter?'/api/lettre':'/api/cv',body);
}

const empty='Réponse incomplète. Réessaie ou rédige ton document sans IA.';
function draft(mode,form,result){
  const header=join([form.nom,form.contact],'\n');
  const poste=clean(form.poste);
  if(mode==='lettre'){
    const body=clean(result===undefined?manualLetter(form):result?.corps);
    if(!body)throw Error(result===undefined?tr('Écris le texte de ta lettre.'):tr(empty));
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
  if(!content)throw Error(tr(empty));
  return join([header,clean(result.titre)||poste,content]);
}

function documentError(status){
  switch(status){
    case 'network':return tr('Connexion interrompue. Vérifie le réseau ou prépare ton document sans IA.');
    case 'invalid':return tr('Réponse illisible. Ton brouillon précédent reste disponible si tu en avais un.');
    case 400:return tr('Vérifie ton parcours, ton annonce et le format du fichier joint.');
    case 401:case 403:return tr('Session expirée. Relance la rédaction pour ouvrir une nouvelle session.');
    case 413:return tr('Le fichier est trop volumineux. Choisis un fichier de 2 Mo maximum.');
    case 429:return tr('Trop de demandes. Réessaie plus tard.');
    case 'timeout':return tr('Délai dépassé. Vérifie ta connexion avant de réessayer.');
    case 503:return tr('L’IA est momentanément indisponible. Tu peux continuer sans IA.');
    default:return tr('Rédaction indisponible. Réessaie ou continue sans IA.');
  }
}

function documentResult(mode,form,data){
  if(!data||data.error)throw Error(documentError(data?.error));
  const result=data[mode];
  if(!result)throw Error(tr(empty));
  return {
    text:draft(mode,form,result),
    notes:join([result.alerte,...list(result.a_verifier),...list(result.manque)],'\n'),
    letter:mode==='cv'&&clean(result.lettre)?draft('lettre',{...form,entreprise:''},{corps:result.lettre}):null
  };
}

// Exemple inventé, montré avant de choisir un modèle.
const sampleForm={nom:'Awa Exemple',contact:'Dakar, 77 000 00 00, awa@exemple.sn',poste:'Conseillère de vente',entreprise:'Boutique Exemple',
  corps:'Lors de mon stage en boutique, j’ai accompagné les clients du choix des produits au suivi de leurs commandes. Je souhaite mettre cette expérience au service de votre équipe.'};
const sampleCV={profil:'À l’aise avec l’accueil et le suivi des commandes, j’aime comprendre le besoin du client avant de proposer un produit.',
  experiences:[
    {poste:'Conseillère de vente',employeur:'Boutique Exemple',lieu:'Dakar',dates:'2024 – aujourd’hui',taches:['Accueil et conseil des clients','Encaissement et paiement mobile','Suivi du stock']},
    {poste:'Vendeuse',employeur:'Marché Exemple',lieu:'Thiès',dates:'2022 – 2024',taches:['Vente de tissus et prise de mesures','Préparation des commandes']}],
  formations:[{diplome:'BTS Commerce',etablissement:'Institut Exemple, Dakar',dates:'2021'},{diplome:'Baccalauréat',etablissement:'Lycée Exemple, Thiès',dates:'2019'}],
  competences:['Conseil client','Encaissement','Gestion du stock','Excel'],langues:['Wolof (langue maternelle)','Français (courant)','Anglais (notions)']};
const sample=mode=>draft(mode,sampleForm,mode==='cv'?sampleCV:undefined);

const tones={prune:'#64365c',sapin:'#115347',indigo:'#283e78',brique:'#903e29',encre:'#20242a'};
function storedDraft(value){
  if(typeof value?.text!=='string'||!value.text.trim()||value.text.length>100000)return null;
  return {text:value.text,style:templateOf(value.style),
    tone:Object.hasOwn(tones,value.tone)?value.tone:''};
}
function documentHTML(text,mode='cv',template,screen=false,{tone,portrait,ios,pages}={}){
  const photo=mode==='cv'&&typeof portrait==='string'&&portrait.length<=500000&&/^\/9j\/[A-Za-z0-9+/]+={0,2}$/.test(portrait);
  return renderDocument(text,mode,template,screen,{color:Object.hasOwn(tones,tone)?tones[tone]:null,ios,pages,
    photo:photo?'<img alt="" src="data:image/jpeg;base64,'+portrait+'">':''});
}
module.exports={sample,storedDraft,templateOf,tones,fileOnly,saveDraft,applicationContext,templates,documentScript,draft,documentHTML,documentResult,documentError,validateForm};
