const {session}=require('./chat');
function documentScript(mode,{poste,parcours,offre,entreprise,fichier}){
  if(!(mode==='cv'&&fichier)&&parcours.trim().length<20)throw Error('Décris ton parcours en au moins 20 caractères.');
  const letter=mode==='lettre';
  const body={...(!letter&&fichier?{fichier}:{}),poste,parcours,offre,...(letter?{entreprise,type:offre.trim()?'offre':'spontanee'}:{})};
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
      emit(await res.json());
    }catch{emit({error:500});}
  })()`;
}

function draft(mode,{nom,contact,poste,entreprise,parcours},result){
  const join=(parts,sep='\n\n')=>parts.filter(Boolean).join(sep);
  const header=join([nom,contact],'\n');
  const empty='Réponse incomplète. Réessaie ou rédige ton document sans IA.';
  if(mode==='lettre'){
    if(result!==undefined&&!result?.corps?.trim())throw Error(empty);
    const date=new Date().toLocaleDateString('fr-FR',{year:'numeric',month:'long',day:'numeric'});
    return join([header,entreprise||result?.employeur,date,'Objet : Candidature au poste de '+poste,
      'Madame, Monsieur,',result?.corps||parcours,
      'Je vous prie d’agréer, Madame, Monsieur, mes salutations distinguées.',nom]);
  }
  if(result===undefined)return join([header,poste,'Parcours\n'+parcours]);
  const section=(label,text)=>text&&label+'\n'+text;
  const line=parts=>join(parts,' · ');
  const content=join([
    section('Profil',result.profil),
    section('Expérience',join((result.experiences||[]).map(e=>join([
      line([e.poste,e.employeur,e.lieu,e.dates]),...(e.taches||[]).map(t=>'- '+t)],'\n')))),
    section('Formation',join((result.formations||[]).map(f=>line([f.diplome,f.etablissement,f.dates])),'\n')),
    section('Compétences',join(result.competences||[],', ')),
    section('Langues',join(result.langues||[],', '))
  ]);
  if(!content.trim())throw Error(empty);
  return join([header,result.titre||poste,content]);
}

function documentHTML(text){
  const escaped=text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8">
    <style>@page{size:A4;margin:18mm}body{font:11pt/1.45 Arial,sans-serif;color:black;
    white-space:pre-wrap;overflow-wrap:anywhere}body::first-line{font-size:16pt;font-weight:bold}</style>
    </head><body>${escaped}</body></html>`;
}
module.exports={documentScript,draft,documentHTML};
