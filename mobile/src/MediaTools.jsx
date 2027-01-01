import React,{useEffect,useRef,useState} from 'react';
import {AppState,Pressable,Text,View} from 'react-native';
import {useAudioRecorder,RecordingPresets,requestRecordingPermissionsAsync,setAudioModeAsync} from 'expo-audio';
import * as Documents from 'expo-document-picker';
import * as Picker from 'expo-image-picker';
import {ImageManipulator,SaveFormat} from 'expo-image-manipulator';
import {File,Paths} from 'expo-file-system';
import * as Speech from 'expo-speech';
const {pickerCopy,cacheFile,piece,docx,limit}=require('./media');
const {themed}=require('./theme');
const {tr}=require('./langue');
const useTheme=themed(()=>({}));

export async function pickPortrait(){
  const result=await Picker.launchImageLibraryAsync({mediaTypes:['images'],allowsEditing:true,aspect:[1,1]});
  if(result.canceled)return;
  const {uri,width,height}=result.assets[0];
  let output;
  try{
    const size=Math.min(width,height);
    const image=await ImageManipulator.manipulate(uri)
      .crop({originX:Math.floor((width-size)/2),originY:Math.floor((height-size)/2),width:size,height:size})
      .resize({width:320,height:320}).renderAsync();
    const copy=await image.saveAsync({format:SaveFormat.JPEG,compress:0.82,base64:true});
    output=copy.uri;
    if(!copy.base64||copy.base64.length>500000)throw Error('photo');
    return copy.base64;
  }finally{if(output!==uri)removeCache(output);removeCache(uri);}
}

async function pick(photo){
  if(photo){
    const result=await Picker.launchImageLibraryAsync({mediaTypes:['images']});
    if(result.canceled)return;
    const {uri,width,height}=result.assets[0];
    let output;
    try{
      const context=ImageManipulator.manipulate(uri);
      if(Math.max(width,height)>1568)context.resize(width>height?{width:1568}:{height:1568});
      const image=await context.renderAsync();
      const jpeg=await image.saveAsync({format:SaveFormat.JPEG,compress:0.82,base64:true});
      output=jpeg.uri;
      return piece('photo.jpg','image/jpeg',jpeg.base64);
    }
    finally{if(output!==uri)removeCache(output);removeCache(uri);}
  }
  const result=await Documents.getDocumentAsync({type:['application/pdf',docx],copyToCacheDirectory:true});
  if(result.canceled)return;
  const {uri,name,mimeType}=result.assets[0];
  const file=new File(uri);
  try{
    if(!file.size||file.size>limit)throw Error('size');
    return piece(name,mimeType||(/\.pdf$/i.test(name)?'application/pdf':/\.docx$/i.test(name)?docx:''),await file.base64());
  }finally{if(pickerCopy(Paths.cache.uri,file.uri))removeCache(file.uri);}
}
function removeCache(uri){
  try{if(cacheFile(Paths.cache.uri,uri))new File(uri).delete();}catch{}
}
const resetMode=()=>setAudioModeAsync({allowsRecording:false}).catch(()=>{});

export default function MediaTools({mode,close,attach,transcribe,fileNotice}){
  const {ink,card,accent,muted}=useTheme();
  const recorder=useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [phase,setPhase]=useState('ready');
  const [error,setError]=useState('');
  const live=useRef(true),timer=useRef(null),busy=useRef(false),recording=useRef(false);
  const recorderRef=useRef(recorder),stopRef=useRef(null);
  recorderRef.current=recorder;
  useEffect(()=>{
    live.current=true;
    const sub=AppState.addEventListener('change',state=>{
      if(state!=='active'&&recording.current)stopRef.current(false);
    });
    return ()=>{
      live.current=false;
      sub.remove();clearTimeout(timer.current);
      if(recording.current){
        recording.current=false;
        const current=recorderRef.current;
        current.stop().then(()=>removeCache(current.uri)).catch(()=>{}).finally(resetMode);
      }
    };
  },[]);
  async function choose(photo){
    if(busy.current)return;
    busy.current=true;setPhase('busy');setError('');
    try{
      const data=await pick(photo);
      if(live.current&&data)attach(data);
    }catch{if(live.current)setError(tr('Lecture impossible. Essaie une photo, un PDF ou un DOCX de 2 Mo maximum.'));}
    finally{busy.current=false;if(live.current)setPhase('ready');}
  }
  async function start(){
    if(busy.current)return;
    busy.current=true;setPhase('busy');setError('');
    try{
      await Speech.stop();
      const p=await requestRecordingPermissionsAsync();
      if(!live.current)return;
      if(!p.granted){setError(tr('Accès au micro refusé. Tu peux écrire ta question.'));return;}
      await setAudioModeAsync({allowsRecording:true,playsInSilentMode:true});
      if(!live.current)return;
      await recorder.prepareToRecordAsync();
      if(!live.current||AppState.currentState==='background')return;
      recorder.record({forDuration:32});
      recording.current=true;setPhase('record');
      timer.current=setTimeout(()=>stop(false),30000);
    }catch{if(live.current)setError(tr('Le micro est indisponible. Réessaie.'));}
    finally{
      busy.current=false;
      if(!recording.current){await resetMode();if(live.current)setPhase('ready');}
    }
  }
  async function stop(send){
    if(!recording.current)return;
    clearTimeout(timer.current);recording.current=false;setPhase('busy');
    let uri;
    try{
      await recorder.stop();
      uri=recorder.uri;
      if(!live.current)return;
      if(!send){setPhase('review');clip.current=uri;uri=null;return;}
      await read(uri);
    }catch{if(live.current){setError(tr('Enregistrement impossible. Réessaie.'));setPhase('ready');}}
    finally{removeCache(uri);await resetMode();}
  }
  stopRef.current=stop;
  const clip=useRef(null);
  useEffect(()=>()=>removeCache(clip.current),[]);
  async function read(uri){
    setPhase('busy');
    try{
      const file=new File(uri);
      if(!file.size||file.size>limit)throw Error('size');
      const audio=await file.base64();
      if(live.current)transcribe(audio);
    }catch{if(live.current){setError(tr('Audio illisible. Recommence la dictée.'));setPhase('ready');}}
    finally{removeCache(uri);clip.current=null;}
  }
  function button(label,action){
    return <Pressable accessibilityRole="button" onPress={action} style={{minHeight:44,justifyContent:'center'}}>
      <Text style={{color:accent,fontWeight:'700',fontSize:16}}>{label}</Text></Pressable>;
  }
  return <View style={{backgroundColor:card,borderRadius:18,margin:12,padding:14}}>
    <Text style={{color:ink,fontWeight:'800',fontSize:18}}>{mode==='mic'?tr('Dicter ma question'):tr('Joindre un fichier')}</Text>
    <Text style={{color:muted,lineHeight:20,marginVertical:6}}>{mode==='mic'?
      tr('30 secondes maximum. Transcrire envoie l’audio à Teranga. Tu pourras relire le texte avant de poser ta question.'):
      fileNotice||tr('2 Mo maximum. Le fichier sera transmis avec ta question. Évite les données sensibles.')}</Text>
    {!!error&&<Text accessibilityRole="alert" style={{color:ink}}>{error}</Text>}
    {phase==='busy'?<Text style={{color:ink}}>{tr('Préparation…')}</Text>:mode==='mic'?
      phase==='record'?button(tr('● Arrêter et transcrire'),()=>stop(true)):
      phase==='review'?button(tr('Transcrire'),()=>read(clip.current)):button(tr('Démarrer le micro'),start):
      <>{button(tr('Choisir une photo'),()=>choose(true))}{button(tr('PDF ou Word (.docx)'),()=>choose(false))}</>}
    {button(tr('Annuler'),close)}
  </View>;
}
