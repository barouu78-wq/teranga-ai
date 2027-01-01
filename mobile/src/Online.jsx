
import React,{useState} from 'react';
import {ActivityIndicator,Alert,Linking,Pressable,StyleSheet,Text,View} from 'react-native';
import {WebView} from 'react-native-webview';
const {themed}=require("./theme");
const {internalPage}=require('./explorer');
const {tr}=require('./langue');

function visit(url){
  if(typeof url!=='string'||!/^https:\/\//i.test(url))return;
  Linking.openURL(url).catch(()=>Alert.alert(tr('Impossible d’ouvrir ce lien.')));
}
export function external(url){
  if(!/^https:\/\//i.test(url))return;
  Alert.alert(tr('Ouvrir dans le navigateur ?'),url.slice(0,160),[
    {text:tr('Annuler'),style:'cancel'},{text:tr('Ouvrir'),onPress:()=>visit(url)}
  ]);
}
export default function Online({url,close}){
  const {s,accent}=useTheme();
  const [popup,setPopup]=useState(null);
  const current=popup||url;
  const [failed,setFailed]=useState(false);
  const [busy,setBusy]=useState(true);
  return <View style={s.root}>
    <View style={s.bar}>
      <Pressable accessibilityRole="button" onPress={close} style={s.touch}><Text style={s.link}>{tr('Retour')}</Text></Pressable>
      {busy&&!failed?<ActivityIndicator color={accent}/>:<Text style={s.host}>teranga-ai.fr</Text>}
      <Pressable accessibilityRole="button" onPress={()=>external(current)} style={s.touch}><Text style={s.link}>{tr('Navigateur')}</Text></Pressable>
    </View>
    {failed||!internalPage(current)?<View style={s.error}>
      <Text style={s.message}>{tr('La page n’a pas pu se charger. Le guide et le carnet restent disponibles.')}</Text>
      <Pressable accessibilityRole="button" onPress={()=>{setBusy(true);setFailed(false);}} style={s.touch}><Text style={s.link}>{tr('Réessayer')}</Text></Pressable>
    </View>:<WebView source={{uri:current}} style={s.root}
      originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never"
      onShouldStartLoadWithRequest={request=>{
        if(internalPage(request.url))return true;
        if(request.isTopFrame!==false)external(request.url);
        return false;
      }}
      onOpenWindow={({nativeEvent:{targetUrl}})=>{
        if(internalPage(targetUrl))setPopup(targetUrl);
        else external(targetUrl);
      }}
      onLoadStart={()=>setBusy(true)} onLoadEnd={()=>setBusy(false)}
      onError={()=>setFailed(true)}
      onHttpError={event=>{if(event.nativeEvent.url===current&&event.nativeEvent.statusCode>=400)setFailed(true);}}/>}
  </View>;
}
const useTheme=themed(({ink,accent,muted,paper})=>StyleSheet.create({
  root:{flex:1,backgroundColor:paper},bar:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:6,paddingRight:54},
  touch:{minHeight:48,justifyContent:'center',paddingHorizontal:10},link:{color:accent,fontSize:16,fontWeight:'700'},
  host:{color:muted,fontSize:12,flexShrink:1},error:{padding:24,gap:12},message:{fontSize:17,lineHeight:25,color:ink}
}));
