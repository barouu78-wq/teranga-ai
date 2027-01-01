import React,{useEffect,useImperativeHandle,useRef,useState} from 'react';
import {ActivityIndicator,Alert,AppState,Image,Keyboard,Platform,Pressable,ScrollView,Text,TextInput,View} from 'react-native';
import * as Coffre from './coffre';
import MediaTools,{pickPortrait} from './MediaTools';
import {WebView} from 'react-native-webview';
import Session from './Session';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
import {File,Paths,Directory} from 'expo-file-system';
const {expiredExport,cacheFile}=require('./media');
const {storedDraft,tones,fileOnly,saveDraft,applicationContext,templates,documentScript,draft,documentHTML,documentResult,documentError,validateForm}=require('./documentModel');
const {draftKey,packDraft,readDraft}=require('./brouillon');
const {themed}=require('./theme');
const {tr}=require('./langue');
const useTheme=themed(()=>({}));

// Seuls les PDF de partage de Teranga sont placés ici.
export function cleanExports(all=false){
  let failed=false;
  try{
    const dir=new Directory(Paths.cache,'TerangaPartage');
    if(dir.exists)for(const entry of dir.list()){
      if(entry instanceof File&&expiredExport(entry.name,all?Infinity:Date.now())){
        try{entry.delete();}catch{failed=true;}
      }
    }
  }catch{failed=true;}
  if(all&&failed)throw Error('Nettoyage incomplet');
}
async function shareExport(uri,cv){
  if(!cacheFile(Paths.cache.uri,uri))throw Error('PDF hors du cache');
  const dir=new Directory(Paths.cache,'TerangaPartage');
  const target=new File(dir,(cv?'CV-':'Lettre-')+Date.now()+'.pdf');
  const file=new File(uri);
  let shared=false;
  const remove=()=>{try{if(file.exists)file.delete();}catch{}};
  try{
    dir.create({idempotent:true,intermediates:true});
    await file.move(target);
    await Sharing.shareAsync(target.uri,{mimeType:'application/pdf',UTI:'com.adobe.pdf'});
    shared=true;
  }finally{
    // Android peut fermer le sélecteur avant que le destinataire ait lu le PDF.
    if(shared&&Platform.OS==='android')setTimeout(remove,600000);
    else remove();
  }
}
export default function Documents({close,initialMode='cv',backRef}){
  const {ink,paper,accent,muted,card,primary,onPrimary,line,error}=useTheme();
  const [mode,setMode]=useState(initialMode);
  const cv=mode==='cv';
  const [form,setForm]=useState({nom:'',contact:'',poste:'',entreprise:'',offre:'',parcours:'',
    corps:'',guide:false,motivation:'',exemple:'',disponibilite:'',precision:'',formation:'',competences:'',langues:''});
  const [drafts,setDrafts]=useState({cv:null,lettre:null});
  const [editing,setEditing]=useState(false),[expanded,setExpanded]=useState(false);
  const [message,setMessage]=useState(''),[job,setJob]=useState(null),[printing,setPrinting]=useState(false);
  const [picking,pick]=useState(false);
  const active=useRef(null),scroll=useRef(null),exporting=useRef(false);
  const onlyFile=cv&&fileOnly(form);
  const preview=drafts[mode];
  const changed=preview&&preview.context!==applicationContext(preview.origin,form);
  const mismatch=tr('Le formulaire a changé depuis cet aperçu. Vérifie les coordonnées, le poste et le destinataire avant de partager.');
  const [styles,setStyles]=useState({cv:'teranga',lettre:'teranga'});
  const [layout,setLayout]=useState(false);
  const template=styles[mode];
  const [colors,setColors]=useState({cv:'',lettre:''});
  const [portrait,setPortrait]=useState(null);
  const choosing=useRef(false);
  const tone=colors[mode];
  const options={tone,portrait:cv?portrait:null};
  useEffect(()=>{cleanExports();},[]);
  const [ready,setReady]=useState(false),[unsaved,setUnsaved]=useState(false);
  const [readError,setReadError]=useState(false),[readAttempt,setReadAttempt]=useState(0);
  const leaving=useRef(false);
  const firstLoad=useRef(true);
  const flush=useRef(()=>{});
  useEffect(()=>{
    let live=true;
    Coffre.getItem(draftKey).then(raw=>{
      const old=readDraft(raw);
      if(!live)return;
      if(raw!==null&&!old){setReadError('illisible');return;}
      if(old){
        setForm(form=>({...form,...old.form}));
        setDrafts(old.drafts);setStyles(old.styles);setColors(old.colors);
        setMessage(tr('Brouillon retrouvé. Ajoute à nouveau la photo ou le fichier joint si besoin.'));
      }
      setReady(true);
    }).catch(()=>{if(live)setReadError(true);});
    return ()=>{live=false;};
  },[readAttempt]);
  useEffect(()=>{
    const sub=AppState.addEventListener('change',state=>{if(state!=='active')flush.current();});
    return ()=>{sub.remove();flush.current();};
  },[]);
  // Une écriture après une courte pause, ou aussitôt quand l’application passe en arrière-plan.
  useEffect(()=>{
    if(!ready)return;
    // Ouvrir un ancien brouillon ne doit pas réécrire ses champs avant la première modification.
    if(firstLoad.current){firstLoad.current=false;return;}
    const raw=packDraft({form,drafts,styles,colors});
    const save=()=>{
      if(leaving.current)return;
      clearTimeout(timer);
      (raw?Coffre.setItem(draftKey,raw):Coffre.removeItem(draftKey))
        .then(()=>{
          if(flush.current===save)flush.current=()=>{};
          setUnsaved(false);
        },()=>setUnsaved(true));
    };
    const timer=setTimeout(save,500);
    flush.current=save;
    return ()=>clearTimeout(timer);
  },[ready,form,drafts,styles,colors]);
  function quit(){
    if(leaving.current)return;
    leaving.current=true;
    Coffre.removeItem(draftKey)
      .then(()=>{flush.current=()=>{};close();})
      .catch(()=>{
        leaving.current=false;
        Alert.alert(tr('Brouillon non effacé'),tr('La candidature reste ouverte. Réessaie de la quitter pour l’effacer.'));
      });
  }
  async function choosePortrait(){
    if(choosing.current||exporting.current)return;
    choosing.current=true;
    Keyboard.dismiss();
    try{
      const data=await pickPortrait();
      if(data)setPortrait(data);
    }catch{Alert.alert(tr('Photo indisponible'),tr('Choisis une autre image ou continue sans photo.'));}
    finally{choosing.current=false;}
  }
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
      <TextInput key={key} testID={'candidature-'+key} value={form[key]} accessibilityLabel={label} maxLength={maxLength} multiline={multiline}
        style={[input,multiline&&{minHeight:108,textAlignVertical:'top'}]} placeholder={hint} placeholderTextColor={muted}
        onChangeText={value=>{setMessage('');setForm(old=>({...old,[key]:value}));}}/></View>;
  }
  function top(){
    Keyboard.dismiss();scroll.current?.scrollTo({y:0,animated:false});setMessage('');
  }
  function back(){
    if(readError){close();return;}
    if(exporting.current||!ready)return;
    top();
    if(layout){setLayout(false);return;}
    if(active.current){finish(active.current,{cancel:true});return;}
    if(picking){pick(false);return;}
    if(editing){setEditing(false);return;}
    if(!portrait&&!drafts.cv&&!drafts.lettre&&!Object.values(form).some(v=>typeof v==='string'?v.trim():!!v&&typeof v==='object')){quit();return;}
    Alert.alert(tr('Quitter la candidature ?'),tr('Les champs et les deux brouillons seront effacés de cet écran. Les copies enregistrées et les PDF resteront disponibles.'),[
      {text:tr('Rester'),style:'cancel'},{text:tr('Quitter'),style:'destructive',onPress:quit}
    ]);
  }
  function open(target,value){
    top();
    if(value)setDrafts(old=>saveDraft(old,target,{
      origin:target,context:applicationContext(target,form),...value
    }));
    setMode(target);setEditing(true);
  }
  function replace(target,action){
    const previous=drafts[target];
    if(!previous)return action();
    const extra=target==='cv'&&previous.letter&&drafts.lettre&&drafts.lettre.original!==previous.letter
      ?tr(' La lettre jointe à ce CV sera aussi remplacée. Ta lettre déjà ouverte restera disponible.'):'';
    Alert.alert(target==='cv'?tr('Remplacer ton CV ?'):tr('Remplacer ta lettre ?'),
      tr('Le nouvel aperçu remplacera ton brouillon et ses corrections uniquement si la préparation réussit.')+extra,[
        {text:tr('Conserver'),style:'cancel'},{text:tr('Remplacer'),onPress:action}
      ]);
  }
  function openLetter(){
    const letter=drafts.cv.letter;
    if(drafts.lettre?.original===letter){open('lettre');return;}
    replace('lettre',()=>open('lettre',{text:letter,origin:'cv',context:drafts.cv.context,notes:drafts.cv.notes}));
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
  function share(){
    if(changed){
      Alert.alert(tr('Vérifier la candidature'),mismatch,[
        {text:tr('Relire'),style:'cancel'},{text:tr('Partager cet aperçu'),onPress:exportPDF}
      ]);
    }else return exportPDF();
  }
  async function exportPDF(){
    if(exporting.current||!ready)return;
    top();
    if(!preview.text.trim()){setMessage(tr('Ton document est vide.'));return;}
    exporting.current=true;setPrinting(true);
    try{
      const html=documentHTML(preview.text,mode,template,false,options);
      if(!await Sharing.isAvailableAsync()){await Print.printAsync({html});return;}
      const {uri}=await Print.printToFileAsync({html,width:595,height:842});
      await shareExport(uri,cv);
    }catch{setMessage(tr('Export interrompu. Ton texte reste disponible ici.'));}
    finally{exporting.current=false;setPrinting(false);}
  }
  const storageKey='teranga.document.v1.'+mode;
  const [saved,setSaved]=useState({});
  useEffect(()=>{
    let live=true;
    Coffre.multiGet(['teranga.document.v1.cv','teranga.document.v1.lettre']).then(rows=>{
      if(live)setSaved(Object.fromEntries(rows.map(([key,value])=>[key,value])));
    }).catch(()=>{if(live)Alert.alert(tr('Lecture des copies impossible'));});
    return ()=>{live=false;};
  },[]);
  function persist(remove=false){
    const value=remove?null:storedDraft({text:preview.text,style:template,tone});
    if(!remove&&!value)return Alert.alert(tr('Vérifie la longueur du texte'),tr('Entre 1 et 100 000 caractères.'));
    Alert.alert(remove?tr('Effacer la copie enregistrée ?'):tr('Enregistrer sur cet appareil ?'),
      remove?tr('Le document ouvert restera affiché.'):tr('Le texte, le modèle et la couleur seront chiffrés dans l’application. Toute copie précédente de ce document sera remplacée. La photo et les pièces jointes sont exclues.'),[
      {text:tr('Annuler'),style:'cancel'},
      {text:remove?tr('Effacer'):tr('Enregistrer'),style:remove?'destructive':'default',onPress:async()=>{
        try{
          const raw=remove?null:JSON.stringify(value);
          if(remove)await Coffre.removeItem(storageKey);
          else await Coffre.setItem(storageKey,raw);
          setSaved(old=>({...old,[storageKey]:raw}));
          Alert.alert(remove?tr('Copie effacée'):tr('Copie enregistrée'));
        }catch{Alert.alert(tr('Stockage indisponible'));}
      }}
    ]);
  }
  function restore(){
    let value;
    try{value=storedDraft(JSON.parse(saved[storageKey]));}catch{}
    if(!value)return Alert.alert(tr('Copie illisible'));
    replace(mode,()=>{
      setStyles(old=>({...old,[mode]:value.style}));
      setColors(old=>({...old,[mode]:value.tone}));
      if(cv)setPortrait(null);
      open(mode,{text:value.text,notes:tr('Copie locale · Le formulaire est indépendant. Vérifie ton identité avant le partage.')});
    });
  }
  function models(){
    return <View style={{gap:8}}>
      <Text style={{color:accent,fontWeight:'800'}}>{tr('Modèle du PDF')}</Text>
      {!layout&&<Text style={help}>{templates[template].label} · {Object.keys(templates).length} {tr('modèles · Fais défiler pour choisir')}</Text>}
      <ScrollView horizontal keyboardShouldPersistTaps="handled" style={{flexGrow:0}} contentContainerStyle={{gap:8}}>
        {Object.entries(templates).sort(([a],[b])=>{
          const order={teranga:0,compact:1,classique:2};
          return (order[a]??3)-(order[b]??3);
        }).map(([key,{color:base,label,description}])=>{
          const color=tones[tone]||base;
          const selected=key===template;
          return <Pressable key={key} accessibilityRole="radio" accessibilityState={{checked:selected}}
            accessibilityLabel={label} accessibilityHint={tr(description)} disabled={printing}
            onPress={()=>setStyles(old=>({...old,[mode]:key}))}
            style={{padding:7,minWidth:92,alignItems:'center',gap:5,backgroundColor:card,borderRadius:14,
              borderWidth:2,borderColor:selected?accent:line}}>
            {!layout&&<View accessible={false} style={{width:50,height:62,backgroundColor:'white',padding:6,gap:3,borderRadius:3}}>
              {key==='ocean'&&<View style={{height:3,backgroundColor:color}}/>}
              <View style={{width:24,height:5,backgroundColor:color,alignSelf:key==='classique'?'center':'flex-start'}}/>
              <View style={{height:1,backgroundColor:key==='teranga'&&!tone?'#ba8429':color}}/>
              {[0,1].map(n=><View key={n} style={{gap:key==='compact'?1:2,borderLeftWidth:key==='argile'?2:0,borderColor:color,paddingLeft:key==='argile'?3:0}}>
                <View style={{width:17,height:3,backgroundColor:color}}/>
                <View style={{height:2,backgroundColor:'#92999d'}}/>
                <View style={{height:2,width:27,backgroundColor:'#92999d'}}/>
                {key==='compact'&&<View style={{height:2,backgroundColor:'#92999d'}}/>}
              </View>)}
            </View>}
            <Text style={{color:selected?accent:ink,fontWeight:'700',minHeight:layout?30:18}}>{selected?'✓ ':''}{label}</Text>
          </Pressable>;
        })}
      </ScrollView>
      {!layout&&<>
        <Text style={help}>{tone?tr('Couleur des titres · ')+tr(tone):tr(templates[template].description)}</Text>
        <ScrollView horizontal keyboardShouldPersistTaps="handled" contentContainerStyle={{gap:6}}>
          {['',...Object.keys(tones)].map(id=><Pressable key={id||'auto'} disabled={printing}
            accessibilityRole="radio" accessibilityLabel={id?tr('Titres · ')+tr(id):tr('Couleur du modèle')}
            accessibilityState={{checked:tone===id}} onPress={()=>setColors(old=>({...old,[mode]:id}))}
            style={{minWidth:46,minHeight:46,alignItems:'center',justifyContent:'center',paddingHorizontal:6,
              borderWidth:2,borderRadius:24,borderColor:tone===id?accent:line,backgroundColor:card}}>
            {id?<View style={{width:28,height:28,borderRadius:14,backgroundColor:tones[id],alignItems:'center',justifyContent:'center'}}>
              <Text style={{color:'white'}}>{id===tone?'✓':''}</Text></View>:<Text style={help}>{tr('Auto')}</Text>}
          </Pressable>)}
        </ScrollView>
        {cv&&<>
          <View style={{flexDirection:'row',flexWrap:'wrap',alignItems:'center',gap:6}}>
            {!!portrait&&<Image accessibilityLabel={tr('Portrait du CV')} source={{uri:'data:image/jpeg;base64,'+portrait}} style={{width:50,height:50,borderRadius:25}}/>}
            {button(portrait?tr('Changer la photo'):tr('Ajouter une photo au CV'),choosePortrait)}
            {!!portrait&&button(tr('Retirer la photo'),()=>setPortrait(null))}
          </View>
          <Text style={help}>{tr('Photo facultative, réservée au CV. Elle ne sera pas envoyée à l’IA.')}</Text>
        </>}
      </>}
    </View>;
  }
  if(!ready)return <View style={{flex:1,justifyContent:'center',padding:16,gap:12,backgroundColor:paper}}>
    {readError?<>
      <Text accessibilityRole="alert" style={{color:error}}>{tr('Lecture du brouillon impossible. Il reste sur ce téléphone sans être remplacé.')}</Text>
      {button(tr('Réessayer la lecture'),()=>{setReadError(false);setReadAttempt(n=>n+1);})}
      {readError==='illisible'&&button(tr('Effacer le brouillon illisible'),()=>Alert.alert(
        tr('Effacer le brouillon illisible ?'),tr('Les champs, le CV et la lettre en cours seront perdus. Les copies enregistrées et les PDF resteront disponibles.'),[
          {text:tr('Annuler'),style:'cancel'},
          {text:tr('Effacer'),style:'destructive',onPress:async()=>{
            setReadError(false);
            try{await Coffre.removeItem(draftKey);setReady(true);}
            catch{setReadError('illisible');Alert.alert(tr('Brouillon non effacé'));}
          }}
        ]))}
      {button(tr('Retour'),close)}
    </>:<ActivityIndicator color={accent}/>}
  </View>;
  const sample=layout==='example';
  const example=sample?draft(mode,{nom:'Awa Exemple',contact:'Dakar',poste:'Conseillère de vente',
    parcours:'Stage en boutique · Accueil des clients et gestion des retours.',formation:'BTS Commerce',
    competences:'Vente et suivi des commandes',langues:'Français et wolof',entreprise:'Boutique Exemple',
    corps:'Lors de mon stage en boutique, j’ai accompagné les clients du choix des produits au suivi de leurs commandes. Je souhaite mettre cette expérience au service de votre équipe.'}):'';
  if(layout)return <View style={{flex:1,backgroundColor:paper,padding:12,gap:10}}>
    {button(sample?tr('Retour au formulaire'):tr('Retour au texte'),back)}
    {models()}
    <WebView key={template} style={{flex:1}} source={{html:documentHTML(sample?example:preview.text,mode,template,true,sample?{tone}:options)}}
      javaScriptEnabled={false} domStorageEnabled={false} allowFileAccess={false} incognito
      originWhitelist={['*']} onShouldStartLoadWithRequest={r=>r.url==='about:blank'||r.url.startsWith('data:text/html')}
      dataDetectorTypes="none" onOpenWindow={()=>{}}/>
    <Text style={help}>{tr('Aperçu continu. Les sauts de page apparaissent dans le PDF.')}</Text>
    {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
    {sample?button(tr('Choisir ')+templates[template].label,back,true):button(printing?tr('Préparation…'):tr('Partager ou enregistrer le PDF'),share,true)}
  </View>;
  return <View style={{flex:1,backgroundColor:paper}}>
    <View style={{alignItems:'flex-start',paddingHorizontal:16}}>{button(tr('Retour'),back)}</View>
    <ScrollView ref={scroll} automaticallyAdjustKeyboardInsets keyboardDismissMode="on-drag" keyboardShouldPersistTaps="handled" contentContainerStyle={{padding:16,gap:14}}>
      <Text style={{color:accent,fontWeight:'800',letterSpacing:2}}>{tr('TERANGA AI · EMPLOI')}</Text>
      <Text accessibilityRole="header" style={{fontWeight:'800',fontSize:28,color:ink}}>{cv?tr('Mon CV'):tr('Lettre de motivation')}</Text>
      {!!message&&<Text accessibilityRole="alert" style={{color:error}}>{message}</Text>}
      {unsaved&&<Text accessibilityRole="alert" style={{color:error}}>{tr('Ton brouillon n’a pas pu être gardé sur ce téléphone. Partage ton PDF avant de fermer l’application.')}</Text>}
      {picking?<MediaTools mode="file" close={()=>pick(false)} attach={fichier=>{setForm(old=>({...old,fichier}));pick(false);}}
        fileNotice={tr('2 Mo maximum. Ton CV sera transmis à Claude uniquement si tu choisis la rédaction du CV avec IA.')}/>:job?<><ActivityIndicator color={accent}/><Text style={text}>{tr('Teranga prépare ton brouillon…')}</Text>
        {button(tr('Annuler'),()=>finish(job,{cancel:true}))}
        <Session script={job.script} receive={data=>finish(job,data)} fail={code=>finish(job,{error:code})}/></>:editing&&preview?<><Text style={text}>{tr('Aperçu modifiable · Relis ton document avant de le partager.')}</Text>
        {!!changed&&<Text accessibilityRole="alert" style={{color:accent}}>{mismatch}</Text>}
        {!!preview.notes&&<Text style={{color:accent}}>{tr('À vérifier avant l’envoi (hors PDF)')}{'\n'}{preview.notes}</Text>}
        {cv&&!!preview.letter&&button(tr('Ouvrir la lettre jointe au CV'),openLetter)}
        {models()}
        {button(tr('Voir la mise en page'),()=>{
          top();
          if(preview.text.trim())setLayout(true);
          else setMessage(tr('Ton document est vide.'));
        })}
        <TextInput key={mode} testID="candidature-apercu" accessibilityLabel={tr('Texte du document')} multiline scrollEnabled={false} editable={!printing} value={preview.text}
          onChangeText={value=>setDrafts(old=>({...old,[mode]:{...old[mode],text:value}}))}
          style={[input,{minHeight:260,textAlignVertical:'top',lineHeight:24}]}/>
        {button(printing?tr('Préparation…'):tr('Partager ou enregistrer le PDF'),share,true)}
        {button(tr('Enregistrer une copie sur ce téléphone'),()=>persist())}
        {!cv&&!!drafts.cv&&button(tr('Reprendre mon CV'),()=>open('cv'))}
        {cv&&!!drafts.lettre&&drafts.lettre.original!==preview.letter&&button(tr('Reprendre ma lettre'),()=>open('lettre'))}
        {button(tr('Revenir au formulaire'),back)}
        <Text style={help}>{tr('En quittant la candidature, seule la copie enregistrée volontairement est conservée.')}</Text></>:<>
        <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>
          {button(tr('CV'),()=>{top();setMode('cv');},cv)}
          {button(tr('Lettre de motivation'),()=>{top();setMode('lettre');},!cv)}
        </View>
        {saved[storageKey]!=null&&<>
          {button(cv?tr('Ouvrir le CV enregistré'):tr('Ouvrir la lettre enregistrée'),restore)}
          {button(tr('Effacer la copie enregistrée'),()=>persist(true))}
        </>}
        {!!preview&&button(cv?tr('Reprendre mon CV'):tr('Reprendre ma lettre'),()=>open(mode),true)}
        {!cv&&!preview&&!!drafts.cv?.letter&&button(tr('Ouvrir la lettre jointe au CV'),openLetter)}
        {models()}
        {button(tr('Voir un exemple fictif'),()=>{top();setLayout('example');})}
        <Text style={help}>{tr('Le CV et la lettre partagent tes informations. Leurs modèles et corrections restent indépendants. Le brouillon est enregistré automatiquement et chiffré sur cet appareil, sans photo ni fichier joint. Quitter la candidature efface ce brouillon.')}</Text>
        {field('nom',tr('Prénom et nom'),80)}
        {field('contact',tr('Coordonnées (facultatif)'),250,tr('Ville, téléphone, e-mail'))}
        {field('poste',tr('Poste visé'),120,tr('Ex. conseiller de vente'))}
        {!cv&&field('entreprise',tr('Entreprise ou destinataire (facultatif)'),120,tr('Ex. Service recrutement, Société Exemple'))}
        {field('offre',tr('Offre d’emploi (facultatif)'),6000,cv?tr('Avec une annonce, l’IA peut aussi préparer ta lettre.'):tr('Laisse vide pour une candidature spontanée.'),true)}
        {cv?<>
          {form.fichier?<View style={{gap:8,padding:12,borderRadius:14,backgroundColor:card}}>
            <Text style={text}>{tr('CV joint ·')} {form.fichier.nom}</Text>
            <Text style={help}>{tr('Seule la rédaction du CV avec IA lit ce fichier. Il reste sur ton téléphone jusqu’à cet envoi.')}</Text>
            {button(tr('Retirer le fichier'),()=>{setMessage('');setForm(old=>({...old,fichier:null}));})}
          </View>:button(tr('Joindre un CV pour l’IA · PDF, DOCX ou photo'),()=>{top();pick(true);})}
          {onlyFile&&<Text style={help}>{tr('Pour utiliser ton fichier, choisis « Rédiger avec mon CV joint » plus bas. Pour rester hors ligne, saisis une expérience ou complète une rubrique.')}</Text>}
          {field('parcours',tr('Ton parcours'),6000,tr('Expériences, stages, missions et dates'),true)}
          {button(expanded?tr('Masquer les rubriques'):tr('Formation, compétences et langues'),()=>setExpanded(!expanded))}
          {expanded&&<>
            {field('formation',tr('Formation'),2000,tr('Diplômes, écoles et dates'),true)}
            {field('competences',tr('Compétences'),1500,tr('Outils et savoir-faire'),true)}
            {field('langues',tr('Langues'),500,tr('Langues et niveaux'))}
          </>}

        </>:<>
          <Text style={{color:accent,fontWeight:'800'}}>{tr('Écrire sans IA')}</Text>
          <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>
            {button(tr('Texte libre'),()=>{setMessage('');setForm(old=>({...old,guide:false}));},!form.guide)}
            {button(tr('Lettre guidée'),()=>{setMessage('');setForm(old=>({...old,guide:true}));},form.guide)}
          </View>
          {form.guide?<><Text style={help}>{tr('Écris tes réponses en phrases complètes. Teranga ajoute la date, l’objet, les salutations, la demande d’entretien et la signature.')}</Text>
            {field('motivation',tr('Pourquoi ce poste ?'),1600,tr('Ce qui m’attire dans votre entreprise, c’est…'),true)}
            {field('exemple',tr('Un exemple concret'),2000,tr('Pendant mon stage, j’ai…'),true)}
            {field('disponibilite',tr('Disponibilité (facultatif)'),400,tr('Je peux commencer dès le…'))}
          </>:field('corps',tr('Texte de ta lettre sans IA'),6000,tr('Explique ta motivation et tes compétences. La date, les salutations et la signature sont ajoutées.'),true)}
          <Text style={help}>{tr('Le texte libre et les réponses guidées restent sur ton téléphone. La rédaction avec IA utilise le parcours ci-dessous.')}</Text>
        </>}
        {!onlyFile&&button(cv&&form.fichier?tr('Prévisualiser ma saisie sans le fichier (sans IA)'):tr('Prévisualiser sans IA'),()=>start(false),true)}
        <Text style={{color:accent,fontWeight:'800'}}>{tr('Rédaction avec l’IA')}</Text>
        {!cv&&<>
            {field('parcours',tr('Ton parcours pour l’IA'),6000,tr('Décris tes expériences et tes compétences.'),true)}
            {field('precision',tr('Points à mettre en avant (facultatif)'),1000,tr('Pourquoi cette entreprise ? Quel résultat concret veux-tu souligner ?'),true)}
          </>}
        <Text style={help}>{tr('Teranga transmet à Claude le poste, l’offre et ton parcours')}{cv?tr(' avec les rubriques du CV')+(form.fichier?tr(' et le fichier joint, y compris les coordonnées qu’il contient'):''):tr(', tes points à mettre en avant et l’entreprise, sans la pièce jointe du CV')}{tr('. Les champs nom et coordonnées restent sur ton téléphone. Évite les informations sensibles.')}</Text>
        {button(cv&&form.fichier?tr('Rédiger avec mon CV joint'):tr('Rédiger avec l’IA'),()=>start(true),onlyFile)}
      </>}
    </ScrollView>
  </View>;
}
