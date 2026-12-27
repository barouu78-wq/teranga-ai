import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Keyboard,Pressable,ScrollView,Text,TextInput,View} from 'react-native';
import MediaTools from './MediaTools';
import {WebView} from 'react-native-webview';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
const {session,decode}=require('./chat');
const {documentScript,draft,documentHTML}=require('./documentModel');
const {themed}=require('./theme');
const source={uri:session};
const useTheme=themed(()=>({}));

export default function Documents({close,initialMode='cv'}){
  const {ink,paper,accent,muted,card,primary,onPrimary,line,error}=useTheme();
  const [mode,setMode]=useState(initialMode);
  const [form,setForm]=useState({nom:'',contact:'',poste:'',entreprise:'',offre:'',parcours:''});
  const [preview,setPreview]=useState(null),[notes,setNotes]=useState('');
  const [message,setMessage]=useState(''),[job,setJob]=useState(null),[printing,setPrinting]=useState(false);
  const [picking,pick]=useState(false);
  const active=useRef(null),scroll=useRef(null);
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);
  const text={color:ink,fontSize:16,lineHeight:24};
  const input={color:ink,fontSize:16,padding:12,minHeight:50,backgroundColor:card,borderRadius:14,borderColor:line,borderWidth:1};
  function button(label,action,selected=false){
    return <Pressable accessibilityRole="button" disabled={printing} onPress={action}
      style={{minHeight:46,justifyContent:'center',padding:12,borderRadius:14,backgroundColor:selected?primary:card}}>
      <Text style={{color:selected?onPrimary:ink,fontWeight:'700',textAlign:'center'}}>{label}</Text></Pressable>;
  }
  function field(key,label,maxLength,hint,multiline=false){
    return <View style={{gap:5}}><Text style={text}>{label}</Text>
      <TextInput value={form[key]} accessibilityLabel={label} maxLength={maxLength} multiline={multiline}
        style={[input,multiline&&{minHeight:114,textAlignVertical:'top'}]} placeholder={hint} placeholderTextColor={muted}
        onChangeText={value=>setForm(old=>({...old,[key]:value}))}/></View>;
  }
  function top(){
    Keyboard.dismiss();scroll.current?.scrollTo({y:0,animated:false});setMessage('');
  }
  function start(ai){
    if(active.current)return;
    top();setNotes('');
    if(!form.nom.trim()||!form.poste.trim()||(!form.parcours.trim()&&!(ai&&mode==='cv'&&form.fichier))){
      setMessage('Indique ton nom, le poste et ton parcours. Sans IA, le fichier joint ne sera pas lu.');return;
    }
    if(!ai){setPreview(draft(mode,form));return;}
    try{
      const task={script:documentScript(mode,form)+';true;'};
      active.current=task;
      task.timer=setTimeout(()=>finish(task,null),85000);
      setJob(task);
    }catch(e){setMessage(e.message);}
  }
  function finish(task,data){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);active.current=null;setJob(null);
    if(data?.cancel)return;
    const result=data?.[mode];
    try{
      if(!result)throw Error();
      const value=draft(mode,form,result);
      setNotes([result.alerte,...(result.a_verifier||[]),...(result.manque||[])].filter(Boolean).join('\n'));
      setPreview(value);
    }catch{
      setMessage(data?.error===429?'Trop de demandes. Réessaie plus tard.':'Rédaction indisponible. Réessaie ou continue sans IA.');
    }
  }
  async function share(){
    top();
    if(!preview.trim()){setMessage('Ton document est vide.');return;}
    setPrinting(true);
    try{
      const html=documentHTML(preview);
      if(!await Sharing.isAvailableAsync()){await Print.printAsync({html});return;}
      const {uri}=await Print.printToFileAsync({html,width:595,height:842});
      await Sharing.shareAsync(uri,{mimeType:'application/pdf',UTI:'com.adobe.pdf'});
    }catch{setMessage('Export interrompu. Ton texte reste disponible ici.');}
    finally{setPrinting(false);}
  }
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}>{button('Retour',close)}</View>
    <ScrollView ref={scroll} automaticallyAdjustKeyboardInsets keyboardShouldPersistTaps="handled" contentContainerStyle={{padding:16,gap:14}}>
      <Text style={{color:accent,fontWeight:'800',letterSpacing:2}}>TERANGA AI · EMPLOI</Text>
      <Text accessibilityRole="header" style={{fontWeight:'800',fontSize:28,color:ink}}>{mode==='cv'?'Mon CV':'Lettre de motivation'}</Text>
      {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
      {picking?<MediaTools mode="file" close={()=>pick(false)} attach={fichier=>{setForm({...form,fichier});pick(false);}}
        fileNotice="2 Mo maximum. Ton CV sera transmis à Claude uniquement si tu choisis la rédaction avec IA."/>:job?<><ActivityIndicator color={accent}/><Text style={text}>Teranga prépare ton brouillon…</Text>
        {button('Annuler',()=>finish(job,{cancel:true}))}
        <View pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={{width:2,height:2,opacity:0}}>
          <WebView source={source} injectedJavaScript={job.script} injectedJavaScriptForMainFrameOnly
            originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never" onOpenWindow={()=>{}}
            onShouldStartLoadWithRequest={r=>r.url===session} onError={()=>finish(job,null)} onHttpError={()=>finish(job,null)}
            onMessage={({nativeEvent:e})=>finish(job,decode(e.url,e.data))}/>
        </View></>:preview!==null?<><Text style={text}>Aperçu modifiable · Vérifie les informations avant l’envoi.</Text>
        {!!notes&&<Text style={{color:accent}}>{notes}</Text>}
        <TextInput accessibilityLabel="Texte du document" multiline scrollEnabled={false} value={preview}
          onChangeText={setPreview} style={[input,{minHeight:260,textAlignVertical:'top',lineHeight:24}]}/>
        {button(printing?'Préparation…':'Partager ou enregistrer le PDF',share,true)}
        {button('Revenir au formulaire',()=>{top();setPreview(null);})}
        <Text style={{color:muted}}>Revenir au formulaire efface les corrections de cet aperçu.</Text></>:<>
        <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>
          {button('CV',()=>setMode('cv'),mode==='cv')}
          {button('Lettre de motivation',()=>{setMode('lettre');setForm({...form,fichier:null});},mode==='lettre')}
        </View>
        <Text style={{color:muted}}>Ton brouillon s’efface en quittant cet écran. Les champs nom et coordonnées restent sur ton téléphone.</Text>
        {field('nom','Prénom et nom',80)}
        {field('contact','Coordonnées (facultatif)',250,'Ville, téléphone, e-mail')}
        {field('poste','Poste visé',120)}
        {mode==='lettre'&&field('entreprise','Entreprise (facultatif)',120)}
        {mode==='cv'&&(form.fichier?button('Retirer · '+form.fichier.nom,()=>setForm({...form,fichier:null})):
          button('Joindre un CV pour l’IA · PDF, Word ou photo',()=>{top();pick(true);}))}
        {field('parcours','Ton parcours',6000,mode==='cv'?'Expériences, dates, formation, compétences et langues':'Décris ton parcours et ta motivation ou écris le corps de ta lettre.',true)}
        {button('Prévisualiser sans IA',()=>start(false),true)}
        {field('offre','Offre d’emploi (facultatif)',6000,'Colle l’annonce pour adapter le texte avec l’IA.',true)}
        <Text style={{color:muted}}>Avec l’IA, Teranga transmet ton parcours, le poste, l’offre{mode==='lettre'? ' et l’entreprise':form.fichier?' et le fichier joint, y compris ses coordonnées':''} à Claude. Évite les informations sensibles dans ces champs.</Text>
        {button('Rédiger avec l’IA',()=>start(true))}
      </>}
    </ScrollView>
  </View>;
}
