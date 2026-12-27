// Copie locale générée depuis la base du dépôt. Aucun appel réseau.
const fs = require('node:fs');
const path = require('node:path');
const {places,regions,dishes,wolof_phrases} = require('../data/senegal_knowledge.json');
const catalogue = {
  Lieux: places.map(p=>({
    key:p.id,photo:p.image_queries?.[0],title:p.name,label:p.region,text:p.summary,aliases:p.aliases,
    access:p.access,history:p.history,see:p.what_to_see,latitude:p.latitude,longitude:p.longitude
  })),
  Régions: regions.map(r=>({
    key:'region-'+r.id,title:r.name,label:'Région',text:r.regional_dossier.identity,
    see:r.highlights.join(' · '),foods:r.foods.join(' · ')
  })),
  Cuisine: dishes.map(d=>({
    key:'plat-'+d.name,title:d.name,label:d.kind,text:d.text,aliases:d.aliases,where:d.where
  })),
  Wolof: wolof_phrases.map(w=>({
    key:'wo-'+w.wo,title:w.wo,label:'Wolof',text:w.fr,en:w.en
  }))
};
fs.writeFileSync(path.join(__dirname,'src','catalogue.json'),JSON.stringify(catalogue));

// Les mêmes illustrations servent au site et à Metro, même hors connexion.
for(const name of ['savane-mobile.webp','savane-mobile-nuit.webp']){
  const asset=fs.readFileSync(path.join(__dirname,'..','static',name));
  const destination=path.join(__dirname,'src',name);
  if(!fs.existsSync(destination)||!asset.equals(fs.readFileSync(destination)))fs.writeFileSync(destination,asset);
}
