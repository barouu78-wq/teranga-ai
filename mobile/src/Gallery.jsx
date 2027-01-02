import React,{useEffect,useRef,useState} from 'react';
import {AccessibilityInfo,ActivityIndicator,Animated,Pressable,ScrollView,Text,View} from 'react-native';
import {Image} from 'expo-image';
import {useNetworkState} from 'expo-network';
import AsyncStorage from '@react-native-async-storage/async-storage';
const {chosen,illustrated,snapshot,restorePhotos,offline}=require('./photoCache');
const {photoURL}=require('./media');
import PhotoViewer from './PhotoViewer';
const {themed}=require('./theme');
const {tr}=require('./langue');
const useTheme=themed(()=>({}));

function Picture({photo,open}){
  const {muted}=useTheme();
  const opacity=useRef(new Animated.Value(0)).current;
  const [failed,setFailed]=useState(false);
  const [full,setFull]=useState(!photo.thumb||photo.thumb===photo.uri);
  async function reveal(){
    const reduced=await AccessibilityInfo.isReduceMotionEnabled().catch(()=>true);
    if(reduced)opacity.setValue(1);
    else Animated.timing(opacity,{toValue:1,duration:260,useNativeDriver:true}).start();
  }
  return <View style={{width:260,gap:6}}>
    {failed?<Text style={{color:muted}}>{tr('Photo indisponible')}</Text>:
      <Pressable accessibilityRole="button" accessibilityLabel={tr('Agrandir · ')+photo.label} onPress={open}><Animated.View style={{opacity}}>
        <Image source={{uri:full?photo.uri:photo.thumb}} accessible accessibilityLabel={photo.label} cachePolicy="memory-disk"
          contentFit="cover" style={{width:260,height:175,borderRadius:18}}
        onLoad={reveal} onError={()=>full?setFailed(true):setFull(true)}/></Animated.View></Pressable>}
    <Text style={{color:muted}}>{photo.credit||photo.label}</Text>
  </View>;
}

// Aucune photo vérifiée : la savane de l’accueil, annoncée comme une illustration.
function Illustration(){
  const {muted,dark}=useTheme();
  return <View style={{gap:6}}>
    <Image source={dark?require('./savane-mobile-nuit.webp'):require('./savane-mobile.webp')} accessible
      accessibilityLabel={tr('Illustration de savane avec des baobabs')} contentFit="cover"
      style={{width:'100%',aspectRatio:828/330,borderRadius:18}}/>
    <Text style={{color:muted}}>{tr('Illustration · Pas encore de photo vérifiée de ce lieu.')}</Text>
  </View>;
}

export default function Gallery({item,lang}){
  const {accent,muted}=useTheme();
  const neutral=illustrated(item.key);
  const [slide,select]=useState(null);
  const disconnected=offline(useNetworkState());
  const [attempt,retry]=useState(0);
  const [result,setResult]=useState(null);
  useEffect(()=>{
    if(neutral)return;
    let live=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    async function load(){
      const key='teranga.gallery.v1.'+item.key;
      const raw=await AsyncStorage.getItem(key).catch(()=>null);
      if(!live)return;
      const cached=restorePhotos(raw,item.key);
      const show=(images,note,none=false)=>{if(live)setResult({id:item.key,images,note,none});};
      if(raw&&!cached.length)await AsyncStorage.removeItem(key).catch(()=>{});
      if(!live)return;
      if(disconnected){
        clearTimeout(timer);
        show(cached,cached.length?tr('Hors connexion · Photos en mémoire uniquement'):tr('Hors connexion · Réessaie une fois connecté.'));
        return;
      }
      if(cached.length&&!attempt){
        clearTimeout(timer);
        show(cached,'');
        return;
      }
      show(null,'');
      try{
        let found=chosen(item.key);
        if(!found){
          const url=photoURL(item);
          if(!url)throw Error();
          const response=await fetch(url,{signal:controller.signal});
          if(!response.ok)throw Error();
          found=(await response.json()).images;
        }
        if(!live)return;
        const saved=snapshot(item.key,found);
        const images=restorePhotos(saved,item.key);
        if(!images.length){show(cached,cached.length?tr('Aucune nouvelle photo disponible.'):'',!cached.length);return;}
        show(images,'');
        AsyncStorage.setItem(key,saved).catch(()=>{});
      }catch{show(cached,tr('Chargement impossible. Vérifie ta connexion.'));}
      finally{clearTimeout(timer);}
    }
    load();
    return ()=>{live=false;clearTimeout(timer);controller.abort();};
  },[item,attempt,disconnected,neutral]);
  if(neutral)return <Illustration/>;
  if(result?.id!==item.key||!result.images)return <ActivityIndicator color={accent}/>;
  return <View style={{gap:8}}>
    {slide!==null&&<PhotoViewer images={result.images} index={slide} lang={lang} onClose={()=>select(null)}/>}
    {result.none&&<Illustration/>}
    {!!result.note&&<Text style={{color:muted}}>{result.note}</Text>}
    {!!result.images.length&&<ScrollView horizontal contentContainerStyle={{gap:10}}>
      {result.images.map((photo,i)=><Picture photo={photo} open={()=>select(i)} key={attempt+'-'+i+'-'+photo.uri}/>)}
    </ScrollView>}
    {!disconnected&&<Pressable accessibilityRole="button" onPress={()=>retry(n=>n+1)} style={{minHeight:44,justifyContent:'center'}}>
      <Text style={{color:accent,fontWeight:'700'}}>{result.images.length?tr('Actualiser les photos'):tr('Réessayer')}</Text>
    </Pressable>}
  </View>;
}
