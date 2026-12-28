function sections(text) {
  return text.split(/^([ \t]*(?:(?:jours?|days?)[ \t]+\d{1,3}(?:[ \t]*(?:[-–—à]|to)[ \t]*\d{1,3})?|budget|total|transport|hébergement|repas|durée|tarifs?|prix|horaires?|conseils?|étapes?|coût|cost|duration|tips?|meals|accommodation)[ \t]*[:–—-])/gim);
}

function anchor(pending,id,y) {
  if (!id || pending.current!==id) return;
  pending.current=null;
  return Math.max(0,y-12);
}

const {catalogue}=require('./guide');
const {service}=require('./trip');
const {internalPage}=require('./explorer');
const byId=new Map(catalogue.Lieux.map(place=>[place.key,place]));

// Les noms, coordonnées et photos viennent toujours du guide de l’appareil.
function resources(mentions,sources){
  const places=[],links=[];
  function insert(id){
    const place=byId.get(id);
    if(!place)return false;
    if(places.includes(place))return true;
    if(places.length>=4)return false;
    places.push(place);
    return true;
  }
  for(const entry of Array.isArray(mentions)?mentions:[])insert(entry?.id);
  for(const entry of Array.isArray(sources)?sources:[]){
    const url=entry?.url;
    if(typeof url!=='string'||url.length>3000||/[\s\\\x00-\x1f]/.test(url)||
      !/^https:\/\/[a-z\d][a-z\d.-]*(?::\d+)?(?:[/?#]|$)/i.test(url))continue;
    const internal=internalPage(url);
    const match=internal&&url.match(/^https:\/\/(?:www\.)?teranga-ai\.fr\/lieux\/([a-z0-9-]+)\/?(?:[?#]|$)/i);
    if(match&&insert(match[1]))continue;
    if(links.length<5&&!links.some(link=>link.url===url)){
      const path=internal&&url.replace(/^https:\/\/(?:www\.)?teranga-ai\.fr/i,'').split(/[?#]/)[0].replace(/\/$/,'');
      const documents=path&&service(path)?.documents;
      links.push(documents?{url,internal,documents}:{url,internal});
    }
  }
  return {places,links};
}
// Les objets du catalogue restent en mémoire uniquement, sans lien distant ni pièce jointe.
function resumeMessages(history){
  return history.map(({role,content,places})=>
    role==='assistant'&&places?.length?{role,content,places}:{role,content});
}
function showEnd({height,offset,content}){
  return height>0&&content-height-Math.max(0,offset)>180;
}
module.exports={showEnd,sections,anchor,resources,resumeMessages};
