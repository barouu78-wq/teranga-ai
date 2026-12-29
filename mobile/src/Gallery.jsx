import React,{useEffect,useRef,useState} from 'react';
import {AccessibilityInfo,ActivityIndicator,Animated,Modal,Pressable,ScrollView,Text,View} from 'react-native';
import {SafeAreaProvider,SafeAreaView} from 'react-native-safe-area-context';
import {Image} from 'expo-image';
import {useNetworkState} from 'expo-network';
import AsyncStorage from '@react-native-async-storage/async-storage';
const {snapshot,restorePhotos,offline}=require('./photoCache');
const {photoURL}=require('./media');
const {themed}=require('./theme');
const useTheme=themed(()=>({}));

function Picture({photo,open}){
  const {muted}=useTheme();
  const opacity=useRef(new Animated.Value(0)).current;
  const [failed,setFailed]=useState(false);
  async function reveal(){
    const reduced=await AccessibilityInfo.isReduceMotionEnabled().catch(()=>true);
    if(reduced)opacity.setValue(1);
    else Animated.timing(opacity,{toValue:1,duration:260,useNativeDriver:true}).start();
  }
  return <View style={{width:260,gap:6}}>
    {failed?<Text style={{color:muted}}>Photo indisponible</Text>:
      <Pressable accessibilityRole="button" accessibilityLabel={"Agrandir · "+photo.label} onPress={open}><Animated.View style={{opacity}}>
        <Image source={{uri:photo.uri}} accessible accessibilityLabel={photo.label} cachePolicy="memory-disk"
          contentFit="cover" style={{width:260,height:175,borderRadius:18}}
        onLoad={reveal} onError={()=>setFailed(true)}/></Animated.View></Pressable>}
    <Text style={{color:muted}}>{photo.credit||photo.label}</Text>
  </View>;
}

export default function Gallery({item}){
  const {accent,muted}=useTheme();
  const [slide,select]=useState(null);
  const disconnected=offline(useNetworkState());
  const [attempt,retry]=useState(0);
  const [result,setResult]=useState(null);
  useEffect(()=>{
    let live=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    async function load(){
      const key='teranga.gallery.v1.'+item.key;
      const raw=await AsyncStorage.getItem(key).catch(()=>null);
      if(!live)return;
      const cached=restorePhotos(raw,item.key);
      const show=(images,note)=>{if(live)setResult({id:item.key,images,note});};
      if(raw&&!cached.length)await AsyncStorage.removeItem(key).catch(()=>{});
      if(!live)return;
      if(disconnected){
        clearTimeout(timer);
        show(cached,cached.length?'Hors connexion · Photos en mémoire uniquement':'Hors connexion · Réessaie une fois connecté.');
        return;
      }
      if(cached.length&&!attempt){
        clearTimeout(timer);
        show(cached,'');
        return;
      }
      show(null,'');
      try{
        const url=photoURL(item);
        if(!url)throw Error();
        const response=await fetch(url,{signal:controller.signal});
        if(!response.ok)throw Error();
        const data=await response.json();
        if(!live)return;
        const saved=snapshot(item.key,data.images);
        const images=restorePhotos(saved,item.key);
        if(!images.length){show(cached,'Aucune nouvelle photo disponible.');return;}
        show(images,'');
        AsyncStorage.setItem(key,saved).catch(()=>{});
      }catch{show(cached,'Chargement impossible. Vérifie ta connexion.');}
      finally{clearTimeout(timer);}
    }
    load();
    return ()=>{live=false;clearTimeout(timer);controller.abort();};
  },[item,attempt,disconnected]);
  if(result?.id!==item.key||!result.images)return <ActivityIndicator color={accent}/>;
  const photo=result.images[slide];
  function control(label,onPress){
    return <Pressable accessibilityRole="button" onPress={onPress} style={{padding:14}}>
      <Text style={{color:'#fff',fontWeight:'700'}}>{label}</Text></Pressable>;
  }
  return <View style={{gap:8}}>
    {!!photo&&<Modal visible onRequestClose={()=>select(null)}>
      <SafeAreaProvider><SafeAreaView style={{flex:1,backgroundColor:'#101010',padding:12}}>
        {control('Fermer',()=>select(null))}
        <Image source={{uri:photo.uri}} accessibilityLabel={photo.label} accessible contentFit="contain" cachePolicy="memory-disk" style={{flex:1}}/>
        <Text style={{color:'white',textAlign:'center'}}>{slide+1} / {result.images.length} · {photo.credit||photo.label}</Text>
        <View style={{flexDirection:'row',justifyContent:'space-between'}}>
          {slide>0&&control('Précédente',()=>select(slide-1))}
          {slide+1<result.images.length&&control('Suivante',()=>select(slide+1))}
        </View>
      </SafeAreaView></SafeAreaProvider>
    </Modal>}
    {!!result.note&&<Text style={{color:muted}}>{result.note}</Text>}
    {!!result.images.length&&<ScrollView horizontal contentContainerStyle={{gap:10}}>
      {result.images.map((photo,i)=><Picture photo={photo} open={()=>select(i)} key={attempt+'-'+i+'-'+photo.uri}/>)}
    </ScrollView>}
    {!disconnected&&<Pressable accessibilityRole="button" onPress={()=>retry(n=>n+1)} style={{minHeight:44,justifyContent:'center'}}>
      <Text style={{color:accent,fontWeight:'700'}}>{result.images.length?'Actualiser les photos':'Réessayer'}</Text>
    </Pressable>}
  </View>;
}
