const catalogue = require('./catalogue.json');
const items = Object.values(catalogue).flat();
const keys = new Set(items.map(item=>item.key));
function normal(text) {
  return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
    .replace(/[’'–-]/g,' ').replace(/\s+/g,' ').trim();
}
// Indexer une fois les fiches fixes du guide, jamais les recherches saisies.
function indexText(item){
  return normal([item.title,item.label,...(item.aliases||[]),item.en && item.text,item.en].join(' '));
}
const index=new Map(items.map(item=>[item,indexText(item)]));
function findItems(list, search) {
  if(!search.trim())return list;
  const words = normal(search).split(' ');
  return list.filter(item=>{
    const tokens=index.get(item)??indexText(item);
    return words.every(w=>tokens.includes(w));
  });
}
function toggle(ids,id) {
  return ids.includes(id) ? ids.filter(k=>k!==id) : [id,...ids];
}
function restore(raw) {
  try {
    const ids = JSON.parse(raw);
    return Array.isArray(ids) ? [...new Set(ids.filter(id=>keys.has(id)))] : [];
  } catch { return []; }
}
function assistant(lang,question) {
  const code = ['fr','en','wo'].includes(lang) ? lang : 'fr';
  return 'https://teranga-ai.fr/?lang='+code+(question?'&q='+encodeURIComponent(question):'');
}
function mapUrl(item) {
  return 'https://www.google.com/maps/search/?api=1&query='+item.latitude+','+item.longitude;
}
module.exports = {catalogue,items,normal,findItems,toggle,restore,assistant,mapUrl};
