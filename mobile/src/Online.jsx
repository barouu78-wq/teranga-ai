
import React,{useState} from 'react';
import {ActivityIndicator,Alert,Linking,Pressable,StyleSheet,Text,View} from 'react-native';
import {WebView} from 'react-native-webview';
const {themed}=require("./theme");
const {internalPage}=require('./explorer');

function visit(url){
  if(typeof url!=='string'||!url.startsWith('https://'))return;
  Linking.openURL(url).catch(()=>Alert.alert('Impossible d’ouvrir ce lien.'));
}
function external(url){
  if(!url?.startsWith('https://'))return;
  Alert.alert('Ouvrir dans le navigateur ?',url.slice(0,160),[
    {text:'Annuler',style:'cancel'},{text:'Ouvrir',onPress:()=>visit(url)}
  ]);
}
export default function Online({url,close}){
  const {s,accent}=useTheme();
  const [failed,setFailed]=useState(false);
  const [busy,setBusy]=useState(true);
  return <View style={s.root}>
    <View style={s.bar}>
      <Pressable accessibilityRole="button" onPress={close} style={s.touch}><Text style={s.link}>Retour</Text></Pressable>
      {busy&&!failed?<ActivityIndicator color={accent}/>:<Text style={s.host}>teranga-ai.fr</Text>}
      <Pressable accessibilityRole="button" onPress={()=>visit(url)} style={s.touch}><Text style={s.link}>Navigateur</Text></Pressable>
    </View>
    {failed||!internalPage(url)?<View style={s.error}>
      <Text style={s.message}>La page n’a pas pu se charger. Le guide et le carnet restent disponibles.</Text>
      <Pressable accessibilityRole="button" onPress={()=>{setBusy(true);setFailed(false);}} style={s.touch}><Text style={s.link}>Réessayer</Text></Pressable>
    </View>:<WebView source={{uri:url}} style={s.root}
      originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never"
      onShouldStartLoadWithRequest={request=>{
        if(internalPage(request.url))return true;
        if(request.isTopFrame!==false)external(request.url);
        return false;
      }}
      onOpenWindow={event=>external(event.nativeEvent.targetUrl)}
      onLoadStart={()=>setBusy(true)} onLoadEnd={()=>setBusy(false)}
      onError={()=>setFailed(true)}
      onHttpError={event=>{if(event.nativeEvent.url===url&&event.nativeEvent.statusCode>=400)setFailed(true);}}/>}
  </View>;
}
const useTheme=themed(({ink,accent,muted,paper})=>StyleSheet.create({
  root:{flex:1,backgroundColor:paper},bar:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:6,paddingRight:54},
  touch:{minHeight:48,justifyContent:'center',paddingHorizontal:10},link:{color:accent,fontSize:16,fontWeight:'700'},
  host:{color:muted,fontSize:12,flexShrink:1},error:{padding:24,gap:12},message:{fontSize:17,lineHeight:25,color:ink}
}));
