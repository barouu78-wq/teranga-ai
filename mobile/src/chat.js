const session='https://teranga-ai.fr/csrf';
const audiences={Voyageur:'tourist',Résident:'resident',Diaspora:'diaspora',Commerçant:'merchant'};
function request(text,past,language,profile,fichier){
  const message=text.trim();
  if(!message)return null;
  const history=past.slice(-12).map(({role,content})=>({role,content}));
  return {message,history,language,...(fichier?{fichier}:{}),audience:audiences[profile]||'general'};
}

function uniqueImages(value){
  const seen=new Set(),result=[];
  for(const image of Array.isArray(value)?value:[value]){
    const url=image?.url;
    if(typeof url!=='string'||url.length>=3000||!/^https:\/\/[^\s\\]+$/.test(url)||
      image.credit==='Google Images'||seen.has(url))continue;
    try{encodeURIComponent(url);}catch{continue;}
    seen.add(url);
    result.push(image);
    if(result.length===4)break;
  }
  return result;
}
function photos(value){
  return uniqueImages(value).map(p=>({
      uri:'https://teranga-ai.fr/image-proxy?url='+encodeURIComponent(p.url),
      label:typeof p.alt==='string'?p.alt:'Photo',
      credit:typeof p.credit==='string'?p.credit:''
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
      const csrf=await fetch('/csrf',options);
      if(!csrf.ok)return emit({error:csrf.status});
      const {token}=await csrf.json();
      if(!token)return emit({error:403});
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
        if(item.error){emit({error:503});return true;}
        if(item.reply){emit({d:item.reply,img:item.image,s:item.sources,places:item.places,done:true});return true;}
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
    }catch{emit({error:500});}
  })()`;
}
module.exports={uniqueImages,session,request,photos,decode,transport};
