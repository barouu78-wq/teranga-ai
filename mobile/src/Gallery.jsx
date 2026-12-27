import React,{useEffect,useRef,useState} from 'react';
import {AccessibilityInfo,ActivityIndicator,Animated,ScrollView,Text,View} from 'react-native';
const {photos}=require('./chat');
const {photoURL}=require('./media');
const {themed}=require('./theme');
const useTheme=themed(()=>({}));

function Picture({photo}){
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
      <Animated.Image source={{uri:photo.uri}} accessibilityLabel={photo.label} style={{width:260,height:175,borderRadius:18,opacity}}
        onLoad={reveal} onError={()=>setFailed(true)}/>}
    <Text style={{color:muted}}>{photo.credit||photo.label}</Text>
  </View>;
}

export default function Gallery({item}){
  const {accent,muted}=useTheme();
  const [images,setImages]=useState(null);
  useEffect(()=>{
    let live=true;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),15000);
    async function load(){
      try{
        const url=photoURL(item);
        if(!url)throw Error();
        const response=await fetch(url,{signal:controller.signal});
        if(!response.ok)throw Error();
        const data=await response.json();
        if(live)setImages(photos(data.images));
      }catch{if(live)setImages([]);}
      finally{clearTimeout(timer);}
    }
    load();
    return ()=>{live=false;clearTimeout(timer);controller.abort();};
  },[item]);
  if(!images)return <ActivityIndicator color={accent}/>;
  if(!images.length)return <Text style={{color:muted}}>Aucune photo disponible pour le moment.</Text>;
  return <ScrollView horizontal contentContainerStyle={{gap:10}}>
    {images.map((photo,i)=><Picture photo={photo} key={i}/>)}
  </ScrollView>;
}
