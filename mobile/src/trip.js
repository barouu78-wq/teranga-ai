const {session}=require('./chat');
function service(path){
  if(path==='/meteo-dakar')return {kind:'weather'};
  if(path==='/transport-senegal')return {kind:'transport'};
  if(path==='/trip-planner')return {trip:true};
  if(path==='/cv')return {documents:'cv'};
  if(path==='/lettre-de-motivation')return {documents:'lettre'};
  return Object.prototype.hasOwnProperty.call(require('./services.json'),path)?{guide:path}:null;
}
function dates(start,end){
  const arrival=iso(start),departure=iso(end);
  const duration=(Date.parse(departure)-Date.parse(arrival))/86400000;
  if(duration<=0||duration>90)throw Error('Choisis un retour entre 1 et 90 jours après le départ.');
  return {arrival,departure};
}
function iso(raw){
  const value=typeof raw==='string'?raw.replace(/^(\d\d)\/(\d\d)\/(\d{4})$/,'$3-$2-$1'):'';
  const date=new Date(value+'T00:00:00Z');
  if(!/^\d{4}-\d\d-\d\d$/.test(value)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==value)
    throw Error('Vérifie les dates au format JJ/MM/AAAA.');
  return value;
}
function retainReturn(start,end){
  if(!end)return '';
  let arrival,departure;
  try{arrival=iso(start);}catch{return end;}
  try{departure=iso(end);}catch{return '';}
  const duration=(Date.parse(departure)-Date.parse(arrival))/86400000;
  return duration>0&&duration<=90?end:'';
}
function planDayDate(start,end,index){
  if(!Number.isInteger(index)||index<0)return null;
  let range;
  try{range=dates(start,end);}catch{return null;}
  const first=Date.parse(range.arrival+'T00:00:00Z'),last=Date.parse(range.departure+'T00:00:00Z');
  const day=first+index*86400000;
  if(day>=last)return 'date à définir';
  const iso=new Date(day).toISOString();
  return iso.slice(8,10)+'/'+iso.slice(5,7)+'/'+iso.slice(0,4);
}
function planScript(body){
  return `(async function(){
    if(location.href!==${JSON.stringify(session)}||window.planStarted)return;
    window.planStarted=true;
    const emit=x=>window.ReactNativeWebView.postMessage(JSON.stringify(x));
    try{
      const opt={credentials:'same-origin',cache:'no-store',redirect:'error'};
      const csrf=await fetch('/csrf',opt);
      if(!csrf.ok)return emit({error:csrf.status});
      const {token}=await csrf.json();
      if(!token)return emit({error:403});
      const res=await fetch('/api/trip-planner',{...opt,method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':token},
        body:${JSON.stringify(JSON.stringify(body))}});
      if(!res.ok)return emit({error:res.status});
      const data=await res.json();
      emit({plan:data.plan,itinerary:data.itinerary});
    }catch{emit({error:500});}
  })()`;
}
function planText(data,start,end){
  const plan=data?.plan;
  const clean=x=>typeof x==='string'?x.trim():'';
  const lines=[clean(plan?.summary)];
  if(Array.isArray(plan?.days))plan.days.slice(0,91).forEach((d,i)=>{
    const date=planDayDate(start,end,i);
    const heading=['Jour '+(i+1),date].filter(Boolean).join(' · ');
    const entries=[clean(d?.title),clean(d?.region)].filter(Boolean);
    const detail=[];
    for(const [key,label] of [['morning','Matin'],['afternoon','Après-midi'],['evening','Soir'],['transport','Transport']])
      if(clean(d?.[key]))detail.push(label+' · '+clean(d[key]));
    if(entries.length||detail.length)lines.push([heading,...entries].join(' · ')+'\n'+detail.join('\n'));
  });
  if(Array.isArray(plan?.practical_notes))lines.push(...plan.practical_notes.map(clean));
  return lines.filter(Boolean).join('\n\n')||clean(data?.itinerary);
}
const regions={"Dakar": [14.7167, -17.4677], "Diourbel": [14.65, -16.2333], "Fatick": [14.3333, -16.4167], "Kaffrine": [14.1059, -15.5508], "Kaolack": [14.15, -16.0833], "Kédougou": [12.56, -12.18], "Kolda": [12.8833, -14.95], "Louga": [15.6167, -16.2167], "Matam": [15.6559, -13.2554], "Saint-Louis": [16.0326, -16.4818], "Sédhiou": [12.7081, -15.5569], "Tambacounda": [13.77, -13.67], "Thiès": [14.7833, -16.9167], "Ziguinchor": [12.5833, -16.2667]};
const circuits=[{"titre": "Dakar en 3 jours", "description": "Dakar en 3 jours : Plateau et Médina, Gorée et la Corniche, les Mamelles et les Almadies. Comment aller à chaque étape, avec les sources.", "jours": [["Le Plateau et la Médina", ["musee-civilisations", "marche-kermel", "grande-mosquee-dakar"]], ["Gorée et la Corniche", ["goree", "dakar-corniche", "soumbedioune"]], ["Les Mamelles et les Almadies", ["phare-des-mamelles", "mosquee-divinite", "pointe-des-almadies"]]]}, {"titre": "La Petite-Côte et le Sine-Saloum en 5 jours", "description": "Bandia, la Somone, Fadiouth, Palmarin, le delta du Saloum et les cercles de Sine Ngayène en 5 jours. Comment aller à chaque étape, avec les sources.", "jours": [["La réserve de Bandia et la Somone", ["reserve-de-bandia", "somone"]], ["Joal-Fadiouth", ["fadiouth"]], ["Palmarin", ["palmarin"]], ["Le delta du Saloum", ["toubacouta", "reserve-de-fathala"]], ["Les cercles de Sine Ngayène", ["sine-ngayene"]]]}, {"titre": "Saint-Louis et le Nord en 4 jours", "description": "Le lac Rose, le désert de Lompoul, l'île de Saint-Louis, le Djoudj et la Langue de Barbarie en 4 jours. Comment aller à chaque étape, avec les sources.", "jours": [["Le lac Rose et le désert de Lompoul", ["lac-rose", "desert-de-lompoul"]], ["L'île de Saint-Louis", ["saint-louis"]], ["Le parc du Djoudj", ["djoudj"]], ["La Langue de Barbarie et Gandiol", ["langue-de-barbarie", "gandiol"]]]}, {"titre": "La Casamance en 5 jours", "description": "Ziguinchor, Enampore, Oussouye et Mlomp, Elinkine et Carabane, Cap Skirring et Diembéring en 5 jours. Comment aller à chaque étape, avec les sources.", "jours": [["Ziguinchor", ["ziguinchor"]], ["Enampore", ["enampore"]], ["Oussouye et Mlomp", ["oussouye", "mlomp"]], ["Elinkine et Carabane", ["elinkine", "carabane"]], ["Cap Skirring et Diembéring", ["cap-skirring", "diembering"]]]}, {"titre": "Le Sénégal oriental en 4 jours", "description": "Tambacounda, le parc du Niokolo-Koba, Kédougou, Bandafassi et Dindéfelo en 4 jours. Comment aller à chaque étape, avec les sources.", "jours": [["Tambacounda", ["tambacounda"]], ["Le parc du Niokolo-Koba", ["niokolo-koba"]], ["Kédougou et Bandafassi", ["kedougou", "bandafassi"]], ["Dindéfelo", ["dindefello"]]]}];
const fields=['title','region','morning','afternoon','evening','transport'];
function keepPlan(previous,data,start,end){
  const text=planText(data,start,end);
  if(!text)return previous;
  const source=data?.plan;
  if(!Array.isArray(source?.days)||!source.days.length)return {text,start,end};
  const days=source.days.slice(0,91).map(day=>Object.fromEntries(fields.map(k=>[k,typeof day?.[k]==='string'?day[k]:''])));
  if(!days.some(day=>Object.values(day).some(v=>v.trim())))return {text,start,end};
  const plan={days,summary:typeof source.summary==='string'?source.summary:'',
    practical_notes:Array.isArray(source.practical_notes)?source.practical_notes.filter(x=>typeof x==='string'):[]};
  return {text,start,end,plan};
}
function editPlan(result,index,key,value){
  const days=result.plan.days.slice();
  if(!Number.isInteger(index)||!days[index])return result;
  if(key==='remove'&&days.length>1)days.splice(index,1);
  else if(key==='add'&&days.length<91)days.splice(index+1,0,{title:'Nouvelle journée'});
  else if(key==='up'||key==='down'){
    const next=index+(key==='up'?-1:1);
    if(!days[next])return result;
    [days[index],days[next]]=[days[next],days[index]];
  }else if(fields.includes(key)&&typeof value==='string')days[index]={...days[index],[key]:value};
  else return result;
  const plan={...result.plan,days};
  return {...result,plan,text:planText({plan},result.start,result.end),edited:true};
}
function circuitPlan(circuit){
  const places=require('./guide').catalogue.Lieux;
  const days=circuit.jours.map(([title,ids])=>{
    const stops=ids.map(id=>places.find(x=>x.key===id));
    return {title,region:stops[0]?.label,morning:stops[0]?.title,afternoon:stops.slice(1).map(x=>x.title).join(' · '),
      transport:stops.map(x=>x.access?x.title+' — '+x.access:'').filter(Boolean).join('\n')};
  });
  return keepPlan(null,{plan:{days}},'Circuit',circuit.titre);
}
function mapSource(names){
  const points=names.filter(x=>typeof x==='string'&&Object.hasOwn(regions,x)).map(x=>regions[x]);
  if(!points.length)return null;
  const lat=points.map(p=>p[0]),lon=points.map(p=>p[1]);
  const box=[Math.min(...lon)-.8,Math.min(...lat)-.8,Math.max(...lon)+.8,Math.max(...lat)+.8];
  return 'https://www.openstreetmap.org/export/embed.html?bbox='+box.map(x=>x.toFixed(4)).join('%2C')+'&layer=mapnik';
}
function travelHTML(result){
  const text=[result.start+' → '+result.end,result.text].join('\n\n').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>@page{size:A4;margin:18mm}body{font:12pt/1.5 sans-serif;white-space:pre-wrap;overflow-wrap:anywhere}h1{color:#145944}</style></head><body><h1>Teranga AI · Voyage</h1>'+text+'</body></html>';
}
module.exports={travelHTML,regions,circuits,circuitPlan,editPlan,mapSource,keepPlan,service,dates,retainReturn,planScript,planText};
