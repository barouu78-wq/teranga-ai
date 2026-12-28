const {photos,uniqueImages}=require('./chat');
function snapshot(key,images,at=Date.now()){
  const items=uniqueImages(images).map(image=>({
    url:image.url,alt:typeof image.alt==='string'?image.alt.slice(0,300):'Photo',
    credit:typeof image.credit==='string'?image.credit.slice(0,300):''
  }));
  return JSON.stringify({key,at,items});
}
function restorePhotos(raw,key,now=Date.now()){
  try{
    const entry=JSON.parse(raw);
    if(!Array.isArray(entry.items)||entry.key!==key||!Number.isFinite(entry.at)||entry.at>now||now-entry.at>=86400000)return [];
    return photos(entry.items);
  }catch{return [];}
}
function offline(state){
  return state.isConnected===false||state.isInternetReachable===false;
}
// Ne jamais contacter le réseau pour illustrer une liste du guide.
async function thumbnail(raw,key,lookup){
  const photo=restorePhotos(raw,key)[0];
  if(!photo)return null;
  try{
    const path=await lookup(photo.uri);
    if(typeof path!=='string'||!path.startsWith('/')||path.startsWith('//'))return null;
    return {uri:'file://'+path,credit:photo.credit};
  }catch{return null;}
}
module.exports={thumbnail,snapshot,restorePhotos,offline};
