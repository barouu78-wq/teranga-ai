const session='https://teranga-ai.fr/csrf';
const fold=text=>text.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\d]+/gu,' ').trim();
let destinations;
function visualQuery(message,history){
  if(!destinations){
    const catalogue=require('./guide').catalogue;
    destinations=new Map([...catalogue.Régions,...catalogue.Lieux].map(x=>[fold(x.title),x.title]));
    for(const alias of ['ndakaaru','ndakaru'])destinations.set(alias,'Dakar');
  }
  const text=fold(message);
  const subject=text.replace(/^(?:(?:s il te plait |please |peux tu |tu peux |can you |could you )?(?:me montrer|montre moi|montrez moi|fais moi voir|je veux voir|je voudrais voir|j aimerais voir|je reve de voir|a quoi ressemble|show me|can i see|i want to see|what does|won ma|wane ma|dama begg gis) )/,'')
    .replace(/^(?:(?:des |les |some )?(?:photos?|images?|pictures?|nataal[ui]?)(?: de| du| of| yu)? )/,'')
    .replace(/ (?:please|stp|svp|look like)$/,'');
  if(destinations.has(subject))return destinations.get(subject);
  const beach=/^(?:(?:et|and|what about|how about|te|nak) )?(?:(?:ses|les|its|the|ay|i) )?(?:plages?|beaches|beach|tefes(?:am|i)?)(?: yi)?(?: nak)?$/;
  if(!beach.test(subject))return '';
  for(let i=history.length-1;i>=0;i--){
    const turn=history[i];
    if(turn.role!=='user')continue;
    const previous=fold(turn.content);
    if(beach.test(previous))continue;
    const places=history[i+1]?.places;
    const place=visualQuery(turn.content,[])||(places?.length===1?places[0].title:'');
    return place?'plages de '+place:'';
  }
  return '';
}

// Le serveur déduit la page de la succession des demandes. Ne pas joindre les autres échanges.
function nextPhotos(item,language,profile){
  const history=[{role:'user',content:item.photoRequest},{role:'assistant',content:'Photos'}];
  for(let i=0;i<(item.page||0);i++)history.push({role:'user',content:'Plus de photos'},{role:'assistant',content:'Photos'});
  return request('Plus de photos',history,language,profile);
}
const audiences={Voyageur:'tourist',Résident:'resident',Diaspora:'diaspora',Commerçant:'merchant'};
function request(text,past,language,profile,fichier){
  const message=text.trim();
  if(!message)return null;
  const history=past.slice(-12).map(({role,content})=>({role,content}));
  return {message,history,language,...(fichier?{fichier}:{}),audience:audiences[profile]||'general'};
}

// Bakel, 1891 : cadavres et têtes de prisonniers, photos de Joannès Barbier renvoyées par la recherche du site.
function shocking({url,page_url}){
  try{return /Joann[eè]s[ _]Barbier/i.test(decodeURIComponent(url+' '+(page_url||'')).normalize('NFC'));}
  catch{return false;}
}
function uniqueImages(value){
  const seen=new Set(),result=[];
  for(const image of Array.isArray(value)?value:[value]){
    const url=image?.url;
    if(typeof url!=='string'||url.length>=3000||!/^https:\/\/[^\s\\]+$/.test(url)||
      image.credit==='Google Images'||seen.has(url))continue;
    try{encodeURIComponent(url);}catch{continue;}
    if(shocking(image))continue;
    seen.add(url);
    result.push(image);
    if(result.length===4)break;
  }
  return result;
}
// Auteur et licence suivent la photo, comme sur la page Explorer du site.
function creditLine({credit,artist,license}){
  const parts=[credit,artist,license].filter(x=>typeof x==='string')
    .map(x=>x.replace(/\s+/g,' ').trim()).filter(Boolean);
  return [...new Set(parts)].join(' · ').slice(0,300);
}
// Fiche d’origine de la photo, avec le texte complet de la licence.
function commonsPage(value){
  return typeof value==='string'&&value.length<2000&&/^https:\/\/commons\.wikimedia\.org\/wiki\/File:[^\s\\]+$/.test(value)?value:'';
}
function photos(value){
  return uniqueImages(value).map(p=>({
      uri:'https://teranga-ai.fr/image-proxy?url='+encodeURIComponent(p.url),
      label:typeof p.alt==='string'?p.alt:'Photo',
      credit:creditLine(p),
      page:commonsPage(p.page_url)
    }));
}

function decode(url,data){
  if(url!==session||typeof data!=='string'||data.length>100000)return null;
  try{
    const event=JSON.parse(data);
    return event&&typeof event==='object'&&!Array.isArray(event)?event:null;
  }catch{return null;}
}

// Une vue éphémère par envoi. Le navigateur gère les cookies et l’origine.
// Le corps est une chaîne JSON sérialisée, jamais interprétée comme code.
function transport(body,voice=false){
  const payload=JSON.stringify(JSON.stringify(body)).replace(/[^ -~]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
  return `(async function(){
    if(location.href!==${JSON.stringify(session)}||window.terangaStarted)return;
    window.terangaStarted=true;
    const emit=value=>window.ReactNativeWebView.postMessage(JSON.stringify(value));
    try{
      const options={credentials:'same-origin',cache:'no-store',redirect:'error'};
      // WebKit peut envelopper le JSON dans un élément pre. Le cookie
      // appartient déjà à cette WebView après la navigation vers /csrf.
      const doc=typeof document==='undefined'?null:document;
      const raw=doc?.body?.textContent?.trim();
      let token;
      if(raw){
        try{token=JSON.parse(raw)?.token;}catch{
          if(doc.contentType==='text/html')return emit({error:'session'});
        }
      }
      if(!token){
        // Certains moteurs ne rendent pas le JSON dans le document.
        const csrf=await fetch('/csrf',options);
        if(!csrf.ok)return emit({error:csrf.status});
        try{token=(await csrf.json())?.token;}catch{return emit({error:'session'});}
      }
      if(typeof token!=='string'||!token.trim())return emit({error:403});
      const payload=${payload};
      if(${voice}){
        const {audio,language}=JSON.parse(payload);
        const bytes=Uint8Array.from(atob(audio),c=>c.charCodeAt(0));
        const form=new FormData();
        form.append('audio',new Blob([bytes],{type:'audio/mp4'}),'teranga-voice.m4a');
        form.append('language',language);
        const transcription=await fetch('/stt',{...options,method:'POST',
          headers:{'X-CSRF-Token':token},body:form});
        if(!transcription.ok)return emit({error:transcription.status});
        const data=await transcription.json();
        return emit({text:data.text||''});
      }
      const res=await fetch('/chat',{...options,method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:payload});
      if(!res.ok)return emit({error:res.status});
      function line(raw){
        if(!raw.trim())return false;
        const item=JSON.parse(raw);
        if(item.error){emit({error:'response'});return true;}
        if(typeof item.reply==='string'){emit({d:item.reply,img:item.image??item.img,s:item.sources,places:item.places,done:true});return true;}
        emit(item);
        return !!item.done;
      }
      if(!res.body?.getReader){
        if(!(await res.text()).split('\\n').some(line))emit({error:502});
        return;
      }
      const reader=res.body.getReader(),decoder=new TextDecoder();
      let pending='';
      for(;;){
        const {value,done}=await reader.read();
        pending+=decoder.decode(value,{stream:!done});
        const lines=pending.split('\\n');
        pending=done?'':lines.pop();
        if(lines.some(line))return;
        if(done||pending.length>100000)return emit({error:502});
      }
    }catch(e){emit({error:e instanceof TypeError?'network':'response'});}
  })()`;
}
module.exports={visualQuery,nextPhotos,uniqueImages,creditLine,commonsPage,session,request,photos,decode,transport};
