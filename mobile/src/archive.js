const archiveKey=(profile,lang)=>'teranga.archive.v1.'+profile+'.'+lang;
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
  try{
    const entry=JSON.parse(raw);
    return entry.profile===profile&&entry.lang===lang?clean(entry.messages):[];
  }catch{return [];}
}
module.exports={archiveKey,archive,readArchive};
