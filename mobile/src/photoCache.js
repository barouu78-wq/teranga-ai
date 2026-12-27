const {photos}=require('./chat');
function snapshot(key,images,at=Date.now()){
  const items=[];
  for(const image of Array.isArray(images)?images:[images]){
    const [valid]=photos(image);
    if(valid&&typeof image.url==='string')items.push({url:image.url,alt:valid.label.slice(0,300),credit:valid.credit});
    if(items.length===4)break;
  }
  return JSON.stringify({key,at,items});
}
function restorePhotos(raw,key,now=Date.now()){
  try{
    const entry=JSON.parse(raw);
    if(entry.key!==key||!Number.isFinite(entry.at)||entry.at>now||now-entry.at>=86400000)return [];
    return photos(entry.items);
  }catch{return [];}
}
function offline(state){
  return state.isConnected===false||state.isInternetReachable===false;
}
module.exports={snapshot,restorePhotos,offline};
