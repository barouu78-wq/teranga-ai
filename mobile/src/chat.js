const session='https://teranga-ai.fr/csrf';
const fold=text=>text.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\d]+/gu,' ').trim();
let destinations;
// Lieu demandé, et vrai si la phrase réclame des images (« montre-moi », « photos de »…).
function visualSubject(message){
  if(!destinations){
    const catalogue=require('./guide').catalogue;
    destinations=new Map([...catalogue.Régions,...catalogue.Lieux].map(x=>[fold(x.title),x.title]));
    for(const alias of ['ndakaaru','ndakaru'])destinations.set(alias,'Dakar');
  }
  const text=fold(message);
  const wanted=text.replace(/^(?:(?:s il te plait |please |peux tu |tu peux |can you |could you )?(?:me montrer|montre moi|montrez moi|fais moi voir|je veux voir|je voudrais voir|j aimerais voir|je reve de voir|a quoi ressemble|show me|can i see|i want to see|what does|won ma|wane ma|dama begg gis) )/,'')
    .replace(/^(?:(?:des |les |some )?(?:photos?|images?|pictures?|nataal[ui]?)(?: de| du| of| yu)? )/,'');
  const subject=wanted.replace(/ (?:please|stp|svp|look like)$/,'');
  return {asked:wanted!==text,subject,place:destinations.get(subject)||''};
}
// « Dakar » seul répond souvent à une question de l’IA : des photos seulement si l’échange précédent en montrait.
function afterPhotos(history){
  for(let i=history.length-1;i>=0;i--)if(history[i].role==='user')
    return !!history[i+1]?.pictures?.length||!!visualQuery(history[i].content,history.slice(0,i));
  return false;
}
function visualQuery(message,history){
  const {asked,subject,place}=visualSubject(message);
  if(place)return asked||afterPhotos(history)?place:'';
  const beach=/^((?:et|and|what about|how about|te|nak) )?(?:(?:ses|les|its|the|ay|i) )?(?:plages?|beaches|beach|tefes(?:am|i)?)(?: yi)?(?: nak)?$/;
  const follow=beach.exec(subject);
  if(!follow||!(asked||follow[1]||afterPhotos(history)))return '';
  for(let i=history.length-1;i>=0;i--){
    const turn=history[i];
    if(turn.role!=='user')continue;
    if(beach.test(fold(turn.content)))continue;
    const places=history[i+1]?.places;
    const known=visualSubject(turn.content).place||(places?.length===1?places[0].title:'');
    return known?'plages de '+known:'';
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
    if(result.length===8)break;
  }
  return result;
}
// Auteur et licence suivent la photo, comme sur la page Explorer du site.
function creditLine({credit,artist,license}){
  const parts=[credit,artist,license].filter(x=>typeof x==='string')
    .map(x=>x.replace(/\s+/g,' ').trim()).filter(Boolean);
  return [...new Set(parts)].join(' · ').slice(0,300);
}
// Fiche d’origine de la photo, avec son auteur et sa licence : Wikimedia Commons ou Flickr.
function commonsPage(value){
  return typeof value==='string'&&value.length<2000&&
    /^https:\/\/(?:commons\.wikimedia\.org\/wiki\/File:[^\s\\]+|www\.flickr\.com\/photos\/[\w@-]+\/\d+)$/.test(value)?value:'';
}
const proxy=url=>'https://teranga-ai.fr/image-proxy?url='+encodeURIComponent(url);
// Même photo en 500 px : environ cinq fois moins lourde pour un aperçu de 240 points. Jamais agrandie.
function smaller(url){
  return url.replace(/^(https:\/\/live\.staticflickr\.com\/\d+\/\d+_[0-9a-f]+)_b\.jpg$/,'$1.jpg').replace(/(\/thumb\/[^?#]+\/)(\d+)px-([^/?#]+)$/,(all,folder,width,name)=>Number(width)>500?folder+'500px-'+name:all);
}
function photos(value){
  return uniqueImages(value).map(p=>({
      uri:proxy(p.url),
      thumb:proxy(smaller(p.url)),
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

// Le corps est une chaîne JSON sérialisée, jamais interprétée comme code.
const literal=body=>JSON.stringify(JSON.stringify(body)).replace(/[^ -~]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
// Un envoi simple (itinéraire, candidature, signalement). keep : seules clés de la réponse rendues à l’application.
function postScript(path,body,keep){
  return `(async function(){
    if(location.href!==${JSON.stringify(session)}||window.terangaStarted)return;
    window.terangaStarted=true;
    const emit=x=>window.ReactNativeWebView.postMessage(JSON.stringify(x));
    try{
      const opt={credentials:'same-origin',cache:'no-store',redirect:'error'};
      const csrf=await fetch('/csrf',opt);
      if(!csrf.ok)return emit({error:csrf.status});
      const {token}=await csrf.json();
      if(!token)return emit({error:403});
      const res=await fetch(${JSON.stringify(path)},{...opt,method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:${literal(body)}});
      if(!res.ok)return emit({error:res.status});
      try{
        const data=await res.json(),keep=${JSON.stringify(keep||null)};
        emit(keep?Object.fromEntries(keep.map(k=>[k,data[k]])):data);
      }catch{emit({error:'invalid'});}
    }catch{emit({error:'network'});}
  })()`;
}

// Une vue éphémère par envoi (Session.jsx). Le navigateur gère les cookies et l’origine.
function transport(body,voice=false){
  const payload=literal(body);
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
module.exports={visualQuery,nextPhotos,uniqueImages,creditLine,commonsPage,session,request,photos,decode,transport,postScript};
