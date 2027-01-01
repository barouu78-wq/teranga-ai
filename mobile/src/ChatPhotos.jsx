import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Image,Pressable,ScrollView,Text,View} from 'react-native';
import {WebView} from 'react-native-webview';
import PhotoViewer from './PhotoViewer';
const {session,nextPhotos,transport,decode,request,photos}=require('./chat');
const {snapshot,restorePhotos,illustrated,chosen}=require('./photoCache');
const {catalogue,normal}=require('./guide');
const {themed}=require('./theme');
const useTheme=themed(()=>({}));
const source={uri:session};
// Une page supplémentaire reste liée au lieu de sa bulle, même si le fil a changé.
export function chatPictures(raw,subject,first=false){
  if(!subject)return photos(raw);
  const place=subject.replace(/^plages de /,'');
  const key=catalogue.Lieux.find(x=>x.title===place)?.key;
  if(key&&illustrated(key))return [];
  const items=(Array.isArray(raw)?raw:[raw]).filter(image=>{
    if(typeof image?.search_query!=='string')return true;
    const query=' '+normal(image.search_query).replace(/[^a-z0-9]+/g,' ')+' ';
    if(query.includes(' '+normal(place)+' '))return true;
    return ![...catalogue.Régions,...catalogue.Lieux].some(x=>query.includes(' '+normal(x.title)+' '));
  });
  if(!key)return photos(items);
  const selected=first&&place===subject&&chosen(key);
  return restorePhotos(snapshot(key,selected||items),key);
}
const labels={
  fr:['Plus de photos','Réessayer','Aucune autre photo disponible.','Chargement impossible.','Agrandir','Chargement des photos…'],
  en:['More photos','Retry','No more photos available.','Unable to load photos.','Enlarge','Loading photos…'],
  wo:['Yeneen nataal','Jéemaat','Amul beneen nataal.','Nataal yi mënul ñëw.','Yaatal','Nataal yi ñu ngi ñëw…']
};

function Preview({photo,open,words}){
  const {accent,muted}=useTheme();
  const [state,setState]=useState('loading');
  const [attempt,retry]=useState(0);
  return <View style={{width:242,gap:5}}>
    <Pressable accessibilityRole="button" accessibilityLabel={(state==='error'?words[1]:words[4])+' · '+photo.label}
      style={{height:165,justifyContent:'center',alignItems:'center'}}
      onPress={()=>{if(state!=='error')return open();setState('loading');retry(n=>n+1);}}>
      {state==='error'?<Text style={{color:accent}}>{words[3]} {words[1]}</Text>:
        <Image key={attempt} source={{uri:photo.uri}} style={{width:242,height:165,borderRadius:14}}
          onLoad={()=>setState('ready')} onError={()=>setState('error')}/>}
      {state==='loading'&&<ActivityIndicator style={{position:'absolute'}} color={accent} accessibilityLabel={words[5]}/>}
    </Pressable>
    <Text selectable style={{color:muted}}>{photo.credit||photo.label}</Text>
  </View>;
}

export default function ChatPhotos({item,lang,profile}){
  const {accent,muted}=useTheme();
  const words=labels[lang]||labels.fr;
  const [images,setImages]=useState(item.pictures||[]);
  const [slide,select]=useState(null);
  const [page,setPage]=useState(0);
  const [job,setJob]=useState(null);
  const active=useRef(null);
  const [status,setStatus]=useState(images.length?'':'empty');
  const strip=useRef(null);
  const scrollNext=useRef(false);
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);

  function finish(task,failed){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);active.current=null;setJob(null);
    if(failed)return setStatus('error');
    const seen=new Set(images.map(p=>p.uri));
    const extra=chatPictures(task.images,item.subject).filter(p=>!seen.has(p.uri));
    if(!extra.length)return setStatus(images.length?'end':'empty');
    scrollNext.current=!!images.length;
    setImages([...images,...extra]);
    if(images.length)setPage(page+1);
    setStatus('');
  }
  function load(){
    if(active.current)return;
    const body=images.length?nextPhotos({...item,page},lang,profile):request(item.photoRequest,[],lang,profile);
    const task={images:[],script:transport(body)+';true;'};
    active.current=task;
    task.timer=setTimeout(()=>finish(task,true),30000);
    setJob(task);
  }
  function receive({nativeEvent:e}){
    if(!job||active.current!==job)return;
    const event=decode(e.url,e.data);
    if(!event)return;
    if(event.error)return finish(job,true);
    if(event.img)job.images=job.images.concat(event.img).slice(0,40);
    if(event.done)finish(job,false);
  }
  const fail=()=>finish(job,true);
  return <View style={{gap:6}}>
    {!!images.length&&<ScrollView horizontal ref={strip} contentContainerStyle={{gap:10}}
      onContentSizeChange={()=>{
        if(scrollNext.current){scrollNext.current=false;strip.current?.scrollToEnd({animated:false});}
      }}>
      {images.map((photo,i)=><Preview key={photo.uri} photo={photo} words={words} open={()=>select(i)}/>)}
    </ScrollView>}
    {slide!==null&&<PhotoViewer images={images} index={slide} lang={lang} onClose={()=>select(null)}/>}
    {job?<View>
      <ActivityIndicator color={accent} accessibilityLabel={words[5]}/>
      <View style={{position:'absolute',height:2,width:2,opacity:0}} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
        <WebView source={source} injectedJavaScript={job.script} injectedJavaScriptForMainFrameOnly
          originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never" onOpenWindow={()=>{}}
          onShouldStartLoadWithRequest={r=>r.url===session} onMessage={receive} onError={fail} onHttpError={fail}
          onContentProcessDidTerminate={fail} onRenderProcessGone={fail}/>
      </View>
    </View>:<>
      {!!status&&<Text accessibilityLiveRegion="polite" style={{color:muted}}>{words[status==='error'?3:2]}</Text>}
      {item.photoRequest&&status!=='end'&&page<5&&<Pressable accessibilityRole="button" onPress={load}
        style={{minHeight:46,justifyContent:'center'}}><Text style={{color:accent,fontWeight:'700'}}>{words[status?1:0]}</Text></Pressable>}
    </>}
  </View>;
}
