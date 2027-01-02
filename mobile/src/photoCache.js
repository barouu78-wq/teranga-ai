const {photos,uniqueImages,creditLine,commonsPage}=require('./chat');
// Contrôle des photos : mêmes choix que data/photos_lieux.json côté site.
const {choisies,illustration,exclues}=require('./photosLieux.json');
const version=2;
function suits(key,image){
  const page=commonsPage(image?.page_url);
  if(!page||!Object.hasOwn(exclues,key))return true;
  try{return !exclues[key].includes(decodeURIComponent(page.split('/wiki/File:')[1]).replace(/_/g,' '));}
  catch{return false;}
}
// Photos déjà vérifiées pour ce lieu : pas de recherche sur le site.
function chosen(key){return Object.hasOwn(choisies,key)?choisies[key]:null;}
function illustrated(key){return illustration.includes(key);}
function snapshot(key,images,at=Date.now()){
  const list=Array.isArray(images)?images:[images];
  const items=uniqueImages(list.filter(image=>suits(key,image))).map(image=>({
    url:image.url,alt:typeof image.alt==='string'?image.alt.slice(0,300):'Photo',
    credit:creditLine(image),page_url:commonsPage(image.page_url)
  }));
  return JSON.stringify({version,key,at,items});
}
function restorePhotos(raw,key,now=Date.now()){
  try{
    const entry=JSON.parse(raw);
    // Les galeries gardées avant cette version n’ont ni auteur ni licence.
    if(entry.version!==version||!Array.isArray(entry.items)||entry.key!==key||!Number.isFinite(entry.at)||entry.at>now||now-entry.at>=86400000)return [];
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
    // La galerie affiche la vignette : c’est elle qui est gardée sur l’appareil.
    const path=await lookup(photo.thumb)||await lookup(photo.uri);
    if(typeof path!=='string'||!path.startsWith('/')||path.startsWith('//'))return null;
    return {uri:'file://'+path,credit:photo.credit};
  }catch{return null;}
}
module.exports={chosen,illustrated,thumbnail,snapshot,restorePhotos,offline};
