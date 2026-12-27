const pages=require('./services.json');
const {normal}=require('./guide');
const sectors={business:'Entreprise',agriculture:'Agriculture',craft:'Artisanat',commerce:'Commerce',digital:'Numérique',food:'Alimentation',creative:'Création',tourism:'Tourisme',environment:'Environnement'};
function entries(path,query='',sector=''){
  const page=pages[path];
  const words=normal(query).split(' ');
  return [...page.jobs||[],...page.sections].filter(item=>{
    if(sector&&!item.categories?.includes(sector))return false;
    const value=normal([item.title,item.text,...(item.categories||[]).map(id=>sectors[id])].join(' '));
    return words.every(w=>value.includes(w));
  });
}
module.exports={entries,pages,sectors};
