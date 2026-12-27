const {catalogue}=require('./guide');
const profiles={
  Voyageur:['Comment rejoindre Dakar depuis l’AIBD ?','Que voir à Gorée en une journée ?'],
  Résident:['Quels transports pour me déplacer à Dakar ?','Où trouver une formation au Sénégal ?'],
  Diaspora:['Comment préparer mon retour au Sénégal ?','Quelles démarches prévoir avant de rentrer ?'],
  Commerçant:['Comment formaliser mon activité au Sénégal ?','Comment calculer ma marge sur une vente ?']
};
function preferences(raw){
  let p;
  try { p=JSON.parse(raw); } catch { p=null; }
  return {
    profile:Object.keys(profiles).includes(p?.profile)?p.profile:'Voyageur',
    lang:['FR','EN','WO'].includes(p?.lang)?p.lang:'FR'
  };
}
function inRegion(list,region){
  return region==='Toutes'?list:list.filter(item=>item.label===region);
}
// Formule de Haversine. Distance entre deux points de la base, sans géolocalisation.
function km(a,b){
  const rad=Math.PI/180;
  const h=Math.sin((b.latitude-a.latitude)*rad/2)**2+
    Math.cos(a.latitude*rad)*Math.cos(b.latitude*rad)*Math.sin((b.longitude-a.longitude)*rad/2)**2;
  return 12742*Math.asin(Math.sqrt(Math.min(1,h)));
}
function around(place,excluded){
  if(!Number.isFinite(place.latitude))return [];
  return catalogue.Lieux.filter(p=>p.key!==place.key&&!excluded.includes(p.key))
    .map(item=>({item,distance:km(place,item)}))
    .filter(x=>x.distance<=50).sort((a,b)=>a.distance-b.distance).slice(0,3);
}
function internalPage(url){
  return typeof url==='string' && /^https:\/\/(www\.)?teranga-ai\.fr(\/|$)/i.test(url);
}
module.exports={inRegion,around,km,internalPage,preferences,profiles};
