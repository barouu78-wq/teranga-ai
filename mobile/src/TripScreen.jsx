import React,{useEffect,useImperativeHandle,useRef,useState} from 'react';
import {ActivityIndicator,Alert,AppState,Keyboard,Platform,Pressable,ScrollView,Share,Text,TextInput,View} from 'react-native';
import * as Speech from 'expo-speech';
import * as Print from 'expo-print';
import DateTimePicker from '@react-native-community/datetimepicker';
const {calendar,formatDay}=require('./calendar');
import {WebView} from 'react-native-webview';
import Session from './Session';
import * as Coffre from './coffre';
const {request}=require('./chat');
const {catalogue}=require('./guide');
const {travelHTML,circuits,circuitPlan,regions:regionCoords,mapSource,editPlan,dates,retainReturn,planScript,keepPlan,readPlan}=require('./trip');
const {themed}=require('./theme');
const {tr}=require('./langue');
const planKey='teranga.voyage.v1';
const useTheme=themed(()=>({}));
export default function TripScreen({close,profile,lang,backRef}){
  const {ink,paper,accent,muted,card,primary,onPrimary,line,error,dark}=useTheme();
  const [start,setStart]=useState(''),[end,setEnd]=useState('');
  const [picker,pick]=useState(null);
  function openCalendar(returning){
    Keyboard.dismiss();
    pick({...calendar(returning?start:'',returning?end:start),returning});
  }
  function applyDate(value){
    const formatted=formatDay(value);
    if(!formatted){pick(null);return;}
    if(picker.returning)setEnd(formatted);
    else{
      setStart(formatted);
      setEnd(current=>retainReturn(formatted,current));
    }
    pick(null);
    setMessage('');
  }
  const [adults,setAdults]=useState('1'),[children,setChildren]=useState('0');
  const [budget,setBudget]=useState('Confort'),[pace,setPace]=useState('Équilibré');
  const [regions,setRegions]=useState([]),[interests,setInterests]=useState([]);
  const [result,setResult]=useState(null),[message,setMessage]=useState('');
  const [day,selectDay]=useState(null),[map,showMap]=useState(false),[surprise,setSurprise]=useState(false);
  const [speaking,speak]=useState(false);
  const days=result?.plan?.days||[];
  // L’itinéraire est chiffré sur le téléphone : après une courte pause, ou aussitôt que l’écran se ferme.
  const stored=useRef(null),latest=useRef(null),flush=useRef(()=>{});
  latest.current=result;
  flush.current=()=>{
    const plan=latest.current;
    if(!plan||plan===stored.current)return;
    stored.current=plan;
    Coffre.setItem(planKey,JSON.stringify(plan)).catch(()=>{
      stored.current=null;setMessage(tr('Itinéraire non enregistré sur ce téléphone. Partage-le pour en garder une copie.'));
    });
  };
  useEffect(()=>{
    const timer=setTimeout(()=>flush.current(),600);
    return ()=>clearTimeout(timer);
  },[result]);
  useEffect(()=>{
    let live=true;
    Coffre.getItem(planKey).then(raw=>{
      const plan=readPlan(raw);
      if(live&&plan&&!latest.current){stored.current=plan;setResult(plan);}
    }).catch(()=>{if(live)setMessage(tr('Lecture de l’itinéraire enregistré impossible.'));});
    const sub=AppState.addEventListener('change',state=>{if(state!=='active')flush.current();});
    return ()=>{live=false;sub.remove();flush.current();};
  },[]);
  function forget(){
    Alert.alert(tr('Supprimer cet itinéraire ?'),tr('Il sera effacé de ce téléphone.'),[
      {text:tr('Annuler'),style:'cancel'},
      {text:tr('Supprimer'),style:'destructive',onPress:async()=>{
        try{await Coffre.removeItem(planKey);stored.current=null;setResult(null);}
        catch{Alert.alert(tr('Suppression impossible.'));}
      }}]);
  }
  const uri=mapSource(days.map(d=>d.region));
  const speech=useRef(false);
  function silence(){
    if(speech.current)Speech.stop().catch(()=>{});
    speech.current=false;speak(false);
  }
  useEffect(()=>()=>{if(speech.current)Speech.stop().catch(()=>{});},[]);
  function listen(){
    if(speech.current)return silence();
    speech.current=true;speak(true);
    const chunks=result.text.match(/[\s\S]{1,900}(?:\s|$)|[\s\S]{1,900}/gu)||[];
    function read(){
      if(!speech.current)return;
      if(!chunks.length){speech.current=false;speak(false);return;}
      Speech.speak(chunks.shift(),{language:lang==='en'?'en-US':lang==='wo'?'wo-SN':'fr-FR',onDone:read,
        onError:()=>{silence();setMessage(tr('Lecture indisponible.'));}});
    }
    read();
  }
  function change(key,value){
    setResult(old=>editPlan(old,day,key,value));
  }
  function confirmReplace(action){
    if(!result?.edited)return action();
    Alert.alert(tr('Remplacer ton itinéraire modifié ?'),tr('Partage ton itinéraire pour en garder une copie avant de le remplacer.'),[
      {text:tr('Conserver'),style:'cancel'},{text:tr('Remplacer'),onPress:action}]);
  }
  const [viewing,setViewing]=useState(false);
  const [job,setJob]=useState(null),active=useRef(null),scroll=useRef(null);
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);
  const title={color:ink,fontWeight:'800',fontSize:19};
  const text={color:ink,fontSize:16,lineHeight:24};
  function button(label,action,selected=false){
    return <Pressable key={label} accessibilityRole="button" onPress={action}
      style={{minHeight:46,justifyContent:'center',borderRadius:15,padding:12,backgroundColor:selected?primary:card}}>
      <Text style={{color:selected?onPrimary:ink,fontWeight:'700',textAlign:'center'}}>{tr(label)}</Text></Pressable>;
  }
  function choices(label,options,value,set,multi=false){
    return <><Text style={title}>{label}</Text><View style={{flexDirection:'row',flexWrap:'wrap',gap:6}}>
      {options.map(v=>button(v,()=>set(multi?(value.includes(v)?value.filter(x=>x!==v):[...value,v]):v),multi?value.includes(v):value===v))}
    </View></>;
  }
  function field(label,value,set,date=false){
    return <View style={{flex:1,gap:5}}><Text style={{color:muted}}>{label}</Text>
      <TextInput value={value} accessibilityLabel={label} keyboardType="number-pad" placeholder={date?tr('JJ/MM/AAAA'):'0'}
        placeholderTextColor={muted} maxLength={date?10:2} style={{color:ink,backgroundColor:card,borderColor:line,borderWidth:1,borderRadius:14,minHeight:50,padding:10,fontSize:16}}
        onFocus={()=>pick(null)} onChangeText={raw=>{
          const digits=raw.replace(/\D/g,'').slice(0,date?8:2);
          const next=date?[digits.slice(0,2),digits.slice(2,4),digits.slice(4)].filter(Boolean).join('/'):digits;
          set(next);
          if(date&&set===setStart)setEnd(current=>retainReturn(next,current));
        }}/>
      {date&&button(value?tr('Modifier la date'):tr('Calendrier'),()=>openCalendar(set===setEnd))}
    </View>;
  }
  function top(){scroll.current?.scrollTo({y:0,animated:false});}
  useImperativeHandle(backRef,()=>back);
  function back(){
    Keyboard.dismiss();
    if(picker){pick(null);return;}
    if(active.current){finish(active.current,{cancel:true});return;}
    silence();showMap(false);
    if(day!==null){selectDay(null);top();return;}
    if(viewing){setViewing(false);setMessage('');top();return;}
    if(!surprise&&!start&&!end&&!regions.length&&!interests.length&&adults==='1'&&children==='0'&&budget==='Confort'&&pace==='Équilibré'){
      close();return;
    }
    Alert.alert(tr('Quitter le voyage ?'),result?tr('Tes choix seront effacés. Ton itinéraire reste enregistré sur ce téléphone.'):tr('Tes choix seront effacés.'),[
      {text:tr('Rester'),style:'cancel'},{text:tr('Quitter'),style:'destructive',onPress:close}
    ]);
  }
  function submit(){
    if(active.current)return;
    pick(null);Keyboard.dismiss();top();
    try{
      const range=dates(start,end);
      if(+adults<1||+adults>20||+children>20)throw Error(tr('Choisis 1 à 20 adultes et 0 à 20 enfants.'));
      const {audience}=request('voyage',[],lang,profile);
      const task={script:planScript({...range,lang,audience,adults:+adults,children:+children,budget,pace,regions,interests,surprise})+';true;'};
      active.current=task;
      task.timer=setTimeout(()=>finish(task,null),105000);
      setMessage('');setJob(task);
    }catch(e){setMessage(e.message);}
  }
  function finish(task,data){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);active.current=null;setJob(null);
    const next=keepPlan(result,data,start,end);
    const success=next!==result;
    if(success){setResult(next);setViewing(true);}
    setMessage(success||data?.cancel?'':data?.error===429?tr('Trop de demandes. Réessaie plus tard.'):tr('Itinéraire indisponible. Tes choix sont conservés, tu peux réessayer.'));
    top();
  }
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}>{button(tr('Retour'),back)}</View>
    <ScrollView ref={scroll} keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets contentContainerStyle={{padding:16,gap:14}}>
      <Text style={{color:accent,fontWeight:'800',letterSpacing:2}}>{tr('TERANGA AI · VOYAGE')}</Text>
      <Text accessibilityRole="header" style={[title,{fontSize:29}]}>{tr('Mon voyage au Sénégal')}</Text>
      {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
      {job?<><ActivityIndicator color={accent}/><Text style={text}>{tr('Teranga prépare ton itinéraire…')}</Text>
        {button(tr('Annuler'),()=>finish(job,{cancel:true}))}
        <Session script={job.script} receive={data=>finish(job,data)} fail={code=>finish(job,{error:code})}/></>:viewing&&result?<><Text style={title}>{result.start} → {result.end}</Text>
          {days.length>0&&<>
            <Text style={{color:muted}}>{result.start==='Circuit'
              ?tr('Ce circuit hors connexion n’a pas de dates de séjour.')
              :tr('Les dates du séjour restent inchangées. Les journées au-delà de la veille du retour sont marquées « date à définir ».')}</Text>
            <ScrollView horizontal keyboardShouldPersistTaps="handled" contentContainerStyle={{gap:6}}>
              {days.map((d,i)=>button(tr('Jour ')+(i+1),()=>{silence();showMap(false);selectDay(i);top();},day===i))}
            </ScrollView>
          </>}
          {days[day]?<>
            <Text style={title}>{tr('Jour')} {day+1} {tr('sur')} {days.length}</Text>
            {choices(tr('Région'),Object.keys(regionCoords),days[day].region,v=>change('region',v))}
            {Object.entries({title:tr('Titre'),morning:tr('Matin'),afternoon:tr('Après-midi'),evening:tr('Soir'),transport:tr('Transport')}).map(([key,label])=>
              <View key={day+'-'+key}><Text style={text}>{label}</Text>
                <TextInput multiline scrollEnabled={false} accessibilityLabel={label} value={days[day][key]||''}
                  style={[text,{backgroundColor:card,borderRadius:14,minHeight:52,padding:12}]} onChangeText={v=>change(key,v)}/>
              </View>)}
            {day>0&&button(tr('Monter ce jour'),()=>{change('up');selectDay(day-1);top();})}
            {day<days.length-1&&button(tr('Descendre ce jour'),()=>{change('down');selectDay(day+1);top();})}
            {days.length<91&&button(tr('Ajouter une journée après'),()=>{change('add');selectDay(day+1);top();})}
            {days.length>1&&button(tr('Supprimer ce jour'),()=>Alert.alert(tr('Retirer le jour ')+(day+1)+' ?',undefined,[
              {text:tr('Annuler'),style:'cancel'},{text:tr('Supprimer'),style:'destructive',onPress:()=>{change('remove');back();}}]))}
            {button(tr('Voir les modifications'),back,true)}
          </>:<>
          {!!uri&&button(map?tr('Masquer la carte'):tr('Afficher la carte · OpenStreetMap'),()=>showMap(!map))}
          {map&&!!uri&&<View style={{height:260}}>
            <WebView source={{uri}} originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never"
              onShouldStartLoadWithRequest={r=>r.url===uri} onOpenWindow={()=>{}}
              onError={()=>{showMap(false);setMessage(tr('Carte indisponible. Ton voyage reste accessible.'));}}/>
          </View>}
          {button(speaking?tr('Arrêter la lecture'):tr('Écouter le voyage'),listen)}
          <Text selectable style={text}>{result.text}</Text>
          {button(tr('Imprimer ou enregistrer en PDF'),()=>Print.printAsync({html:travelHTML(result)}).catch(()=>setMessage(tr('Impression annulée ou indisponible.'))))}
          {button(tr('Partager mon itinéraire'),()=>Share.share({message:result.start+' → '+result.end+'\n'+result.text}).catch(()=>setMessage(tr('Partage indisponible.'))),true)}
          {button(tr('Modifier mes choix'),back)}</>}</>:<>
        {!!result&&button(tr('Revoir mon itinéraire · ')+result.start+' → '+result.end,()=>{
          Keyboard.dismiss();pick(null);setMessage('');setViewing(true);top();
        })}
        {!!result&&button(tr('Supprimer cet itinéraire'),forget)}
        <View style={{flexDirection:'row',gap:10}}>{field(tr('Départ'),start,setStart,true)}{field(tr('Retour prévu'),end,setEnd,true)}</View>
        {picker&&<View>
          <DateTimePicker key={String(picker.returning)} mode="date" value={picker.value}
            display={Platform.OS==='ios'?'spinner':'default'} minimumDate={picker.min} maximumDate={picker.max}
            themeVariant={dark?'dark':'light'}
            onDismiss={()=>pick(null)}
            onValueChange={(_,date)=>Platform.OS==='ios'?pick({...picker,value:date}):applyDate(date)}/>
          {Platform.OS==='ios'&&<View style={{flexDirection:'row',justifyContent:'space-between'}}>
            {button(tr('Annuler'),()=>pick(null))}
            {button(tr('Valider'),()=>applyDate(picker.value),true)}
          </View>}
        </View>}
        <View style={{flexDirection:'row',gap:10}}>{field(tr('Adultes'),adults,setAdults)}{field(tr('Enfants'),children,setChildren)}</View>
        {choices(tr('Budget'),['Économique','Confort','Premium','Luxe'],budget,setBudget)}
        {choices(tr('Rythme'),['Relax','Équilibré','Intensif'],pace,setPace)}
        {choices(tr('Envies'),['Plages','Culture & histoire','Cuisine','Nature','Dakar','Îles','Faune','Musique & vie nocturne','Famille'],interests,setInterests,true)}
        {choices(tr('Régions au choix'),catalogue.Régions.map(x=>x.title),regions,setRegions,true)}
        {button(surprise?tr('✓ Teranga choisit pour moi'):tr('Laisser Teranga choisir'),()=>setSurprise(!surprise),surprise)}
        {button(tr('Créer mon itinéraire'),()=>confirmReplace(submit),true)}
        <Text style={title}>{tr('Circuits hors connexion')}</Text>
        {circuits.map(c=>button(c.titre,()=>confirmReplace(()=>{
          Keyboard.dismiss();pick(null);setResult(circuitPlan(c));setViewing(true);setMessage('');top();
        })))}
      </>}
    </ScrollView>
  </View>;
}
