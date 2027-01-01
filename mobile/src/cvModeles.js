// Six modèles de CV et de lettre : le texte corrigé est lu une fois, puis habillé par le modèle choisi.
// Corniche et Kédougou s’inspirent des mises en page « Oblique » (salomonelli/best-resume-ever, MIT)
// et « Gengar » (reactive-resume/reactive-resume, MIT). Aucun code n’en est repris.
const escape=text=>text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const html=text=>escape(text).replace(/\n/g,'<br>');
const filled=list=>list.map(x=>x.trim()).filter(Boolean);
const heading=/^(Profil|Expérience|Formation|Compétences|Langues|Parcours)(?:\n|$)/;
const bullet=/^[–—•*-]\s+/;
const year='(?:19|20)\\d{2}';
const dated=new RegExp('^(?=.{1,40}$).*(?:\\b'+year+'\\b|aujourd|présent|en cours|depuis|\\b\\d+\\s*(?:mois|ans?|semaines?)\\b)','i');
const before=new RegExp('^('+year+'(?:\\s*[-–à]\\s*(?:'+year+'|aujourd[’\']hui|présent))?)\\s*:\\s*(.+)$','i');

// « Poste · Employeur · Lieu · Dates », « Diplôme, École, 2021 » ou « 2021 : Diplôme » ; sinon un simple texte.
function entry(line,titled){
  const early=before.exec(line);
  if(early)return {...(entry(early[2],true)),date:early[1]};
  let parts=line.split(/\s+·\s+/);
  if(parts.length===1){
    const commas=line.split(/,\s+(?![^()]*\))/);
    if(commas.length>1&&commas.length<6&&line.length<130&&dated.test(commas[commas.length-1]))parts=commas;
  }
  if(parts.length===1&&!titled)return null;
  const date=parts.length>1&&dated.test(parts[parts.length-1])?parts.pop():'';
  return {title:parts[0],place:parts.slice(1).join(', '),date};
}
function entries(groups){
  const found=[];
  for(const group of groups){
    const lines=filled(group.split('\n'));
    let current=null;
    lines.forEach((line,i)=>{
      if(bullet.test(line)){
        if(!current)found.push(current={tasks:[]});
        (current.tasks||(current.tasks=[])).push(line.replace(bullet,''));
        return;
      }
      const next=entry(line,bullet.test(lines[i+1]||''));
      // Une phrase sous un poste le décrit : elle reste avec lui.
      if(!next&&current?.title&&!current.tasks)(current.notes||(current.notes=[])).push(line);
      else found.push(current=next||{text:line});
    });
  }
  return found;
}
// Une longue phrase reste un paragraphe, une énumération devient une liste.
function items(groups){
  const list=filled(groups.join('\n').split(/\n|;|\s·\s|,(?![^()]*\))/)).map(x=>x.replace(bullet,''));
  return list.every(x=>x.length<=46)?list:null;
}
function readCV(text){
  const [first='',...rest]=text.replace(/\r\n?/g,'\n').trim().split(/\n\s*\n/).map(x=>x.trim());
  const [name='',...contact]=filled(first.split('\n'));
  const data={name,title:'',contact:contact.flatMap(x=>filled(x.split(/\s*[·|,;]\s*/))),sections:[]};
  let current=null;
  rest.forEach((block,i)=>{
    const label=heading.exec(block)?.[1];
    if(label){
      const body=block.slice(label.length).trim();
      data.sections.push(current={label,groups:body?[body]:[]});
    }else if(!i)data.title=block;
    else if(current)current.groups.push(block);
    else data.sections.push(current={label:'',groups:[block]});
  });
  return data;
}

const tasks=list=>'<ul>'+list.map(x=>'<li>'+html(x)+'</li>').join('')+'</ul>';
const paragraphs=groups=>groups.map(x=>'<p class="t">'+html(x)+'</p>').join('');
function sectionHTML({label,groups}){
  let body;
  if(['Expérience','Parcours','Formation'].includes(label))body=entries(groups).map(x=>x.text?'<p class="t">'+html(x.text)+'</p>':
    '<div class="e">'+(x.title||x.date?'<p class="h"><b>'+html(x.title||'')+'</b>'+(x.date?' <span>'+html(x.date)+'</span>':'')+'</p>':'')+
    (x.place?'<p class="l">'+html(x.place)+'</p>':'')+(x.notes||[]).map(y=>'<p class="no">'+html(y)+'</p>').join('')+(x.tasks?tasks(x.tasks):'')+'</div>').join('');
  else if(label==='Compétences'||label==='Langues'){
    const list=items(groups);
    body=!list?paragraphs(groups):'<ul class="i">'+list.map(x=>{
      const level=label==='Langues'&&/^(.+?)(?:\s*\((.+)\)|\s*:\s*(.+)|\s+[–-]\s+(.+))$/.exec(x);
      return '<li>'+(level?html(level[1])+' <small>'+html(level[2]||level[3]||level[4])+'</small>':html(x))+'</li>';
    }).join('')+'</ul>';
  }else body=paragraphs(groups);
  return '<section class="'+({Profil:'pr',Compétences:'co',Langues:'la'}[label]||'pa')+'">'+(label?'<h2>'+label+'</h2>':'')+body+'</section>';
}
const side=x=>x.label==='Compétences'||x.label==='Langues';
const draw=list=>list.map(sectionHTML).join('');
const spans=list=>list.map(x=>'<span>'+html(x)+'</span>').join(' ');
const contactBox=(d,title)=>d.contact.length?'<section class="ct">'+(title?'<h2>Contact</h2>':'')+tasks(d.contact)+'</section>':'';

// Largeur moyenne d’une lettre, en part de la taille du texte : assez pour choisir la taille du nom et compter les lignes.
const longest=text=>Math.max(1,...text.split(/\s+/).map(x=>Array.from(x).length));
const wraps=(text,size,ratio,width)=>Math.max(1,Math.ceil(Array.from(text).length*size*ratio/width));
function fit(name,size,ratio,width,lines,smallest=24){
  const all=Array.from(name).length||1;
  return Math.round(Math.max(smallest,Math.min(size,width/(ratio*longest(name)),width*lines*(lines>1?0.84:1)/(ratio*all))));
}
// Une couleur éclaircie vers le blanc, sans color-mix pour les anciens téléphones.
const tint=(hex,part)=>'#'+[1,3,5].map(i=>Math.round(255-(255-parseInt(hex.slice(i,i+2),16))*part).toString(16).padStart(2,'0')).join('');

function weaving(height,tile){
  let shapes='';
  for(let y=0,row=0;y<height;y+=tile,row++)for(let x=0,col=0;x<794;x+=tile,col++){
    const cx=x+tile/2,cy=y+tile/2,gold=(row+col)%2===0;
    const diamond=(r,fill)=>`<path d="M${cx} ${cy-r}L${cx+r} ${cy}L${cx} ${cy+r}L${cx-r} ${cy}z" ${fill}/>`;
    const outer=gold?'fill="#f2b705"':'fill="#fff"';
    shapes+=diamond(tile/2,outer)+diamond(tile*0.275,gold?'class="fa"':'fill="#d6336c"')+diamond(tile*0.1,outer);
  }
  return `<svg viewBox="0 0 794 ${height}" width="100%" height="${height}" preserveAspectRatio="xMinYMin slice" aria-hidden="true"><rect width="794" height="${height}" class="fa"/>${shapes}</svg>`;
}
const photoBox=photo=>photo?'<div class="ph">'+photo+'</div>':'';

const templates={
  corniche:{label:'Corniche',description:'Diagonale colorée, avec ou sans photo',color:'#006d77',fonts:['Sora'],
    css:(d,c)=>`body{font-family:Sora,sans-serif;color:#10292d;font-size:14.2px}
      .di{position:absolute;top:0;left:0;right:0}header{position:relative;padding:56px 56px 0;color:#fff;height:${254+d.extra}px}
      h1{font-size:${d.size}px;font-weight:800;letter-spacing:-.042em}.p{font-size:20px;line-height:28px;font-weight:600;color:#ffd166;margin-top:12px}
      .ph{position:absolute;right:56px;top:64px;width:212px;height:212px;border-radius:50%;overflow:hidden;border:8px solid #fff;background:#fff}${d.photo?'.id{margin-right:242px}':''}
      main{float:right;width:calc(100% - 354px);margin:${d.photo?76:36}px 56px 40px 0}.g,aside{float:left;clear:left;width:200px;margin-left:56px}section+section,.g+main+aside section{margin-top:32px}
      h2{font-size:18px;font-weight:800;letter-spacing:-.02em;color:${c};margin-bottom:13px}.h b{font-size:16.5px;font-weight:600}.h span{font-weight:600;color:#8a5f00}.l{color:#4c666a}.e li:before{background:#ffb703}.i li,.ct li{padding:5px 0}
      .ro{display:flex;flex-wrap:wrap;gap:4px 22px;margin-top:14px;font-weight:600;font-size:13.5px}`,
    prepare(d){
      const width=d.photo?440:682;
      d.size=fit(d.name,60,0.6,width,2,30);
      d.extra=(wraps(d.name,d.size,0.6,width)-1)*d.size+(d.title?wraps(d.title,20,0.6,width)-1:0)*28;
    },
    top:d=>{const left=193+d.extra,right=(d.photo?302:262)+d.extra;
      return `<svg class="di" width="100%" height="${right+16}" viewBox="0 0 794 ${right+16}" preserveAspectRatio="none" aria-hidden="true"><path fill="#ffb703" d="M0 0H794V${right+16}L0 ${left+17}z"/><path class="fa" d="M0 0H794V${right}L0 ${left}z"/></svg>`;},
    cv:d=>templates.corniche.top(d)+'<header><div class="id"><h1>'+html(d.name)+'</h1>'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+'</div>'+photoBox(d.photo)+'</header>'+
      '<div class="g">'+contactBox(d,true)+'</div><main>'+draw(d.main)+'</main><aside>'+draw(d.side)+'</aside>',
    lettre:d=>templates.corniche.top(d)+'<header><h1>'+html(d.name)+'</h1><p class="ro">'+spans(d.contact)+'</p></header>'},
  kedougou:{label:'Kédougou',description:'Colonne prune et titres à l’ancienne, avec ou sans photo',color:'#54204b',fonts:['Young Serif','Figtree'],
    css:(d,c,toned)=>`body{font-family:Figtree,sans-serif;color:#2b1a2a;font-size:15px}
      .k{float:left;width:272px;background:${c};color:#fff;padding:46px 30px 34px 34px}.ph{width:128px;height:128px;border-radius:50%;overflow:hidden;margin-bottom:22px;background:#fff}
      h1,h2{font-family:"Young Serif",serif;font-weight:400}h1{font-size:${d.size}px;line-height:1.06;letter-spacing:-.014em}.p{font-size:17px;line-height:1.35;font-weight:600;color:${toned?tint(c,0.3):'#f7bfd9'};margin:10px 0 16px}.ct li{padding:3px 0}
      main{float:right;width:calc(100% - 272px);padding:0 50px 36px 46px}aside{float:left;clear:left;width:272px;padding:34px 30px 30px 34px}
      h2{font-size:22px;color:${c};margin-bottom:14px}section+section{margin-top:34px}main>section:first-child{padding-top:46px}.pr{background:${toned?tint(c,0.06):'#fbf3f8'};margin:0 -50px 0 -46px;padding:30px 50px 30px 46px}.pr .t{font-size:15.5px}.pr h2{margin-bottom:10px}
      .h b{font-size:17px;font-weight:700}.h span{font-weight:700;color:${toned?c:'#9a3c76'}}.l{color:#6b5a68}.e li:before{background:${toned?c:'#b0578d'}}.i li{padding:6px 0}
      header{background:${c};color:#fff;padding:46px 62px 34px}.ro{display:flex;flex-wrap:wrap;gap:4px 24px;margin-top:12px;font-weight:600;color:${toned?tint(c,0.3):'#f7bfd9'}}`,
    ground:(c,mode,toned)=>mode==='cv'?`linear-gradient(90deg,${toned?tint(c,0.13):'#f5e6ef'} 272px,#fff 272px)`:'',
    prepare(d,mode){d.size=mode==='cv'?fit(d.name,40,0.58,208,3,22):fit(d.name,46,0.56,670,1,30);},
    cv:d=>'<div class="k">'+photoBox(d.photo)+'<h1>'+html(d.name)+'</h1>'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+contactBox(d)+'</div><main>'+draw(d.main)+'</main><aside>'+draw(d.side)+'</aside>',
    lettre:d=>'<header><h1>'+html(d.name)+'</h1><p class="ro">'+spans(d.contact)+'</p></header>'},
  saloum:{label:'Saloum',description:'Colonne verte et parcours en frise, avec ou sans photo',color:'#1e4a3d',fonts:['Figtree'],
    css:(d,c)=>`body{font-family:Figtree,sans-serif;color:#22312b;font-size:14.4px}
      .k,aside{float:left;clear:left;width:268px;padding:0 30px 0 34px;color:#fff}.k{padding-top:52px}.ph{width:200px;height:200px;border-radius:26px;overflow:hidden;margin-bottom:34px;background:#fff}aside{padding-top:34px;padding-bottom:30px}
      .k h2,aside h2{color:#f6b26b;font-size:16px;margin-bottom:10px}.i li,.ct li{padding:5px 0}aside small{opacity:.8}
      main{float:right;width:calc(100% - 268px);padding:58px 54px 36px 50px}h1{font-size:${d.size}px;font-weight:800;letter-spacing:-.03em;color:${c}}.p{font-size:21px;line-height:1.35;font-weight:500;color:#b4560f;margin-top:12px}
      h2{font-size:22px;font-weight:800;letter-spacing:-.014em;color:${c};margin-bottom:18px}.id{margin-bottom:24px}section+section{margin-top:36px}.pr h2{font-size:18px;margin-bottom:8px}
      .pa .e{position:relative;margin-top:0;padding:0 0 20px 30px}.pa .e:before{content:"";position:absolute;left:6.5px;top:10px;bottom:-4px;width:2px;background:${tint(c,0.2)}}.pa .e:last-child:before{bottom:22px}.pa .e:last-child{padding-bottom:0}.pa .t{padding-left:30px}.e+.t{margin-top:0}
      .pa .e:after{content:"";position:absolute;left:0;top:3px;width:15px;height:15px;border-radius:50%;background:#fff;border:4px solid #f08c2e}
      .h{flex-direction:column-reverse;align-items:flex-start;gap:0}.h b{font-size:17px;font-weight:700;line-height:1.3}.h span{font-size:13px;font-weight:700;color:#b4560f}.l{color:#55685f}.e li:before{width:7px;height:1.5px;top:10px;left:0;border-radius:0;background:${c}}
      header{padding:52px 62px 0 80px}header h1{font-size:${d.size}px}.ro{display:flex;flex-wrap:wrap;gap:4px 24px;margin-top:12px;font-weight:500;color:#b4560f}`,
    ground:(c,mode)=>mode==='cv'?`linear-gradient(90deg,${c} 268px,#fff 268px)`:`linear-gradient(90deg,${c} 30px,#fff 30px)`,
    prepare(d,mode){d.size=mode==='cv'?fit(d.name,54,0.55,420,2,28):fit(d.name,48,0.55,650,1,30);},
    cv:d=>'<div class="k">'+photoBox(d.photo)+contactBox(d,true)+'</div><main><div class="id"><h1>'+html(d.name)+'</h1>'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+'</div>'+draw(d.main)+'</main><aside>'+draw(d.side)+'</aside>',
    lettre:d=>'<header><h1>'+html(d.name)+'</h1><p class="ro">'+spans(d.contact)+'</p></header>'},
  manjak:{label:'Manjak',description:'Bande inspirée du pagne tissé',color:'#25246b',fonts:['Familjen Grotesk'],
    css:(d,c,toned)=>`body{font-family:"Familjen Grotesk",sans-serif;color:#1d1c3d;font-size:14.6px}
      .ba{position:absolute;left:0;right:0;bottom:0}header{padding:40px 60px 28px;display:flex;justify-content:space-between;align-items:flex-end;gap:24px}.id{flex:1}h1{font-size:${d.size}px;font-weight:700;letter-spacing:-.036em;color:${c}}.p{font-size:22px;line-height:1.3;font-weight:500;color:#c2255c;margin-top:10px}
      .ro{text-align:right;font-weight:500;line-height:1.65}.ro span{display:block}.ph{width:112px;height:128px;overflow:hidden;background:#fff}
      main{padding:0 60px 44px}section{position:relative;padding:17px 0 24px 184px}section:before{content:"";position:absolute;left:184px;right:0;top:0;height:1px;background:${tint(c,0.25)}}section:after{content:"";position:absolute;left:0;width:150px;top:0;height:3px;background:${c}}
      h2{position:absolute;left:0;top:16px;width:160px;font-size:18px;line-height:22px;font-weight:700;color:${c}}.h b{font-size:17px;font-weight:700;line-height:1.35}.h span{font-weight:700;color:${toned?c:'#c2255c'}}.l{color:#55547a}
      .e li{padding-left:18px}.e li:before{width:7px;height:7px;top:8px;border-radius:0;background:#f2b705;transform:rotate(45deg)}.i{display:flex;flex-wrap:wrap}.i li{width:33.33%;padding:2px 12px 2px 0}.la .i li{font-weight:700}small{font-weight:400}`,
    prepare(d){d.size=fit(d.name,66,0.52,Math.max(260,650-(d.photo?136:0)-7.6*Math.max(0,...d.contact.map(x=>x.length))),2,30);},
    cv:(d,long)=>weaving(88,44)+'<header><div class="id"><h1>'+html(d.name)+'</h1>'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+'</div><p class="ro">'+spans(d.contact)+'</p>'+photoBox(d.photo)+'</header><main>'+draw([...d.main,...d.side])+'</main>'+(long?'':'<div class="ba">'+weaving(22,22)+'</div>'),
    lettre:(d,long)=>weaving(44,22)+'<header><div class="id"><h1>'+html(d.name)+'</h1></div><p class="ro">'+spans(d.contact)+'</p></header>'+(long?'':'<div class="ba">'+weaving(22,22)+'</div>')},
  goree:{label:'Gorée',description:'Élégant, écriture fine et rouge profond',color:'#a8324a',fonts:['Libre Caslon Display','Libre Caslon Text','Libre Caslon Italic'],
    css:(d,c)=>`body{font-family:"Libre Caslon Text",serif;color:#232021;font-size:13.8px;line-height:1.6}
      header{text-align:center;padding:${d.photo?48:68}px 76px 0}h1{font-family:"Libre Caslon Display",serif;font-weight:400;font-size:${d.size}px;letter-spacing:-.018em}.p,.h span,.l{font-family:"Libre Caslon Italic",serif}.p{font-size:20px;line-height:1.4;color:${c};margin-top:10px}
      .ph{width:112px;height:112px;border-radius:50%;overflow:hidden;margin:0 auto 18px;background:#fff}.ro{display:flex;flex-wrap:wrap;justify-content:center;gap:2px 28px;border-top:1px solid #232021;border-bottom:1px solid #232021;padding:10px 0;margin-top:14px}
      main{padding:0 76px 40px}section{margin-top:30px}h2{font-family:"Libre Caslon Display",serif;font-weight:400;font-size:27px;line-height:1.1;color:${c};margin-bottom:13px}.pr{text-align:center;max-width:540px;margin-left:auto;margin-right:auto}.pr h2{display:none}.pr .t{font-size:15px;text-wrap:balance}
      .e{position:relative;padding-left:150px}.h b{font-size:15.5px;line-height:1.5}.h span{position:absolute;left:0;width:142px;white-space:normal;color:#5f5759}.l{color:#5f5759}.e li{padding-left:0}.e li:before{display:none}
      .pa .t{padding-left:150px}.co,.la{position:relative;padding-left:150px}.co h2,.la h2{position:absolute;left:0;top:-3px;width:146px;font-size:23px}.i li{display:inline}.i li:not(:last-child):after{content:", "}small{display:inline;font-size:inherit;opacity:1}small:before{content:"("}small:after{content:")"}`,
    prepare(d){d.size=fit(d.name,84,0.46,640,1,50);},
    cv:d=>'<header>'+photoBox(d.photo)+'<h1>'+html(d.name)+'</h1>'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+(d.contact.length?'<p class="ro">'+spans(d.contact)+'</p>':'')+'</header><main>'+draw([...d.main,...d.side])+'</main>',
    lettre:d=>'<header><h1>'+html(d.name)+'</h1>'+(d.contact.length?'<p class="ro">'+spans(d.contact)+'</p>':'')+'</header>'},
  plateau:{label:'Plateau',description:'Noir et blanc, pour les sites d’emploi',color:'#111111',fonts:['Archivo'],
    css:(d,c)=>`body{font-family:Archivo,sans-serif;color:#111;font-size:14px}
      header{padding:54px 62px 0;position:relative}h1{font-size:${d.size}px;line-height:.9;font-weight:900;font-stretch:78%;letter-spacing:-.024em;word-spacing:.12em;text-transform:uppercase;color:${c}}.ph{position:absolute;right:62px;top:42px;width:96px;height:104px;overflow:hidden;background:#fff}${d.photo?'header h1{margin-right:120px;min-height:92px}':''}
      .s{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:4px 24px;border-top:7px solid ${c};margin-top:20px;padding-top:12px}.p{font-size:20px;line-height:1.3;font-weight:700}.ro{display:flex;flex-wrap:wrap;gap:2px 18px}
      main{padding:0 62px 32px}section{margin-top:26px}h2{font-size:22px;line-height:1.3;font-weight:800;font-stretch:85%;color:${c};border-bottom:1.5px solid ${c};padding-bottom:5px;margin-bottom:13px}.h b{font-size:16.5px;font-weight:700}.h span{font-weight:600}.l{color:#444}.e li:before{width:4px;height:4px;top:9px;left:3px;background:#111}
      .i li{display:inline}.i li:not(:last-child):after{content:", "}small{display:inline;font-size:inherit;opacity:1}small:before{content:"("}small:after{content:")"}`,
    prepare(d){d.size=fit(d.name,82,0.54,d.photo?548:668,1,44);},
    cv:d=>'<header><h1>'+html(d.name)+'</h1>'+photoBox(d.photo)+'<div class="s">'+(d.title?'<p class="p">'+html(d.title)+'</p>':'')+'<p class="ro">'+spans(d.contact)+'</p></div></header><main>'+draw([...d.main,...d.side])+'</main>',
    lettre:d=>'<header><h1>'+html(d.name)+'</h1><div class="s"><p class="ro">'+spans(d.contact)+'</p></div></header>'}
};
const first='corniche';
// Les 17 anciens modèles sont remplacés : un document déjà enregistré garde son texte et prend le modèle le plus proche.
const renamed={sobre:'saloum',teranga:'corniche',ocean:'corniche',moderne:'corniche',creatif:'kedougou',signature:'kedougou',parcours:'saloum',
  baobab:'manjak',sahel:'manjak',campus:'saloum',elegant:'goree',classique:'goree',argile:'goree',minimal:'goree',
  atlas:'corniche','passe-partout':'plateau',compact:'plateau'};
function templateOf(name){
  if(typeof name!=='string')return first;
  return Object.hasOwn(templates,name)?name:Object.hasOwn(renamed,name)?renamed[name]:first;
}

// Android annonce mal le nombre de pages : la hauteur est estimée pour garder des marges aux pages suivantes.
// Réglages mesurés dans Chromium (px) : lettres par ligne, puis haut, rubrique, poste, lieu, ligne de tâche, ligne de texte.
const metrics={
  corniche:{chars:58,top:220,photo:40,sections:72,entries:46,places:21,tasks:21,texts:19.5,rows:0,side:{top:438,contact:31,chars:23,line:21.3,gap:10}},
  kedougou:{chars:62,top:-70,photo:0,sections:122,entries:43,places:25,tasks:22.6,texts:20.5,rows:0,side:{top:407,contact:28.5,chars:27,line:22.5,gap:12,photo:150}},
  saloum:{chars:59,top:198,photo:0,sections:55,entries:68.5,places:17,tasks:21.2,texts:23,rows:0,side:{top:254,contact:31.6,chars:28,line:21.6,gap:10,photo:234}},
  manjak:{chars:78,top:351,photo:24,sections:24,entries:40,places:22,tasks:23.6,texts:22,rows:29},
  goree:{chars:76,top:369,photo:110,sections:24,entries:48.5,places:16,tasks:22.4,texts:24.3,rows:21},
  plateau:{chars:108,top:188,photo:18,sections:74,entries:44,places:21.5,tasks:21.7,texts:19.6,rows:21}
};
function count(text,size){return text.split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil(x.length/size)),0);}
function features(d,id){
  const single=!metrics[id].side,size=metrics[id].chars;
  const f={sections:0,entries:0,places:0,tasks:0,texts:0,rows:0};
  for(const part of single?[...d.main,...d.side]:d.main){
    f.sections++;
    if(side(part)){
      const list=items(part.groups);
      f.rows+=!list?count(part.groups.join('\n'),size):id==='manjak'?Math.ceil(list.length/3)*(part.label==='Langues'?2:1):count(list.join(', '),size);
    }else if(part.label==='Profil'||!part.label)f.texts+=count(part.groups.join('\n'),size);
    else for(const x of entries(part.groups)){
      if(x.text){f.texts+=count(x.text,size);continue;}
      f.entries++;if(x.place)f.places++;
      for(const y of [...x.tasks||[],...x.notes||[]])f.tasks+=count(y,size-3);
    }
  }
  return f;
}
function sideHeight(d,id){
  const s=metrics[id].side;
  if(!s)return 0;
  const list=d.side.flatMap(part=>(items(part.groups)||part.groups).map(x=>({x,level:part.label==='Langues'&&/[(:]/.test(x)})));
  return s.top+(d.photo&&s.photo||0)+d.contact.length*s.contact+list.reduce((n,{x,level})=>n+count(x,level?99:s.chars)*s.line+s.gap+(level?19.5:0),0);
}
function height(d,id){
  const m=metrics[id],f=features(d,id);
  const extra=(d.extra||0)+(d.contact.join('').length>70?20:0);
  return Math.max(m.top+(d.photo?m.photo:0)+Object.keys(f).reduce((n,k)=>n+f[k]*m[k],0),sideHeight(d,id))+extra;
}
// Une page jusqu’à 1 075 px estimés ; un léger dépassement est réduit (10 % au plus) pour garder une seule page.
const onePage=1075,shrinkable=1190;

const date=/^\d{1,2}(?:er)? \S+ \d{4}$/;
function letterBody(blocks){
  return '<main class="lt">'+blocks.map((block,i)=>'<p'+(/^Objet\s*:/.test(block)?' class="ob"':date.test(block)?' class="da"':i&&i===blocks.length-1?' class="si"':'')+'>'+html(block)+'</p>').join('')+'</main>';
}

/** Document complet, autonome et sans réseau. ios : marges données par l’impression ; pages:'plusieurs' les impose au second passage. */
function renderDocument(text,mode,name,screen,{color,photo,ios=false,pages='auto'}={}){
  const id=templateOf(name),model=templates[id],accent=color||model.color;
  const source=readCV(text);
  const d={...source,photo:mode==='cv'?photo:'',main:source.sections.filter(x=>!side(x)),side:source.sections.filter(side)};
  let blocks=[];
  if(mode!=='cv'){
    blocks=text.replace(/\r\n?/g,'\n').trim().split(/\n\s*\n/).slice(1);
    d.title='';
  }
  model.prepare(d,mode);
  const tall=mode==='cv'?height(d,id):330+blocks.length*14+count(blocks.join('\n'),88)*23.4;
  const long=pages==='plusieurs'||tall>shrinkable;
  const zoom=!screen&&!long&&tall>onePage?Math.floor(onePage/tall*1000)/1000:1;
  const ground=model.ground?.(accent,mode,!!color);
  const fonts=require('./policesCv');
  const face=model.fonts.map(f=>`@font-face{font-family:"${f}";font-weight:${fonts[f][0]};${f==='Archivo'?'font-stretch:78% 100%;':''}src:url(data:font/woff2;base64,${fonts[f][1]}) format("woff2")}`).join('');
  const margins=ios?'@page{size:A4;margin:0}':'@page{size:A4;margin:14mm 0}@page:first{margin:0 0 '+(long?'14mm':'0')+'}';
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'">
    ${screen?'<meta name="viewport" content="width=794">':''}
    <style>${face}${margins}
    *,*:before,*:after{box-sizing:border-box;margin:0;padding:0}html{-webkit-print-color-adjust:exact;print-color-adjust:exact;-webkit-text-size-adjust:100%}
    body{position:relative;line-height:1.5;background:${ground||'#fff'};overflow-wrap:anywhere;${long&&!screen?'':'min-height:'+Math.floor(1122/zoom)+'px;'}${zoom<1?'zoom:'+zoom+';':''}}body:after{content:"";display:block;clear:both}
    svg,img{display:block}ul{list-style:none}h1{line-height:1;text-wrap:balance}img{width:100%;height:100%;object-fit:cover}.fa{fill:${accent}}small{display:block;font-size:13px;opacity:.78}
    .h{display:flex;justify-content:space-between;align-items:baseline;gap:16px}.h span{white-space:nowrap}.e+.e,.t+.e,.e+.t{margin-top:19px}.t+.t{margin-top:8px}.e ul,.no{margin-top:5px}.e li{position:relative;padding-left:16px}.e li:before{content:"";position:absolute;left:1px;top:8px;width:6px;height:6px;border-radius:50%}
    .e,.t,.i li{break-inside:avoid}h2,.h{break-after:avoid}p{orphans:2;widows:2}
    ${model.css(d,accent,!!color)}
    .lt{float:none;width:auto;margin:0;padding:38px 62px 40px;font-size:14.6px;line-height:1.6;color:#232a2c}.lt p{margin-bottom:14px}.lt .da{text-align:right}.lt .ob{font-weight:700;font-size:16px;color:${accent};margin:22px 0}.lt .si{text-align:right;font-weight:700;margin-top:26px;break-before:avoid}
    .lt{${{corniche:'padding:64px 56px 40px',saloum:'padding-left:80px',manjak:'padding:20px 60px 40px',goree:'padding-left:76px;padding-right:76px'}[id]||''}}
    ${screen?'html{background:#e2e4e6}body{width:794px;margin:10px auto}':''}
    </style></head><body>${mode==='cv'?model.cv(d,long):model.lettre(d,long)+letterBody(blocks)}</body></html>`;
}
module.exports={templates,templateOf,readCV,renderDocument};
