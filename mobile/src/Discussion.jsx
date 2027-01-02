
import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Alert,Keyboard,KeyboardAvoidingView,Modal,Platform,Pressable,ScrollView,Share,StyleSheet,Text,TextInput,View} from 'react-native';
import Documents from './Documents.jsx';
import MediaTools from './MediaTools';
import Online,{external} from './Online';
import Gallery from './Gallery';
import ChatPhotos,{chatPictures} from './ChatPhotos';
import {SafeAreaView} from 'react-native-safe-area-context';
import * as Speech from 'expo-speech';
const {dictation}=require('./media');
import Session,{useConnection} from './Session';
const {ReducedMotion,themed}=require("./theme");
import Ionicons from '@expo/vector-icons/Ionicons';
const {request,visualQuery,photos,transport,postScript}=require('./chat');
const {showEnd,sections,anchor,resources,resumeMessages}=require('./reading');
const {catalogue}=require('./guide');
const {tr}=require('./langue');

function failure(code){
  if(code===429)return tr('Trop de demandes. Réessaie dans quelques minutes.');
  if(code===401||code===403||code==='session')return tr('Session Teranga indisponible. Réessaie dans un instant.');
  if(code==='network')return tr('Connexion interrompue. Vérifie ton réseau puis renvoie ta question.');
  if(code==='process')return tr('La session a été interrompue par le téléphone. Réessaie.');
  if(Number.isInteger(code)&&code>=400&&code<=599)return tr('Service Teranga indisponible (HTTP ')+code+tr('). Réessaie plus tard.');
  return tr('Réponse indisponible. Réessaie dans un instant.');
}


function PlaceSheet({place,close,lang}){
  const {s}=useTheme();
  const [pictures,setPictures]=useState(false);
  return <>
    <Pressable onPress={close} accessibilityRole="button" style={s.back}>
      <Text style={s.link}>{tr('Retour à la discussion')}</Text>
    </Pressable>
    <ScrollView contentContainerStyle={s.thread}>
      <Text style={s.note}>{place.label}</Text>
      <Text accessibilityRole="header" style={s.placeTitle}>{place.title}</Text>
      <Text selectable style={s.body}>{place.text}</Text>
      <Pressable style={s.place} accessibilityRole="button" accessibilityState={{expanded:pictures}}
        onPress={()=>setPictures(v=>!v)}>
        <Text style={s.link}>{pictures?tr('Masquer les photos'):tr('Voir les photos')}</Text>
      </Pressable>
      {pictures&&<Gallery item={place} lang={lang}/>}
      {!!place.access&&<>
        <Text style={s.brand}>{tr('Comment y aller ?')}</Text>
        <Text selectable style={s.body}>{place.access}</Text>
      </>}
      {!!place.history&&<Text selectable style={s.body}>{place.history}</Text>}
      {!!place.see&&<><Text style={s.brand}>{tr('À découvrir')}</Text><Text selectable style={s.body}>{place.see.replace(/;\s*/g,' · ')}</Text></>}
    </ScrollView>
  </>;
}

// Les bulles déjà écrites ne sont pas recalculées à chaque morceau de la réponse en cours.
const unchanged=(a,b)=>a.item===b.item&&a.lang===b.lang&&a.profile===b.profile&&!a.report===!b.report&&a.reported===b.reported;
const Bubble=React.memo(function Bubble({item,onLayout,openSource,lang,profile,report,reported}){
  const {s}=useTheme();
  const mine=item.role==='user';
  return <View onLayout={onLayout} style={[s.bubble,mine?s.mine:s.theirs]}>
    {!mine&&<View style={s.signature}>
      <Ionicons name="chatbubble-ellipses-outline" size={17} color={s.link.color}/>
      <Text style={s.link}>Teranga AI</Text>
    </View>}
    <Text selectable style={[s.body,mine&&{color:'white'}]}>{mine?item.content:sections(item.content).map((part,i)=>i%2?<Text key={i} style={s.marker}>{part}</Text>:part)}</Text>
    {!!item.filename&&<Text style={{color:'white'}}>📎 {item.filename}</Text>}
    {!!item.pictures&&<ChatPhotos key={item.photoId} item={item} lang={lang} profile={profile}/>}
    {item.places?.map(place=><Pressable key={place.key} style={s.place} accessibilityRole="button"
      accessibilityLabel={tr('Fiche de ')+place.title} onPress={()=>openSource({place})}>
      <Ionicons name="location-outline" color={s.link.color} size={21}/>
      <View style={{flex:1}}><Text style={s.link}>{place.title}</Text><Text style={s.note}>{place.label}</Text></View>
      <Ionicons name="chevron-forward" color={s.link.color} size={18}/>
    </Pressable>)}
    {item.links?.map(link=><Pressable key={link.url} style={s.action} accessibilityRole="link"
      accessibilityLabel={link.documents?(link.documents==='cv'?tr('Créer mon CV'):tr('Écrire ma lettre de motivation')):link.url} onPress={()=>openSource(link)}>
      <Text style={s.note}>{link.internal?(/\/go\//.test(link.url)?tr('Lien partenaire'):tr('Sur Teranga')):tr('Source externe')}</Text>
      <Text style={s.link} numberOfLines={2}>{link.documents?(link.documents==='cv'?tr('Créer mon CV'):tr('Écrire ma lettre de motivation')):link.url}</Text>
    </Pressable>)}
    {reported?<Text style={s.note}>{tr('Réponse signalée')}</Text>:!!report&&<Pressable accessibilityRole="button" style={s.report} onPress={report}>
      <Ionicons name="flag-outline" color={s.note.color} size={15}/><Text style={s.note}>{tr('Signaler cette réponse')}</Text>
    </Pressable>}
  </View>;
},unchanged);

export default function Discussion({onHomeDraft,saved=[],saveCopy,remember,initial,submit,tool,profile,lang,close}){
  const {s,muted,accent,onGold,error:warning}=useTheme();
  const reduced=React.useContext(ReducedMotion);
  const [far,setFar]=useState(false);
  const metrics=useRef({height:0,offset:0,content:0,far:false});
  function measure(update){
    const m=Object.assign(metrics.current,update);
    const next=showEnd(m);
    if(m.far!==next){m.far=next;setFar(next);}
  }
  const [mode,setMode]=useState(tool);
  const [attachment,setAttachment]=useState(null);
  const [speaking,setSpeaking]=useState(false);
  const speechID=useRef(0);
  function silence(){
    speechID.current++;setSpeaking(false);
    Speech.stop().catch(()=>{});
  }
  async function listen(){
    if(speaking)return silence();
    const id=++speechID.current;
    const done=()=>{if(speechID.current===id)setSpeaking(false);};
    setSpeaking(true);
    try{
      const language={fr:'fr-FR',en:'en-US',wo:'wo-SN'}[lang];
      const voices=await Speech.getAvailableVoicesAsync();
      if(id!==speechID.current)return;
      const voice=voices.find(v=>v.language.toLowerCase().split(/[-_]/)[0]===lang);
      if(!voice){done();Alert.alert(tr('Aucune voix disponible pour cette langue sur cet appareil.'));return;}
      const text=history[history.length-1].content;
      const parts=text.match(/[\s\S]{1,1500}(?:\s|$)|[\s\S]{1,1500}/g)||[];
      function next(){
        if(id!==speechID.current)return;
        if(!parts.length)return done();
        Speech.speak(parts.shift(),{language,voice:voice.identifier,onDone:next,onStopped:done,onError:done});
      }
      next();
    }catch{done();Alert.alert(tr('Lecture indisponible.'));}
  }
  const documentBack=useRef(null);
  const [sheet,setSheet]=useState(null);
  function openSource(link){
    Keyboard.dismiss();
    if(link.documents)silence();
    if(link.place||link.internal)setSheet(link);
    else external(link.url);
  }
  const [draft,updateDraft]=useState(initial);
  function setDraft(text){
    updateDraft(text);
    onHomeDraft?.(text);
  }
  const [history,setHistory]=useState(saved);
  const [job,setJob]=useState(null);
  const [partial,setPartial]=useState('');
  const [searching,setSearching]=useState(false);
  const [prepare,connection]=useConnection();
  const [error,setError]=useState('');
  // Réponse interrompue : gardée à l’écran jusqu’au prochain envoi, jamais enregistrée ni renvoyée à l’IA.
  const [cut,setCut]=useState(null);
  const [flag,setFlag]=useState(null),[flagged,setFlagged]=useState([]);
  const waiting=useRef(null);
  function report(index){
    if(waiting.current)return;
    const reply=history[index].content,question=history[index-1]?.content||'';
    const start=reason=>{
      waiting.current={reply,script:postScript('/api/report',{question,reply,reason},['ok'])+';true;'};
      setFlag(waiting.current);
    };
    Alert.alert(tr('Signaler cette réponse ?'),tr('Ta question et cette réponse seront envoyées à l’équipe de Teranga.'),[
      {text:tr('Annuler'),style:'cancel'},
      {text:tr('Elle est fausse'),onPress:()=>start('wrong')},
      {text:tr('Elle est choquante'),onPress:()=>start('offensive')}
    ]);
  }
  const reportDone=useRef(()=>{});
  reportDone.current=ok=>{
    const sent=waiting.current;
    if(!sent)return;
    waiting.current=null;setFlag(null);
    if(ok)setFlagged(list=>[...list,sent.reply]);
    Alert.alert(ok?tr('Signalement envoyé'):tr('Signalement non envoyé'),ok?tr('Merci, l’équipe va relire cette réponse.'):tr('Vérifie ta connexion et réessaie dans un instant.'));
  };
  useEffect(()=>{
    if(!flag)return;
    const timer=setTimeout(()=>reportDone.current(false),20000);
    return ()=>clearTimeout(timer);
  },[flag]);
  const [localPlace,setLocalPlace]=useState(null);
  const pending=useRef(null);
  const resume=useRef(saved.length>0);
  const active=useRef(null),list=useRef(null),sequence=useRef(0);
  const submitOnMount=useRef(submit),sendOnMount=useRef(null);
  useEffect(()=>()=>{speechID.current++;Speech.stop().catch(()=>{});clearTimeout(active.current?.timer);clearTimeout(active.current?.paint);active.current=null;},[]);
  function finish(task,reason,offerPlace=false){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);clearTimeout(task.paint);
    active.current=null;
    setJob(null);
    setPartial('');setSearching(false);
    if(task.voice){
      if(reason)setError(reason);
      return;
    }
    if(reason){
      if(task.answer.content.trim())setCut({question:task.question,filename:task.filename,content:task.answer.content});
      if(offerPlace&&task.subject)setLocalPlace(catalogue.Lieux.find(p=>p.title===task.subject.replace(/^plages de /,'')));
      setError(reason);
      setDraft(task.question);
    }else{
      onHomeDraft?.('');
      setAttachment(null);
      Object.assign(task.answer,resources(task.mentions,task.sources));
      if(task.subject||task.images.length){
        task.answer.subject=task.subject;
        task.answer.pictures=chatPictures(task.images,task.subject,true);
        task.answer.photoId=task.id;
        if(!task.filename)task.answer.photoRequest=task.subject?'photos de '+task.subject:task.question;
      }
      const next=[...history.slice(-38),{role:'user',content:task.question,filename:task.filename},task.answer];
      setHistory(next);
      remember?.({profile,lang,messages:resumeMessages(next)});
    }
  }
  function arm(task){
    clearTimeout(task.timer);
    task.timer=setTimeout(()=>finish(task,tr('Délai dépassé. Vérifie ta connexion et réessaie.')),45000);
  }
  function transcribe(audio){
    if(active.current)return;
    const task={voice:true,id:++sequence.current,script:dictation(audio,lang)+';true;'};
    setLocalPlace(null);
    active.current=task;arm(task);setError('');setMode(null);setJob(task);
  }
  function send(){
    if(active.current)return;
    silence();
    const body=request(draft,history,lang,profile,attachment);
    if(!body)return;
    Keyboard.dismiss();
    const subject=attachment?'':visualQuery(body.message,history);
    const payload=subject?{...body,message:'photos de '+subject}:body;
    const task={id:++sequence.current,question:body.message,filename:attachment?.nom,subject,images:[],script:transport(payload)+';true;',
      answer:{role:'assistant',content:''}};
    pending.current=task.id;
    resume.current=false;
    active.current=task;
    arm(task);
    setLocalPlace(null);
    setError('');setCut(null);
    // Conserver la saisie sur l’accueil jusqu’à la réponse complète.
    updateDraft('');
    setJob(task);
  }
  sendOnMount.current=send;
  // Seul le bouton d’envoi de l’accueil valide une question avant ouverture.
  useEffect(()=>{
    let current=true;
    Promise.resolve().then(()=>{
      if(current&&submitOnMount.current){
        submitOnMount.current=false;
        sendOnMount.current();
      }
    });
    return()=>{current=false;};
  },[]);
  function receive(event){
    if(!event||!job||active.current!==job)return;
    if(event.error)return finish(job,failure(event.error),true);
    if(job.voice){
      const text=typeof event.text==='string'?event.text.trim():'';
      if(!text)return finish(job,tr('Voix non reconnue. Réessaie.'));
      const combined=[draft.trim(),text].filter(Boolean).join(' ');
      if(combined.length>1500)return finish(job,tr('Texte trop long. Raccourcis ta question.'));
      setDraft(combined);finish(job);return;
    }
    arm(job);
    const answer=job.answer;
    if(typeof event.d==='string'){
      answer.content+=event.d;
      // Premier mot tout de suite, puis un affichage toutes les 60 ms : le téléphone reste fluide.
      if(!job.paint){
        setPartial(answer.content);
        job.paint=setTimeout(()=>{job.paint=null;if(active.current===job)setPartial(answer.content);},60);
      }
    }
    if(event.st==='web')setSearching(true);
    if(event.img)job.images=job.images.concat(event.img).slice(0,40);
    if(Array.isArray(event.s))job.sources=event.s;
    if(Array.isArray(event.places))job.mentions=event.places;
    if(event.done){
      if(!answer.content.trim()&&photos(job.images).length)answer.content=job.subject||(lang==='wo'?'Nataal yi':tr('Photos'));
      finish(job,answer.content.trim()?null:tr('Réponse vide. Réessaie.'));
    }
  }
  function clear(){
    const reset=()=>{
      finish(active.current,'Annulé');
      silence();setMode(null);setAttachment(null);setDraft('');setHistory([]);remember?.(null);setError('');setCut(null);
    };
    Alert.alert(tr('Nouvelle discussion ?'),tr('Les messages et le brouillon seront effacés de cet écran. Une copie enregistrée dans le carnet y restera.'),[
      {text:tr('Annuler'),style:'cancel'},{text:tr('Effacer'),style:'destructive',onPress:reset}
    ]);
  }
  const disabled=!job&&!draft.trim();
  return <KeyboardAvoidingView style={s.root} behavior={Platform.OS==='ios'?'padding':undefined}>
    <View style={s.row}>
      <Pressable onPress={close} accessibilityRole="button" style={s.action}><Text style={s.link}>{tr('Retour')}</Text></Pressable>
      <Text style={s.brand} accessibilityRole="header">Teranga AI</Text>
      <Pressable onPress={clear} disabled={!!mode} accessibilityRole="button" style={s.action}><Text style={s.link}>{tr('Nouveau')}</Text></Pressable>
    </View>
    <Text style={s.meta}>{tr(profile)}  {tr('·  Réponses en')} {{fr:tr('français'),en:tr('anglais'),wo:tr('wolof')}[lang]}</Text>
    <ScrollView ref={list} style={{flex:1}} contentContainerStyle={s.thread} keyboardShouldPersistTaps="handled"
      scrollEventThrottle={64} onScroll={e=>measure({offset:e.nativeEvent.contentOffset.y})}
      onLayout={e=>measure({height:e.nativeEvent.layout.height})}
      onContentSizeChange={(_,content)=>{
        measure({content});
        if(resume.current){resume.current=false;list.current?.scrollToEnd({animated:false});}
      }}>
      {!history.length&&!job&&!mode&&<View style={s.welcome}>
        <Ionicons name="chatbubbles-outline" color="#FFCA79" size={30}/>
        <Text style={s.heading}>Salaam aleekum !</Text>
        <Text style={[s.body,{color:'#fff7ea'}]}>{initial&&draft?tr('Tu peux modifier ta question avant de l’envoyer.'):tr('Que veux-tu savoir sur le Sénégal ?')}</Text>
      </View>}
      {history.map((item,i)=><Bubble key={i} item={item} openSource={openSource} lang={lang} profile={profile}
        report={item.role==='assistant'&&!job?()=>report(i):undefined} reported={item.role==='assistant'&&flagged.includes(item.content)}/>)}
      {cut&&!job&&<>
        <Bubble item={{role:'user',content:cut.question,filename:cut.filename}}/>
        <Bubble item={{role:'assistant',content:cut.content}}/>
        <Text style={s.note}>{tr('Réponse incomplète')}</Text>
      </>}
      {job&&!job.voice&&<Bubble key={'question-'+job.id} onLayout={e=>{
        const y=anchor(pending,job.id,e.nativeEvent.layout.y);
        if(y!==undefined)list.current?.scrollTo({y,animated:false});
      }} item={{role:'user',content:job.question,filename:job.filename}}/>}
      {job&&(partial?<Bubble item={{role:'assistant',content:partial}}/>:
        <View style={s.wait}><ActivityIndicator color={accent}/><Text style={s.note}>{job.voice?tr('Transcription…'):searching?tr('Je cherche des informations à jour…'):
          job.subject?tr('Je cherche les photos…'):tr('Teranga prépare ta réponse…')}</Text></View>)}
      {!!error&&<Text onLayout={()=>list.current?.scrollToEnd({animated:false})} accessibilityRole="alert" style={[s.body,{color:warning}]}>{error}</Text>}
      {!!error&&localPlace&&<Pressable accessibilityRole="button" style={s.action} onPress={()=>setSheet({place:localPlace})}>
        <Text style={s.link}>{tr('Consulter la fiche de')} {localPlace.title}</Text>
      </Pressable>}
      {!!history.length&&!job&&!mode&&<Pressable accessibilityRole="button" onPress={listen} style={s.action}>
        <Text style={s.link}>{speaking?tr('Arrêter la lecture'):tr('Écouter la dernière réponse')}</Text>
      </Pressable>}
      {!!history.length&&!job&&!mode&&<Pressable accessibilityRole="button" style={s.action}
        onPress={()=>Share.share({message:history[history.length-1].content}).catch(()=>Alert.alert(tr('Partage indisponible.')))}>
        <Text style={s.link}>{tr('Partager la dernière réponse')}</Text>
      </Pressable>}
      {!!saveCopy&&!!history.length&&!job&&!mode&&<Pressable accessibilityRole="button" onPress={()=>saveCopy(history)} style={s.action}>
        <Text style={s.link}>{tr('Enregistrer une copie dans le carnet')}</Text>
      </Pressable>}
    </ScrollView>
    {mode?<MediaTools mode={mode} close={()=>setMode(null)} attach={data=>{setAttachment(data);setMode(null);setError('');}} transcribe={transcribe}/>:<>
    {attachment&&!job&&<Pressable accessibilityRole="button" onPress={()=>setAttachment(null)} style={s.action}>
      <Text style={s.link} numberOfLines={1}>{tr('Retirer ·')} {attachment.nom}</Text>
    </Pressable>}
    {far&&<Pressable style={s.jump} accessibilityRole="button" onPress={()=>list.current?.scrollToEnd({animated:!reduced})}>
      <Ionicons name="arrow-down" size={18} color={accent}/><Text style={s.link}>{tr('Aller en bas')}</Text>
    </Pressable>}
    <Text style={s.meta}>{remember?tr('Session temporaire · Sauvegarde manuelle'):tr('Historique sur cet écran jusqu’au retour.')}</Text>
    <View style={s.compose}>
      {!job&&['file','mic'].map(t=><Pressable key={t} style={s.tool} accessibilityRole="button"
        accessibilityLabel={t==='mic'?tr('Dicter'):tr('Joindre')} onPress={()=>{silence();Keyboard.dismiss();setMode(t);}}>
        <Ionicons name={t==='mic'?'mic-outline':'attach-outline'} color={accent} size={23}/>
      </Pressable>)}
      <TextInput value={draft} onChangeText={setDraft} onFocus={prepare} multiline maxLength={1500} editable={!job}
        accessibilityLabel={tr('Ta question')} placeholder={job?tr('Réponse en cours…'):tr('Écris ta question…')} placeholderTextColor={muted} style={s.input}/>
      <Pressable accessibilityRole="button" accessibilityLabel={job?tr('Arrêter'):tr('Envoyer')} disabled={disabled}
        onPress={job?()=>finish(job,tr('Réponse interrompue.')):send} style={[s.send,disabled&&{opacity:0.4}]}>
        <Ionicons name={job?'stop':'arrow-up'} color={onGold} size={25}/>
      </Pressable>
    </View>
    </>}
    {connection}
    {job&&<Session key={job.id} script={job.script} receive={receive} fail={code=>finish(job,failure(code),true)}/>}
    {flag&&<Session script={flag.script} receive={event=>{if(event)reportDone.current(event.ok===true);}} fail={()=>reportDone.current(false)}/>}
    {sheet&&<Modal visible animationType={reduced?'none':'slide'} onRequestClose={()=>{
      if(sheet.documents&&documentBack.current)documentBack.current();
      else setSheet(null);
    }}>
      <SafeAreaView style={s.root}>
        {sheet.documents?<Documents backRef={documentBack} initialMode={sheet.documents} close={()=>setSheet(null)}/>:
          sheet.place?<PlaceSheet place={sheet.place} lang={lang} close={()=>setSheet(null)}/>:
          <Online url={sheet.url} close={()=>setSheet(null)}/>}
      </SafeAreaView>
    </Modal>}
  </KeyboardAvoidingView>;
}
const useTheme=themed(({ink,accent,muted,paper,card,sea,line,gold,bubble})=>StyleSheet.create({
  root:{flex:1,backgroundColor:paper},row:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:12},
  action:{minHeight:46,justifyContent:'center',paddingHorizontal:4},link:{color:accent,fontWeight:'700',fontSize:15},
  brand:{fontSize:20,color:ink,fontWeight:'900',flexShrink:1},meta:{color:muted,fontSize:13,textAlign:'center',paddingVertical:6},
  back:{minHeight:48,justifyContent:'center',paddingHorizontal:16,borderBottomWidth:1,borderColor:line},
  placeTitle:{color:ink,fontWeight:'900',fontSize:28},
  place:{minHeight:52,flexDirection:'row',alignItems:'center',gap:8,padding:12,borderWidth:1,borderRadius:16,borderColor:line,backgroundColor:paper},
  thread:{padding:16,gap:12},welcome:{backgroundColor:sea,borderRadius:24,padding:22,gap:8},
  signature:{flexDirection:'row',alignItems:'center',gap:7,paddingBottom:8,borderBottomWidth:1,borderColor:line},
  jump:{minHeight:44,alignSelf:'center',flexDirection:'row',alignItems:'center',gap:6,paddingHorizontal:16,backgroundColor:card,borderRadius:24},
  marker:{color:accent,fontWeight:'800'},
  heading:{fontSize:26,fontWeight:'800',color:'white'},body:{fontSize:17,lineHeight:25,color:ink},
  bubble:{borderRadius:20,padding:15,maxWidth:'94%',gap:8},mine:{backgroundColor:bubble,alignSelf:'flex-end',borderBottomRightRadius:4},
  theirs:{backgroundColor:card,alignSelf:'flex-start',width:'94%',borderBottomLeftRadius:4},
  note:{color:muted,fontSize:14},wait:{flexDirection:'row',alignItems:'center',gap:10},
  compose:{margin:12,marginTop:4,backgroundColor:card,borderRadius:26,
    flexDirection:'row',alignItems:'center',padding:6,borderColor:line,borderWidth:1},
  tool:{width:44,height:44,alignItems:'center',justifyContent:'center'},
  input:{flex:1,fontSize:17,color:ink,minHeight:46,maxHeight:145,padding:12},
  send:{width:46,height:46,alignItems:'center',justifyContent:'center',backgroundColor:gold,borderRadius:23},
  report:{minHeight:44,flexDirection:'row',alignItems:'center',gap:6}
}));
