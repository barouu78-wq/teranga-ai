const {catalogue}=require('./guide');
const {km}=require('./explorer');
const {tr}=require('./langue');
const id='teranga-carnet-v1';
function closest(point){
  if(!Number.isFinite(point?.latitude)||!Number.isFinite(point.longitude)||Math.abs(point.latitude)>90||Math.abs(point.longitude)>180)
    throw Error('Position invalide');
  return catalogue.Lieux.map(item=>({item,distance:km(point,item)}))
    .filter(x=>Number.isFinite(x.distance)&&x.distance<=100)
    .sort((a,b)=>a.distance-b.distance).slice(0,5);
}
function reminder(seconds){
  if(![3600,86400].includes(seconds))throw Error('Délai inconnu');
  return {identifier:id,content:{title:'Teranga AI',body:tr('Pense à consulter ton carnet.')},
    trigger:{type:'timeInterval',seconds,repeats:false,channelId:id}};
}
module.exports={closest,reminder,id};
