
import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Alert,Image,Keyboard,KeyboardAvoidingView,Linking,Platform,Pressable,ScrollView,StyleSheet,Text,TextInput,View} from 'react-native';
import {WebView} from 'react-native-webview';
const {themed}=require("./theme");
import Ionicons from '@expo/vector-icons/Ionicons';
const {session,request,photos,decode,transport}=require('./chat');
const source={uri:session};


function Bubble({item}){
  const {s}=useTheme();
  const mine=item.role==='user';
  return <View style={[s.bubble,mine?s.mine:s.theirs]}>
    <Text selectable style={[s.body,mine&&{color:'white'}]}>{item.content}</Text>
    {item.pictures?.map(({uri,label,credit},i)=><View key={i}>
      <Image source={{uri}} accessibilityLabel={label} style={s.photo}/>
      {!!credit&&<Text style={s.note}>{credit}</Text>}
    </View>)}
    {item.links?.map(({url},i)=><Pressable key={i} style={s.action} accessibilityRole="link"
      onPress={()=>Linking.openURL(url).catch(()=>Alert.alert('Lien indisponible'))}>
      <Text style={s.link} numberOfLines={2}>{url}</Text>
    </Pressable>)}
  </View>;
}

export default function Discussion({initial,submit,profile,lang,close}){
  const {s,muted,accent,onGold,error:warning}=useTheme();
  const [draft,setDraft]=useState(initial);
  const [history,setHistory]=useState([]);
  const [job,setJob]=useState(null);
  const [partial,setPartial]=useState('');
  const [error,setError]=useState('');
  const active=useRef(null),list=useRef(null),sequence=useRef(0);
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);

  // Seul le bouton d’envoi de l’accueil valide une question avant ouverture.
  useEffect(()=>{if(submit)send();},[]);
  function finish(task,reason){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);
    active.current=null;
    setJob(null);
    setPartial('');
    if(reason){
      setError(reason);
      setDraft(task.question);
    }else{
      setHistory(old=>[...old.slice(-38),{role:'user',content:task.question},task.answer]);
    }
  }
  function arm(task){
    clearTimeout(task.timer);
    task.timer=setTimeout(()=>finish(task,'Délai dépassé. Vérifie ta connexion et réessaie.'),45000);
  }
  function send(){
    if(active.current)return;
    const body=request(draft,history,lang,profile);
    if(!body)return;
    Keyboard.dismiss();
    const task={id:++sequence.current,question:body.message,script:transport(body)+';true;',
      answer:{role:'assistant',content:''}};
    active.current=task;
    arm(task);
    setError('');
    setDraft('');
    setJob(task);
  }
  function receive({nativeEvent}){
    if(!job||active.current!==job)return;
    const event=decode(nativeEvent.url,nativeEvent.data);
    if(!event)return;
    if(event.error)return finish(job,event.error===429?'Trop de demandes. Réessaie dans quelques minutes.':'Réponse indisponible. Réessaie dans un instant.');
    arm(job);
    const answer=job.answer;
    if(typeof event.d==='string'){
      answer.content+=event.d;
      setPartial(answer.content);
    }
    if(event.img)answer.pictures=photos(event.img);
    if(Array.isArray(event.s))answer.links=event.s.filter(x=>typeof x?.url==='string'&&/^https:\/\/[^\s]+$/.test(x.url)).slice(0,5);
    if(event.done)finish(job,answer.content.trim()?null:'Réponse vide. Réessaie.');
  }
  function clear(){
    const reset=()=>{
      finish(active.current,'Annulé');
      setDraft('');setHistory([]);setError('');
    };
    Alert.alert('Nouvelle discussion ?','Les messages et le brouillon seront effacés de cet écran.',[
      {text:'Annuler',style:'cancel'},{text:'Effacer',style:'destructive',onPress:reset}
    ]);
  }
  const offline=()=>finish(job,'Connexion interrompue. Vérifie ton réseau puis renvoie ta question.');
  const disabled=!job&&!draft.trim();
  return <KeyboardAvoidingView style={s.root} behavior={Platform.OS==='ios'?'padding':undefined}>
    <View style={s.row}>
      <Pressable onPress={close} accessibilityRole="button" style={s.action}><Text style={s.link}>Retour</Text></Pressable>
      <Text style={s.brand} accessibilityRole="header">Teranga AI</Text>
      <Pressable onPress={clear} accessibilityRole="button" style={s.action}><Text style={s.link}>Nouveau</Text></Pressable>
    </View>
    <Text style={s.meta}>{profile}  ·  Réponses en {{fr:'français',en:'anglais',wo:'wolof'}[lang]}</Text>
    <ScrollView ref={list} style={{flex:1}} contentContainerStyle={s.thread} keyboardShouldPersistTaps="handled"
      onContentSizeChange={()=>list.current?.scrollToEnd({animated:false})}>
      {!history.length&&!job&&<View style={s.welcome}>
        <Ionicons name="chatbubbles-outline" color="#FFCA79" size={30}/>
        <Text style={s.heading}>Salaam aleekum !</Text>
        <Text style={[s.body,{color:'#fff7ea'}]}>{initial&&draft?'Tu peux modifier ta question avant de l’envoyer.':'Que veux-tu savoir sur le Sénégal ?'}</Text>
      </View>}
      {history.map((item,i)=><Bubble key={i} item={item}/>)}
      {job&&<Bubble item={{role:'user',content:job.question}}/>}
      {job&&(partial?<Bubble item={{role:'assistant',content:partial}}/>:
        <View style={s.wait}><ActivityIndicator color={accent}/><Text style={s.note}>Teranga prépare ta réponse…</Text></View>)}
      {!!error&&<Text accessibilityRole="alert" style={[s.body,{color:warning}]}>{error}</Text>}
    </ScrollView>
    <Text style={s.meta}>Historique sur cet écran jusqu’au retour.</Text>
    <View style={s.compose}>
      <TextInput value={draft} onChangeText={setDraft} multiline maxLength={1500} editable={!job}
        accessibilityLabel="Ta question" placeholder={job?'Réponse en cours…':'Écris ta question…'} placeholderTextColor={muted} style={s.input}/>
      <Pressable accessibilityRole="button" accessibilityLabel={job?'Arrêter':'Envoyer'} disabled={disabled}
        onPress={job?()=>finish(job,'Réponse interrompue.'):send} style={[s.send,disabled&&{opacity:0.4}]}>
        <Ionicons name={job?'stop':'arrow-up'} color={onGold} size={25}/>
      </Pressable>
    </View>
    {job&&<View style={s.session} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <WebView key={job.id} source={source} originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never"
        onShouldStartLoadWithRequest={r=>r.url===session} onOpenWindow={()=>{}}
        injectedJavaScript={job.script} injectedJavaScriptForMainFrameOnly
        onMessage={receive} onError={offline} onHttpError={offline} onContentProcessDidTerminate={offline} onRenderProcessGone={offline}/>
    </View>}
  </KeyboardAvoidingView>;
}
const useTheme=themed(({ink,accent,muted,paper,card,sea,line,gold})=>StyleSheet.create({
  root:{flex:1,backgroundColor:paper},row:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:12,paddingRight:55},
  action:{minHeight:46,justifyContent:'center',paddingHorizontal:4},link:{color:accent,fontWeight:'700',fontSize:15},
  brand:{fontSize:20,color:ink,fontWeight:'900',flexShrink:1},meta:{color:muted,fontSize:13,textAlign:'center',paddingVertical:6},
  thread:{padding:16,gap:12},welcome:{backgroundColor:sea,borderRadius:24,padding:22,gap:8},
  heading:{fontSize:26,fontWeight:'800',color:'white'},body:{fontSize:17,lineHeight:25,color:ink},
  bubble:{borderRadius:20,padding:15,maxWidth:'94%',gap:8},mine:{backgroundColor:'#47341d',alignSelf:'flex-end',borderBottomRightRadius:4},
  theirs:{backgroundColor:card,alignSelf:'flex-start',width:'94%',borderBottomLeftRadius:4},
  note:{color:muted,fontSize:14},wait:{flexDirection:'row',alignItems:'center',gap:10},
  photo:{width:'100%',height:175,borderRadius:12},compose:{margin:12,marginTop:4,backgroundColor:card,borderRadius:26,
    flexDirection:'row',alignItems:'center',padding:6,borderColor:line,borderWidth:1},
  input:{flex:1,fontSize:17,color:ink,minHeight:46,maxHeight:145,padding:12},
  send:{width:46,height:46,alignItems:'center',justifyContent:'center',backgroundColor:gold,borderRadius:23},
  session:{position:'absolute',height:2,width:2,opacity:0,overflow:'hidden'}
}));
