import React,{useEffect,useRef,useState} from 'react';
import {AppState,Platform,Pressable,Text,View} from 'react-native';
import * as Location from 'expo-location';
const {themed}=require('./theme');
const {closest,reminder,id}=require('./device');
const {tr}=require('./langue');
const useTheme=themed(()=>({}));

export default function DeviceTools({show}){
  const {ink,card,accent,muted}=useTheme();
  const [results,setResults]=useState([]),[note,setNote]=useState(''),[busy,setBusy]=useState(false);
  const [pending,setPending]=useState(false);
  const current=useRef(0),working=useRef(false);
  useEffect(()=>{
    let live=true;
    async function refresh(){
      if(show)return;
      try{
        const all=await require('expo-notifications').getAllScheduledNotificationsAsync();
        if(live&&!working.current)setPending(all.some(n=>n.identifier===id));
      }catch{}
    }
    refresh();
    const sub=AppState.addEventListener('change',state=>{
      if(state==='active')refresh();
      if(state==='background'&&show){current.current++;setResults([]);setNote('');}
    });
    return ()=>{live=false;current.current++;sub.remove();};
  },[Boolean(show)]);
  async function act(seconds){
    if(working.current)return;
    const token=++current.current;
    working.current=true;setBusy(true);setNote('');
    try{
      if(show){
        setResults([]);
        const permission=await Location.requestForegroundPermissionsAsync();
        if(token!==current.current)return;
        if(!permission.granted){setNote(tr('Position refusée. Recherche une ville dans le guide.'));return;}
        const point=await Location.getCurrentPositionAsync({accuracy:Location.Accuracy.Balanced});
        if(token!==current.current)return;
        const matches=closest(point.coords);
        setResults(matches);
        setNote(matches.length?tr('Distances à vol d’oiseau.'):tr('Aucun lieu du guide à moins de 100 km.'));
      }else{
        const api=require('expo-notifications');
        if(!seconds){
          await api.cancelScheduledNotificationAsync(id);
          setPending(false);setNote(tr('Rappel annulé.'));return;
        }
        if(Platform.OS==='android')await api.setNotificationChannelAsync(id,{name:tr('Carnet'),importance:api.AndroidImportance.DEFAULT});
        const p=await api.requestPermissionsAsync();
        if(token!==current.current)return;
        if(!p.granted){setNote(tr('Notifications refusées. Aucun rappel programmé.'));return;}
        const options=reminder(seconds);
        options.trigger.type=api.SchedulableTriggerInputTypes.TIME_INTERVAL;
        if(Platform.OS!=='android')delete options.trigger.channelId;
        await api.scheduleNotificationAsync(options);
        setPending(true);setNote(seconds===3600?tr('Rappel prévu dans une heure.'):tr('Rappel prévu dans 24 heures.'));
      }
    }catch{setNote(show?tr('Position indisponible. Réessaie ou utilise la recherche.'):tr('Rappels indisponibles sur cet appareil.'));}
    finally{working.current=false;setBusy(false);}
  }
  function button(name,onPress){
    return <Pressable key={name} accessibilityRole="button" disabled={busy} onPress={onPress}
      style={{minHeight:44,justifyContent:'center',opacity:busy?0.6:1}}>
      <Text style={{fontWeight:'700',fontSize:16,color:accent}}>{name}</Text></Pressable>;
  }
  return <View style={{backgroundColor:card,borderRadius:18,padding:14,gap:5}}>
    <Text style={{color:ink,fontWeight:'800',fontSize:17}}>{show?tr('Autour de moi'):tr('Rappel du carnet')}</Text>
    <Text style={{color:muted,lineHeight:20}}>{show?tr('Position utilisée une fois sur ce téléphone. Les filtres du guide ne s’appliquent pas ici.'):tr('Un seul rappel local, sans nom de lieu. Le téléphone peut le différer.')}</Text>
    {show?button(tr('Chercher à proximité'),()=>act()):pending?button(tr('Annuler le rappel'),()=>act(0)):
      <>{button(tr('Dans une heure'),()=>act(3600))}{button(tr('Dans 24 heures'),()=>act(86400))}</>}
    {(busy||!!note)&&<Text style={{color:muted}}>{busy?tr('Un instant…'):note}</Text>}
    {results.map(({item,distance})=>button(item.title+' · '+(distance<1?'< 1':Math.round(distance))+' km',()=>show(item)))}
    {!!results.length&&button(tr('Masquer les résultats'),()=>{setResults([]);setNote('');})}
  </View>;
}
