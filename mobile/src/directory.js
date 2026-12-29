const pages=require('./services.json');
const {normal}=require('./guide');
const sectors={ai:'Intelligence artificielle',business:'Entreprise',agriculture:'Agriculture',craft:'Artisanat',commerce:'Commerce',digital:'Numérique',food:'Alimentation',creative:'Création',tourism:'Tourisme',environment:'Environnement'};
function entries(path,query='',sector=''){
  const page=pages[path];
  const words=normal(query).split(' ');
  return [...page.jobs||[],...page.sections].filter(item=>{
    if(sector&&!item.categories?.includes(sector))return false;
    const value=normal([item.title,item.text,...(item.categories||[]).map(id=>sectors[id])].join(' '));
    return words.every(w=>value.includes(w));
  });
}
function guides(query=''){
  const words=normal(query).split(' ');
  return Object.entries(pages).filter(([,page])=>{
    const value=normal([page.title,page.intro,...page.sections.map(x=>x.title)].join(' '));
    return words.every(w=>value.includes(w));
  }).map(([path,page])=>({path,title:page.title})).sort((a,b)=>a.title.localeCompare(b.title,'fr'));
}
module.exports={guides,entries,pages,sectors};
