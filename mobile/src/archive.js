const archiveKey=(profile,lang)=>'teranga.archive.v1.'+profile+'.'+lang;
// État éphémère, distinct de la copie volontaire dans le carnet.
function updateSession(sessions,slot,patch){
  return {...sessions,[slot]:{...sessions[slot],...patch}};
}
function clean(messages){
  if(!Array.isArray(messages)||!messages.length||messages.length%2||messages.length>40)throw Error();
  return messages.map(({role,content},i)=>{
    if(role!==(i%2?'assistant':'user')||typeof content!=='string'||!content.trim())throw Error();
    return {role,content};
  });
}
function archive(history,profile,lang){
  const raw=JSON.stringify({profile,lang,messages:clean(history.slice(-40))});
  if(raw.length>250000)throw Error();
  return raw;
}
function readArchive(raw,profile,lang){
  if(typeof raw!=='string'||raw.length>250000)return [];
  try{
    const entry=JSON.parse(raw);
    return entry.profile===profile&&entry.lang===lang?clean(entry.messages):[];
  }catch{return [];}
}
module.exports={updateSession,archiveKey,archive,readArchive};
