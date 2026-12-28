import React,{useEffect,useImperativeHandle,useRef,useState} from 'react';
import {ActivityIndicator,Alert,Keyboard,Platform,Pressable,ScrollView,Share,Text,TextInput,View} from 'react-native';
import DateTimePicker from '@react-native-community/datetimepicker';
const {calendar,formatDay}=require('./calendar');
import {WebView} from 'react-native-webview';
const {session,request,decode}=require('./chat');
const {catalogue}=require('./guide');
const {dates,planScript,keepPlan}=require('./trip');
const {themed}=require('./theme');
const source={uri:session};
const useTheme=themed(()=>({}));
export default function TripScreen({close,profile,lang,backRef}){
  const {ink,paper,accent,muted,card,primary,onPrimary,line,error}=useTheme();
  const [start,setStart]=useState(''),[end,setEnd]=useState('');
  const [picker,pick]=useState(null);
  function openCalendar(returning){
    Keyboard.dismiss();
    pick({...calendar(returning?start:'',returning?end:start),returning});
  }
  function applyDate(value){
    const formatted=formatDay(value);
    if(picker.returning)setEnd(formatted);
    else{
      setStart(formatted);
      if(end&&formatDay(calendar(formatted,end).value)!==end)setEnd('');
    }
    pick(null);
    setMessage('');
  }
  const [adults,setAdults]=useState('1'),[children,setChildren]=useState('0');
  const [budget,setBudget]=useState('Confort'),[pace,setPace]=useState('Équilibré');
  const [regions,setRegions]=useState([]),[interests,setInterests]=useState([]);
  const [result,setResult]=useState(null),[message,setMessage]=useState('');
  const [viewing,setViewing]=useState(false);
  const [job,setJob]=useState(null),active=useRef(null),scroll=useRef(null);
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);
  const title={color:ink,fontWeight:'800',fontSize:19};
  const text={color:ink,fontSize:16,lineHeight:24};
  function button(label,action,selected=false){
    return <Pressable key={label} accessibilityRole="button" onPress={action}
      style={{minHeight:46,justifyContent:'center',borderRadius:15,padding:12,backgroundColor:selected?primary:card}}>
      <Text style={{color:selected?onPrimary:ink,fontWeight:'700',textAlign:'center'}}>{label}</Text></Pressable>;
  }
  function choices(label,options,value,set,multi=false){
    return <><Text style={title}>{label}</Text><View style={{flexDirection:'row',flexWrap:'wrap',gap:6}}>
      {options.map(v=>button(v,()=>set(multi?(value.includes(v)?value.filter(x=>x!==v):[...value,v]):v),multi?value.includes(v):value===v))}
    </View></>;
  }
  function field(label,value,set,date=false){
    return <View style={{flex:1,gap:5}}><Text style={{color:muted}}>{label}</Text>
      <TextInput value={value} accessibilityLabel={label} keyboardType="number-pad" placeholder={date?'JJ/MM/AAAA':'0'}
        placeholderTextColor={muted} maxLength={date?10:2} style={{color:ink,backgroundColor:card,borderColor:line,borderWidth:1,borderRadius:14,minHeight:50,padding:10,fontSize:16}}
        onFocus={()=>pick(null)} onChangeText={raw=>{
          const digits=raw.replace(/\D/g,'').slice(0,date?8:2);
          set(date?[digits.slice(0,2),digits.slice(2,4),digits.slice(4)].filter(Boolean).join('/'):digits);
        }}/>
      {date&&button(value?'Modifier la date':'Calendrier',()=>openCalendar(set===setEnd))}
    </View>;
  }
  function top(){scroll.current?.scrollTo({y:0,animated:false});}
  useImperativeHandle(backRef,()=>back);
  function back(){
    Keyboard.dismiss();
    if(picker){pick(null);return;}
    if(active.current){finish(active.current,{cancel:true});return;}
    if(viewing){setViewing(false);setMessage('');top();return;}
    if(!result&&!start&&!end&&!regions.length&&!interests.length&&adults==='1'&&children==='0'&&budget==='Confort'&&pace==='Équilibré'){
      close();return;
    }
    Alert.alert('Quitter le voyage ?','Tes choix et ton itinéraire seront effacés de cet écran.',[
      {text:'Rester',style:'cancel'},{text:'Quitter',style:'destructive',onPress:close}
    ]);
  }
  function submit(){
    if(active.current)return;
    pick(null);Keyboard.dismiss();top();
    try{
      const range=dates(start,end);
      if(+adults<1||+adults>20||+children>20)throw Error('Choisis 1 à 20 adultes et 0 à 20 enfants.');
      const {audience}=request('voyage',[],lang,profile);
      const task={script:planScript({...range,lang,audience,adults:+adults,children:+children,budget,pace,regions,interests,surprise:false})+';true;'};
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
    setMessage(success||data?.cancel?'':data?.error===429?'Trop de demandes. Réessaie plus tard.':'Itinéraire indisponible. Tes choix sont conservés, tu peux réessayer.');
    top();
  }
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}>{button('Retour',back)}</View>
    <ScrollView ref={scroll} keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets contentContainerStyle={{padding:16,gap:14}}>
      <Text style={{color:accent,fontWeight:'800',letterSpacing:2}}>TERANGA AI · VOYAGE</Text>
      <Text accessibilityRole="header" style={[title,{fontSize:29}]}>Mon voyage au Sénégal</Text>
      {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
      {job?<><ActivityIndicator color={accent}/><Text style={text}>Teranga prépare ton itinéraire…</Text>
        {button('Annuler',()=>finish(job,{cancel:true}))}
        <View pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={{width:2,height:2,opacity:0}}>
          <WebView source={source} injectedJavaScript={job.script} injectedJavaScriptForMainFrameOnly
            originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never" onOpenWindow={()=>{}}
            onShouldStartLoadWithRequest={r=>r.url===session} onError={()=>finish(job,null)} onHttpError={({nativeEvent:e})=>finish(job,{error:e.statusCode})}
            onRenderProcessGone={()=>finish(job,null)} onContentProcessDidTerminate={()=>finish(job,null)}
            onMessage={({nativeEvent:e})=>finish(job,decode(e.url,e.data))}/>
        </View></>:viewing&&result?<><Text style={title}>{result.start} → {result.end}</Text>
          <Text selectable style={text}>{result.text}</Text>
          {button('Partager mon itinéraire',()=>Share.share({message:result.start+' → '+result.end+'\n'+result.text}).catch(()=>setMessage('Partage indisponible.')),true)}
          {button('Modifier mes choix',back)}</>:<>
        {!!result&&button('Revoir mon itinéraire · '+result.start+' → '+result.end,()=>{
          Keyboard.dismiss();pick(null);setMessage('');setViewing(true);top();
        })}
        <View style={{flexDirection:'row',gap:10}}>{field('Départ',start,setStart,true)}{field('Retour prévu',end,setEnd,true)}</View>
        {picker&&<View>
          <DateTimePicker key={String(picker.returning)} mode="date" value={picker.value}
            display={Platform.OS==='ios'?'spinner':'default'} minimumDate={picker.min} maximumDate={picker.max}
            themeVariant={paper==='#1b1916'?'dark':'light'}
            onDismiss={()=>pick(null)}
            onValueChange={(_,date)=>Platform.OS==='ios'?pick({...picker,value:date}):applyDate(date)}/>
          {Platform.OS==='ios'&&<View style={{flexDirection:'row',justifyContent:'space-between'}}>
            {button('Annuler',()=>pick(null))}
            {button('Valider',()=>applyDate(picker.value),true)}
          </View>}
        </View>}
        <View style={{flexDirection:'row',gap:10}}>{field('Adultes',adults,setAdults)}{field('Enfants',children,setChildren)}</View>
        {choices('Budget',['Économique','Confort','Premium','Luxe'],budget,setBudget)}
        {choices('Rythme',['Relax','Équilibré','Intensif'],pace,setPace)}
        {choices('Envies',['Plages','Culture & histoire','Cuisine','Nature','Dakar','Îles','Faune','Musique & vie nocturne','Famille'],interests,setInterests,true)}
        {choices('Régions au choix',catalogue.Régions.map(x=>x.title),regions,setRegions,true)}
        {button('Créer mon itinéraire',submit,true)}
      </>}
    </ScrollView>
  </View>;
}
