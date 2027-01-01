import React,{useEffect,useState} from 'react';
import {ActivityIndicator,AppState,Pressable,ScrollView,Text,TextInput,View} from 'react-native';
const {coordinates,convert,forecast,weatherURL}=require('./practical');
const {catalogue,findItems}=require('./guide');
const {themed}=require('./theme');
const {tr}=require('./langue');
const useTheme=themed(({ink,card,muted,accent,line})=>({
  body:{fontSize:16,lineHeight:24,color:ink},title:{fontSize:26,fontWeight:'800',color:ink},
  note:{color:muted,lineHeight:21},card:{backgroundColor:card,borderRadius:20,padding:16,gap:9},
  input:{backgroundColor:card,borderRadius:14,minHeight:52,fontSize:18,color:ink,paddingHorizontal:14,borderColor:line,borderWidth:1},
  result:{color:accent,fontWeight:'800',fontSize:30},row:{flexDirection:'row',flexWrap:'wrap',gap:6}
}));
function Action({name,press,selected=false}){
  const {primary,onPrimary,card,accent}=useTheme();
  return <Pressable onPress={press} accessibilityRole="button" accessibilityState={{selected}}
    style={{padding:12,borderRadius:15,minHeight:46,justifyContent:'center',backgroundColor:selected?primary:card}}>
    <Text style={{fontWeight:'700',color:selected?onPrimary:accent}}>{name}</Text>
  </Pressable>;
}
function Money(){
  const {s,muted}=useTheme();
  const [raw,setRaw]=useState('100'),[reverse,setReverse]=useState(false);
  const number=convert(raw,reverse);
  return <>
    <Text style={s.title}>{tr('Convertisseur')}</Text>
    <View style={s.row}>{['EUR → FCFA','FCFA → EUR'].map((name,i)=>
      <Action key={name} name={name} selected={reverse===!!i} press={()=>setReverse(!!i)}/>)}</View>
    <Text style={s.body}>{reverse?tr('Montant en francs CFA'):tr('Montant en euros')}</Text>
    <TextInput value={raw} onChangeText={setRaw} accessibilityLabel={tr('Montant')} placeholder={tr('Montant')} placeholderTextColor={muted}
      keyboardType="decimal-pad" maxLength={18} style={s.input}/>
    <View style={s.card}>
      {number===null?<Text style={s.note}>{tr('Saisis un montant positif avec deux décimales au maximum.')}</Text>:
        <Text style={s.result} accessibilityLiveRegion="polite">{number.toLocaleString('fr-FR',{maximumFractionDigits:reverse?2:0})}{reverse?' €':' FCFA'}</Text>}
      <Text style={s.note}>{tr('1 € = 655,957 FCFA (XOF) · Parité BCEAO, hors frais et commissions.')}</Text>
    </View>
  </>;
}
function Weather(){
  const {s,accent}=useTheme();
  const [city,setCity]=useState('Dakar'),[attempt,retry]=useState(0),[result,setResult]=useState(null);
  useEffect(()=>{
    const refresh=()=>retry(i=>i+1);
    const sub=AppState.addEventListener('change',state=>{if(state==='active')refresh();});
    const interval=setInterval(refresh,30*60*1000);
    return ()=>{sub.remove();clearInterval(interval);};
  },[]);
  useEffect(()=>{
    const ctrl=new AbortController();
    const timer=setTimeout(()=>ctrl.abort(),12000);
    let live=true;
    setResult(null);
    async function read(){
      try{
        const r=await fetch(weatherURL(city),{signal:ctrl.signal});
        if(!r.ok)throw Error();
        const value=forecast(await r.json());
        if(live)setResult({...value,city});
      }catch{if(live)setResult({city,failed:true});}
      finally{clearTimeout(timer);}
    }
    read();
    return ()=>{live=false;clearTimeout(timer);ctrl.abort();};
  },[city,attempt]);
  return <>
    <Text style={s.title}>{tr('Météo ·')} {city}</Text>
    {result?.city!==city?<ActivityIndicator color={accent}/>:result.failed?
      <Text style={s.body}>{tr('Météo indisponible pour le moment.')}</Text>:
      <View style={s.card}>
        <Text style={s.result}>{result.temperature} °C</Text>
        <Text style={s.note}>{tr('À')} {result.time}{tr(', heure de Dakar')}</Text>
        {Number.isFinite(result.humidity)&&<Text style={s.body}>{tr('Humidité ·')} {result.humidity} %</Text>}
        {Number.isFinite(result.wind)&&<Text style={s.body}>{tr('Vent ·')} {result.wind} km/h</Text>}
        {result.days.map(day=><Text key={day.date} style={s.body}>{day.date.slice(5).split('-').reverse().join('/')} · {day.min} {tr('à')} {day.max} °C{Number.isFinite(day.rain)?tr(' · Pluie ')+day.rain+' %':''}</Text>)}
      </View>}
    <Text style={s.note}>{tr('Prévisions Open-Meteo · Coordonnées de la ville uniquement')}</Text>
    <Action name={tr('Actualiser')} press={()=>retry(i=>i+1)}/>
    <View style={s.row}>{Object.keys(coordinates).map(name=>
      <Action key={name} name={name} selected={name===city} press={()=>setCity(name)}/>)}</View>
  </>;
}
function Transport({online}){
  const {s,muted}=useTheme();
  const [search,setSearch]=useState('');
  const list=findItems(catalogue.Lieux.filter(x=>x.access),search);
  const [count,setCount]=useState(8);
  return <>
    <Text style={s.title}>{tr('Comment y aller ?')}</Text>
    <Text style={s.note}>{tr('Guide hors connexion · Vérifie les tarifs et les horaires avant de partir.')}</Text>
    <TextInput value={search} onChangeText={v=>{setSearch(v);setCount(8);}} style={s.input} accessibilityLabel={tr('Destination')}
      placeholder={tr('Lieu ou région')} placeholderTextColor={muted}/>
    <Action name={tr('Guide des transports')} press={online}/>
    <Text style={s.note}>{list.length} {tr('destination(s)')}</Text>
    {list.slice(0,count).map(item=><View key={item.key} style={s.card}>
      <Text style={s.note}>{item.label}</Text><Text style={[s.body,{fontWeight:'800'}]}>{item.title}</Text>
      <Text selectable style={s.body}>{item.access}</Text>
    </View>)}
    {count<list.length&&<Action name={tr('Voir plus')} press={()=>setCount(count+8)}/>}
  </>;
}
export default function PracticalScreen({kind,close,online}){
  const {paper}=useTheme();
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}><Action name={tr('Retour')} press={close}/></View>
    <ScrollView keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets contentContainerStyle={{padding:16,gap:14}}>
      {kind==='money'?<Money/>:kind==='weather'?<Weather/>:<Transport online={online}/>}
    </ScrollView>
  </View>;
}
