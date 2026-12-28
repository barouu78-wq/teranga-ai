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
  function iso(raw){
    const value=raw.replace(/^(\d\d)\/(\d\d)\/(\d{4})$/,'$3-$2-$1');
    const date=new Date(value+'T00:00:00Z');
    if(!/^\d{4}-\d\d-\d\d$/.test(value)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==value)
      throw Error('Vérifie les dates au format JJ/MM/AAAA.');
    return value;
  }
  const arrival=iso(start),departure=iso(end);
  const duration=(Date.parse(departure)-Date.parse(arrival))/86400000;
  if(duration<=0||duration>90)throw Error('Choisis un retour entre 1 et 90 jours après le départ.');
  return {arrival,departure};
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
function planText(data){
  const plan=data?.plan;
  const clean=x=>typeof x==='string'?x.trim():'';
  const lines=[clean(plan?.summary)];
  if(Array.isArray(plan?.days))plan.days.slice(0,91).forEach((d,i)=>{
    const entries=[clean(d?.title),clean(d?.region)].filter(Boolean);
    const detail=[];
    for(const [key,label] of [['morning','Matin'],['afternoon','Après-midi'],['evening','Soir'],['transport','Transport']])
      if(clean(d?.[key]))detail.push(label+' · '+clean(d[key]));
    if(entries.length||detail.length)lines.push(['Jour '+(i+1),...entries].join(' · ')+'\n'+detail.join('\n'));
  });
  if(Array.isArray(plan?.practical_notes))lines.push(...plan.practical_notes.map(clean));
  return lines.filter(Boolean).join('\n\n')||clean(data?.itinerary);
}
function keepPlan(previous,data,start,end){
  const text=planText(data);
  return text?{text,start,end}:previous;
}
module.exports={keepPlan,service,dates,planScript,planText};
