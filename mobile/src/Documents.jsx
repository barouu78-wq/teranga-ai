import React,{useEffect,useImperativeHandle,useRef,useState} from 'react';
import {ActivityIndicator,Alert,Keyboard,Pressable,ScrollView,Text,TextInput,View} from 'react-native';
import MediaTools from './MediaTools';
import {WebView} from 'react-native-webview';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
const {session,decode}=require('./chat');
const {documentScript,draft,documentHTML,documentResult,documentError,validateForm}=require('./documentModel');
const {themed}=require('./theme');
const source={uri:session};
const useTheme=themed(()=>({}));

export default function Documents({close,initialMode='cv',backRef}){
  const {ink,paper,accent,muted,card,primary,onPrimary,line,error}=useTheme();
  const [mode,setMode]=useState(initialMode);
  const cv=mode==='cv';
  const [form,setForm]=useState({nom:'',contact:'',poste:'',entreprise:'',offre:'',parcours:'',
    corps:'',formation:'',competences:'',langues:''});
  const [drafts,setDrafts]=useState({cv:null,lettre:null});
  const [editing,setEditing]=useState(false),[expanded,setExpanded]=useState(false);
  const [message,setMessage]=useState(''),[job,setJob]=useState(null),[printing,setPrinting]=useState(false);
  const [picking,pick]=useState(false);
  const active=useRef(null),scroll=useRef(null),exporting=useRef(false);
  const preview=drafts[mode];
  useEffect(()=>()=>{clearTimeout(active.current?.timer);active.current=null;},[]);
  useImperativeHandle(backRef,()=>back);
  const text={color:ink,fontSize:16,lineHeight:24};
  const help={color:muted,fontSize:14,lineHeight:20};
  const input={color:ink,fontSize:16,padding:12,minHeight:50,backgroundColor:card,borderRadius:14,borderColor:line,borderWidth:1};
  function button(label,action,selected=false){
    return <Pressable accessibilityRole="button" disabled={printing} onPress={action}
      style={({pressed})=>({minHeight:46,justifyContent:'center',padding:12,borderRadius:14,
        opacity:pressed||printing?0.68:1,backgroundColor:selected?primary:card})}>
      <Text style={{color:selected?onPrimary:ink,fontWeight:'700',textAlign:'center'}}>{label}</Text></Pressable>;
  }
  function field(key,label,maxLength,hint,multiline=false){
    return <View style={{gap:5}}><Text style={text}>{label}</Text>
      <TextInput key={key} value={form[key]} accessibilityLabel={label} maxLength={maxLength} multiline={multiline}
        style={[input,multiline&&{minHeight:108,textAlignVertical:'top'}]} placeholder={hint} placeholderTextColor={muted}
        onChangeText={value=>{setMessage('');setForm(old=>({...old,[key]:value}));}}/></View>;
  }
  function top(){
    Keyboard.dismiss();scroll.current?.scrollTo({y:0,animated:false});setMessage('');
  }
  function back(){
    if(exporting.current)return;
    top();
    if(active.current){finish(active.current,{cancel:true});return;}
    if(picking){pick(false);return;}
    if(editing){setEditing(false);return;}
    if(!drafts.cv&&!drafts.lettre&&!Object.values(form).some(Boolean)){close();return;}
    Alert.alert('Quitter la candidature ?','Les champs et les deux brouillons seront effacés de cet écran. Les PDF déjà enregistrés resteront disponibles.',[
      {text:'Rester',style:'cancel'},{text:'Quitter',style:'destructive',onPress:close}
    ]);
  }
  function open(target,value){
    top();
    if(value)setDrafts(old=>({...old,[target]:{...value,original:value.text}}));
    setMode(target);setEditing(true);
  }
  function replace(target,action){
    const previous=drafts[target];
    if(!previous)return action();
    Alert.alert(target==='cv'?'Remplacer ton CV ?':'Remplacer ta lettre ?',
      'Le nouvel aperçu remplacera ton brouillon et ses corrections uniquement si la préparation réussit.',[
        {text:'Conserver',style:'cancel'},{text:'Remplacer',onPress:action}
      ]);
  }
  function openLetter(){
    const letter=preview.letter;
    if(drafts.lettre?.original===letter){open('lettre');return;}
    replace('lettre',()=>open('lettre',{text:letter,notes:preview.notes}));
  }
  function start(ai){
    if(active.current||exporting.current)return;
    top();
    try{validateForm(mode,form,ai);}
    catch(e){setMessage(e.message);return;}
    replace(mode,()=>{
      if(active.current)return;
      if(!ai){open(mode,{text:draft(mode,form)});return;}
      const task={mode,form,script:documentScript(mode,form)+';true;'};
      active.current=task;
      task.timer=setTimeout(()=>finish(task,{error:'timeout'}),85000);
      setJob(task);
    });
  }
  function finish(task,data){
    if(!task||active.current!==task)return;
    clearTimeout(task.timer);active.current=null;setJob(null);
    if(data?.cancel)return;
    try{open(task.mode,documentResult(task.mode,task.form,data));}
    catch(e){setMessage(e.message||documentError());}
  }
  async function share(){
    if(exporting.current)return;
    top();
    if(!preview.text.trim()){setMessage('Ton document est vide.');return;}
    exporting.current=true;setPrinting(true);
    try{
      const html=documentHTML(preview.text,mode);
      if(!await Sharing.isAvailableAsync()){await Print.printAsync({html});return;}
      const {uri}=await Print.printToFileAsync({html,width:595,height:842});
      await Sharing.shareAsync(uri,{mimeType:'application/pdf',UTI:'com.adobe.pdf'});
    }catch{setMessage('Export interrompu. Ton texte reste disponible ici.');}
    finally{exporting.current=false;setPrinting(false);}
  }
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}>{button('Retour',back)}</View>
    <ScrollView ref={scroll} automaticallyAdjustKeyboardInsets keyboardDismissMode="on-drag" keyboardShouldPersistTaps="handled" contentContainerStyle={{padding:16,gap:14}}>
      <Text style={{color:accent,fontWeight:'800',letterSpacing:2}}>TERANGA AI · EMPLOI</Text>
      <Text accessibilityRole="header" style={{fontWeight:'800',fontSize:28,color:ink}}>{cv?'Mon CV':'Lettre de motivation'}</Text>
      {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
      {picking?<MediaTools mode="file" close={()=>pick(false)} attach={fichier=>{setForm(old=>({...old,fichier}));pick(false);}}
        fileNotice="2 Mo maximum. Ton CV sera transmis à Claude uniquement si tu choisis la rédaction du CV avec IA."/>:job?<><ActivityIndicator color={accent}/><Text style={text}>Teranga prépare ton brouillon…</Text>
        {button('Annuler',()=>finish(job,{cancel:true}))}
        <View pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={{width:2,height:2,opacity:0}}>
          <WebView source={source} injectedJavaScript={job.script} injectedJavaScriptForMainFrameOnly
            originWhitelist={['*']} allowFileAccess={false} mixedContentMode="never" onOpenWindow={()=>{}}
            onShouldStartLoadWithRequest={r=>r.url===session} onError={()=>finish(job,null)}
            onHttpError={({nativeEvent:e})=>finish(job,{error:e.statusCode})}
            onRenderProcessGone={()=>finish(job,null)} onContentProcessDidTerminate={()=>finish(job,null)}
            onMessage={({nativeEvent:e})=>finish(job,decode(e.url,e.data))}/>
        </View></>:editing&&preview?<><Text style={text}>Aperçu modifiable · Relis ton document avant de le partager.</Text>
        {!!preview.notes&&<Text style={{color:accent}}>À vérifier avant l’envoi (hors PDF){'\n'}{preview.notes}</Text>}
        {cv&&!!preview.letter&&button('Ouvrir la lettre jointe au CV',openLetter)}
        <TextInput key={mode} accessibilityLabel="Texte du document" multiline scrollEnabled={false} editable={!printing} value={preview.text}
          onChangeText={value=>setDrafts(old=>({...old,[mode]:{...old[mode],text:value}}))}
          style={[input,{minHeight:260,textAlignVertical:'top',lineHeight:24}]}/>
        {button(printing?'Préparation…':'Partager ou enregistrer le PDF',share,true)}
        {!cv&&!!drafts.cv&&button('Reprendre mon CV',()=>open('cv'))}
        {cv&&!preview.letter&&!!drafts.lettre&&button('Reprendre ma lettre',()=>open('lettre'))}
        {button('Revenir au formulaire',back)}
        <Text style={help}>Tes corrections restent dans cet aperçu jusqu’à la fermeture de la candidature.</Text></>:<>
        <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>
          {button('CV',()=>{top();setMode('cv');},cv)}
          {button('Lettre de motivation',()=>{top();setMode('lettre');},!cv)}
        </View>
        {!!preview&&button(cv?'Reprendre mon CV':'Reprendre ma lettre',()=>open(mode),true)}
        {!cv&&!preview&&!!drafts.cv?.letter&&button('Ouvrir la lettre jointe au CV',()=>open('lettre',{text:drafts.cv.letter,notes:drafts.cv.notes}))}
        <Text style={help}>Les deux documents partagent ton identité, ton poste, ton offre et ton parcours. Chaque aperçu garde ses propres corrections jusqu’à la fermeture.</Text>
        {field('nom','Prénom et nom',80)}
        {field('contact','Coordonnées (facultatif)',250,'Ville, téléphone, e-mail')}
        {field('poste','Poste visé',120,'Ex. conseiller de vente')}
        {!cv&&field('entreprise','Entreprise (facultatif)',120)}
        {field('offre','Offre d’emploi (facultatif)',6000,cv?'Avec une annonce, l’IA peut aussi préparer ta lettre.':'Laisse vide pour une candidature spontanée.',true)}
        {cv?<>
          {field('parcours','Ton parcours',6000,'Expériences, stages, missions et dates',true)}
          {button(expanded?'Masquer les rubriques':'Formation, compétences et langues',()=>setExpanded(!expanded))}
          {expanded&&<>
            {field('formation','Formation',2000,'Diplômes, écoles et dates',true)}
            {field('competences','Compétences',1500,'Outils et savoir-faire',true)}
            {field('langues','Langues',500,'Langues et niveaux')}
          </>}
          {!!form.fichier&&<Text style={help}>Sans IA, seul le texte saisi figurera dans ton CV.</Text>}
        </>:<>
          {field('corps','Texte de ta lettre sans IA',6000,'Explique ta motivation et tes compétences. La date, les salutations et la signature sont ajoutées.',true)}
          <Text style={help}>Le texte de cette case reste sur ton téléphone. La rédaction avec IA utilise le parcours ci-dessous.</Text>
        </>}
        {button('Prévisualiser sans IA',()=>start(false),true)}
        <Text style={{color:accent,fontWeight:'800'}}>Rédaction avec l’IA</Text>
        {cv?(form.fichier?button('Retirer · '+form.fichier.nom,()=>setForm(old=>({...old,fichier:null}))):
          button('Joindre un CV · PDF, DOCX ou photo',()=>{top();pick(true);})):
          field('parcours','Ton parcours pour l’IA',6000,'Décris tes expériences, tes compétences et ta motivation.',true)}
        <Text style={help}>Teranga transmet à Claude le poste, l’offre et ton parcours{cv?' avec les rubriques du CV'+(form.fichier?' et le fichier joint, y compris les coordonnées qu’il contient':''):' et l’entreprise, sans la pièce jointe du CV'}. Les champs nom et coordonnées restent sur ton téléphone. Évite les informations sensibles.</Text>
        {button('Rédiger avec l’IA',()=>start(true))}
      </>}
    </ScrollView>
  </View>;
}
