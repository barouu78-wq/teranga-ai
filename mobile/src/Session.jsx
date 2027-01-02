import React,{useRef,useState} from 'react';
import {View} from 'react-native';
import {WebView} from 'react-native-webview';
const {session,decode}=require('./chat');
const source={uri:session};

// Vue invisible et éphémère pour un seul envoi au site : elle porte le cookie et le jeton, et ne quitte jamais /csrf.
// receive reçoit un événement décodé (ou null), fail un code HTTP, 'network' ou 'process'.
export default function Session({script,receive,fail}){
  const stopped=()=>fail('process');
  return <View style={{position:'absolute',height:2,width:2,opacity:0,overflow:'hidden'}} pointerEvents="none"
    accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
    <WebView source={source} originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never"
      onShouldStartLoadWithRequest={r=>r.url===session} onOpenWindow={()=>{}}
      injectedJavaScript={script} injectedJavaScriptForMainFrameOnly
      onMessage={({nativeEvent:e})=>receive(decode(e.url,e.data))} onError={()=>fail('network')}
      onHttpError={({nativeEvent:e})=>fail(e.statusCode)}
      onContentProcessDidTerminate={stopped} onRenderProcessGone={stopped}/>
  </View>;
}

// La connexion au site s’ouvre quand la personne touche la zone de saisie : sa question part ensuite sans cette attente.
// Seule la page /csrf est chargée, sans aucun texte, et au plus une fois toutes les quatre minutes.
export function useConnection(){
  const [round,setRound]=useState(0);
  const last=useRef(0);
  function prepare(){
    if(Date.now()-last.current<240000)return;
    last.current=Date.now();
    setRound(n=>n+1);
  }
  return [prepare,round>0&&<Session key={'connexion-'+round} receive={()=>{}} fail={()=>{last.current=0;}}/>];
}
