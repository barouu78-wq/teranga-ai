import Recovery from './Recovery';
import React, {useEffect, useRef, useState} from 'react';
import {Image as ExpoImage} from 'expo-image';
import {AccessibilityInfo, Animated, Alert, Image, Keyboard, FlatList, Linking, Modal, Pressable, ScrollView, Share, StatusBar, StyleSheet, Text, TextInput, View} from 'react-native';
import {SafeAreaProvider, SafeAreaView} from 'react-native-safe-area-context';
import Ionicons from '@expo/vector-icons/Ionicons';
import AsyncStorage from '@react-native-async-storage/async-storage';
const {thumbnail}=require('./photoCache');
const {scrollToTop,tabMotion}=require('./navigation');

const {catalogue,items,findItems,toggle,restore,mapUrl} = require('./guide');

const {ReducedMotion,Theme,themed,day,night}=require('./theme');
const {readTheme}=require('./palette');
const profileIcons={Voyageur:'airplane-outline',Résident:'home-outline',Diaspora:'globe-outline',Commerçant:'storefront-outline'};
const categoryIcons=['location-outline','map-outline','restaurant-outline','chatbox-ellipses-outline'];
const serviceIcons=['map','partly-sunny','bus','documents','globe','briefcase','document-text','school','rocket','storefront','medkit','pencil','people','business'];
const tabs=['Accueil','Explorer','Carnet','Services'];
const icons=['home-outline','compass-outline','bookmark-outline','grid-outline'];
const categories=Object.keys(catalogue);
const {profiles,preferences,inRegion,around}=require('./explorer');
import PracticalScreen from './PracticalScreen';
import DeviceTools from './DeviceTools';
const {previous}=require('./practical');
import TripScreen from './TripScreen';
const {service}=require('./trip');
import DirectoryScreen from './DirectoryScreen';
import Documents,{cleanExports} from './Documents.jsx';
import * as Coffre from './coffre';
import Online from './Online';
import Gallery from './Gallery';
import Discussion from './Discussion';
import {useConnection} from './Session';
const selectionKey='teranga.preferences.v1';
const services=[
  ['Itinéraire','/trip-planner'],['Météo du Sénégal','/meteo-dakar'],['Transports','/transport-senegal'],
  ['Démarches','/demarches-senegal'],['Diaspora','/diaspora-senegalaise'],['Emploi','/emploi-senegal'],
  ['Créer un CV','/cv'],['Formation','/formation-senegal'],['Opportunités','/opportunities'],
  ['Entreprendre','/entreprendre-senegal'],['Urgences','/urgences'],['Lettre de motivation','/lettre-de-motivation'],
  ['Annuaire des partenaires','/partners'],['Pour les entreprises','/pour-les-entreprises']
];
const {updateSession,archiveKey,archive,readArchive}=require('./archive');
const {tr,setLanguage}=require('./langue');
const storageKey='teranga.carnet.v1';
const open=url=>Linking.openURL(url).catch(()=>Alert.alert(tr('Lien indisponible'),tr('Vérifie ta connexion et réessaie.')));
const icon=(name,color=day.accent,size=22)=><Ionicons name={name} size={size} color={color} accessible={false}/>;

function Button({label,action,symbol='arrow-forward',dark=false,leading}){
  const {s,accent,onPrimary}=useTheme();
  return <Pressable accessibilityRole="button" onPress={action} style={({pressed})=>[s.button,dark&&s.dark,pressed&&s.pressed]}>
    {leading&&<View style={s.tile}>{icon(leading,accent,20)}</View>}
    <Text style={[s.action,dark&&s.selected]}>{tr(label)}</Text>{icon(symbol,dark?onPrimary:accent,20)}
  </Pressable>;
}
function Choices({options,value,select,grid=false}){
  const {s,accent,onPrimary}=useTheme();
  return <View style={s.wrap}>{options.map(option=>
    <Pressable key={option} accessibilityRole="button" accessibilityState={{selected:option===value}}
      onPress={()=>select(option)} style={[s.chip,grid&&s.grid,value===option&&s.dark]}>
      {grid&&icon(profileIcons[option],value===option?onPrimary:accent,17)}
      <Text style={[s.small,value===option&&s.selected]}>{tr(option)}</Text>
    </Pressable>)}</View>;
}
function Card({item,show,saved,save,refresh}){
  const {s,accent,soft}=useTheme();
  const [photo,setPhoto]=useState(null);
  const place=item.latitude!=null;
  useEffect(()=>{
    if(!place)return;
    let live=true;
    AsyncStorage.getItem('teranga.gallery.v1.'+item.key)
      .then(raw=>live?thumbnail(raw,item.key,url=>ExpoImage.getCachePathAsync(url)):null)
      .then(value=>{if(live)setPhoto(value);}).catch(()=>{if(live)setPhoto(null);});
    return ()=>{live=false;};
  },[place,item.key,refresh]);
  return <View style={s.card}>
    <Pressable accessibilityRole="button" accessibilityLabel={item.title+', '+tr(item.label)}
      onPress={()=>show(item)} style={({pressed})=>[s.cardMain,pressed&&s.pressed]}>
      {place&&<View style={[s.thumb,{backgroundColor:soft}]}>
        {photo?<ExpoImage source={{uri:photo.uri}} style={{width:68,height:82}} contentFit="cover"
          recyclingKey={item.key} onError={()=>setPhoto(null)}/>:icon('location-outline',accent,28)}
      </View>}
      <View style={s.grow}>
        <Text style={s.tag}>{tr(item.label).toUpperCase()}</Text>
        <Text style={s.name}>{item.title}</Text>
        <Text style={s.description} numberOfLines={3}>{item.text}</Text>
        {!!photo?.credit&&<Text style={s.credit}>{photo.credit}</Text>}
      </View>
    </Pressable>
    <Pressable accessibilityRole="button" accessibilityState={{selected:saved}}
      accessibilityLabel={(saved?tr('Retirer du carnet · '):tr('Ajouter au carnet · '))+item.title}
      onPress={()=>save(item.key)} style={({pressed})=>[s.bookmark,saved&&{backgroundColor:soft},pressed&&s.pressed]}>
      {icon(saved?'bookmark':'bookmark-outline',accent,21)}
    </Pressable>
  </View>;
}
function Detail({profile,item,close,saved,save,show,lang,trail}){
  const {s}=useTheme();
  const [page,setPage]=useState(null);
  const reduced=React.useContext(ReducedMotion);
  const [gallery,setGallery]=useState(false);
  const closePage=()=>setPage(null);
  const local=around(item,trail);
  const nearby=catalogue.Lieux.filter(p=>p.label===item.title);
  return <Modal visible animationType={reduced?'none':'slide'} onRequestClose={page?closePage:close}>
    <SafeAreaView style={s.page}>
      {page&&(page.question?<Discussion initial={page.question} submit={page.submit} tool={page.tool} profile={profile} lang={lang} close={closePage}/>:<Online url={page} close={closePage}/>)}
      <ScrollView style={page?{display:'none'}:undefined} contentContainerStyle={s.space}>
        <Button label={tr('Retour')} action={close} symbol="arrow-back"/>
        <View style={s.detailHead}>
        <Text style={s.tag}>{tr(item.label).toUpperCase()}</Text>
        <Text accessibilityRole="header" style={s.title}>{item.title}</Text>
        <Text selectable style={s.body}>{item.text}</Text>
        </View>
        <Button dark label={saved?tr('Retirer du carnet'):tr('Garder dans mon carnet')} symbol={saved?'bookmark':'bookmark-outline'} action={save}/>
        <Button label={tr('Demander à Teranga')} symbol="chatbubble-outline" action={()=>setPage({question:tr('Parle-moi de ')+item.title})}/>
        {item.latitude!=null && <View style={s.split}>
          <View style={s.grow}><Button label={gallery?tr('Masquer'):tr('Photos')} symbol="images-outline" action={()=>setGallery(!gallery)}/></View>
          <View style={s.grow}><Button label={tr('Carte')} symbol="map-outline" action={()=>open(mapUrl(item))}/></View>
        </View>}
        {gallery&&<>
          <Gallery item={item} lang={lang}/>
          <Button label={tr('Galerie du site')} symbol="images-outline" action={()=>setPage('https://teranga-ai.fr/lieux/'+item.key+'#gallery')}/>
        </>}
        {!!item.access&&<View><Text style={s.name}>{tr('Comment y aller ?')}</Text><Text selectable style={s.body}>{item.access}</Text></View>}
        {item.history && <Text selectable style={s.body}>{item.history}</Text>}
        {item.en && <Text style={s.body}>{item.en}</Text>}
        {[[item.see,tr('À découvrir')],[item.foods,tr('À goûter')],[item.where,tr('Où le trouver')]].map(([value,label])=>
          value ? <View key={label}><Text style={s.name}>{label}</Text><Text style={s.body}>{value.replace(/;\s*/g,' · ')}</Text></View>:null)}
        {local.length>0&&<>
          <Text style={s.section}>{tr('Dans les environs')}</Text>
          <Text style={s.description}>{tr('Distances approximatives à vol d’oiseau depuis')} {item.title}.</Text>
          {local.map(({item:place,distance})=><Button key={place.key}
            label={place.title+' · '+(distance<1?'< 1':Math.round(distance))+' km'} action={()=>show(place)}/>)}
        </>}
        {item.label==='Région' && nearby.map(p=><Button key={p.key} label={p.title} action={()=>show(p)}/>)}
      </ScrollView>
    </SafeAreaView>
  </Modal>;
}
function Teranga({isNight,toggleTheme}){
  const {s,accent,muted,gold,onGold}=useTheme();
  const [sessions,setSessions]=useState({});
  const [prepare,connection]=useConnection();
  function ask(){
    if(!draft.trim())return;
    Keyboard.dismiss();
    setPage({question:draft.trim(),submit:true,home:true});
  }
  const [choosing,setChoosing]=useState(false);
  const [tab,setTab]=useState(0);
  const reduced=React.useContext(ReducedMotion);
  const [progress]=useState(()=>new Animated.Value(1));
  const lastTab=useRef(tab);
  React.useLayoutEffect(()=>{
    const motion=tabMotion(reduced);
    const changed=lastTab.current!==tab;
    lastTab.current=tab;
    if(!changed||!motion){progress.setValue(1);return;}
    progress.setValue(0);
    const animation=Animated.timing(progress,motion);
    animation.start();
    return ()=>animation.stop();
  },[tab,reduced,progress]);
  const [profile,setProfile]=useState('Voyageur');
  const [lang,setLang]=useState('FR');
  const [page,setPage]=useState(null);
  const documentBack=useRef(null),tripBack=useRef(null);
  const [region,setRegion]=useState('Toutes');
  const [filters,setFilters]=useState(false);
  const choices=useRef({profile,lang});
  const queue=useRef(Promise.resolve());
  function choose(update){
    const value={...choices.current,...update};
    choices.current=value;
    setProfile(value.profile);
    setLang(value.lang);
    queue.current=queue.current.then(()=>AsyncStorage.setItem(selectionKey,JSON.stringify(value)))
      .catch(()=>Alert.alert(tr('Préférences non sauvegardées'),tr('Tes choix restent actifs pour cette session.')));
  }
  const [category,setCategory]=useState('Lieux');
  const [search,setSearch]=useState('');
  const [stack,setStack]=useState([]);
  const [ids,setIds]=useState([]);
  const latestIds=useRef([]);
  const [refreshed,refresh]=useState({});
  const [ready,setReady]=useState(false);
  const [warning,setWarning]=useState('');
  const list=useRef(null);
  const current=stack[stack.length-1];
  const saved=ids.map(id=>items.find(x=>x.key===id)).filter(Boolean);
  const language=lang.toLowerCase();
  setLanguage(language);
  const slot=archiveKey(profile,language);
  const {draft='',last=null}=sessions[slot]||{};
  function setDraft(draft){setSessions(old=>updateSession(old,slot,{draft}));}
  function remember(last){setSessions(old=>updateSession(old,slot,{last}));}
  const [copy,setCopy]=useState(null);
  const [revision,reloadCopy]=useState(0);
  const [initialized,setInitialized]=useState(false);
  useEffect(()=>{
    cleanExports();
    Coffre.migrate().catch(()=>Alert.alert(tr('Protection des données incomplète'),tr('Certaines anciennes données n’ont pas pu être chiffrées. Relance l’application pour réessayer.')));
  },[]);
  function erasePersonal(){
    Coffre.confirmErase(()=>{
      setSessions({});setCopy(null);reloadCopy(n=>n+1);
      latestIds.current=[];setIds([]);setWarning('');setReady(true);
      setSearch('');
      cleanExports(true);
    });
  }
  useEffect(()=>{
    let live=true;
    setCopy(null);
    Coffre.getItem(slot).then(raw=>{
      if(!live)return;
      const messages=readArchive(raw,profile,language);
      setCopy(messages.length?{slot,messages}:null);
    }).catch(()=>{if(live)Alert.alert(tr('Lecture de la discussion impossible.'));});
    return ()=>{live=false;};
  },[slot,profile,language,revision]);
  function saveCopy(history){
    Alert.alert(tr('Garder une copie dans le carnet ?'),
      tr('Les 20 derniers échanges remplaceront la copie de ce profil dans cette langue. Le texte sera chiffré sur cet appareil, sans pièces jointes. Les profils ne sont pas protégés par mot de passe.'),[
        {text:tr('Annuler'),style:'cancel'},
        {text:tr('Enregistrer'),onPress:async()=>{
          try{
            const raw=archive(history,profile,language);
            await Coffre.setItem(slot,raw);
            reloadCopy(n=>n+1);
            Alert.alert(tr('Copie enregistrée dans le carnet.'));
          }catch{Alert.alert(tr('Enregistrement impossible. Vérifie la taille de la discussion et l’espace disponible.'));}
        }}
      ]);
  }
  function removeCopy(){
    Alert.alert(tr('Supprimer la copie du carnet ?'), tr('La discussion en cours reste ouverte pour cette session.'),[
      {text:tr('Annuler'),style:'cancel'},
      {text:tr('Supprimer'),style:'destructive',onPress:async()=>{
        try{
          await Coffre.removeItem(slot);
          setCopy(old=>old?.slot===slot?null:old);
          reloadCopy(n=>n+1);
        }
        catch{Alert.alert(tr('Suppression impossible.'));}
      }}
    ]);
  }
  const recent=previous(last,profile,language);
  useEffect(()=>{
    let active=true;
    const initial=choices.current;
    AsyncStorage.getItem(selectionKey).then(raw=>{
      if(!active||choices.current!==initial)return;
      const value=preferences(raw);
      choices.current=value;
      setProfile(value.profile);
      setLang(value.lang);
    }).catch(()=>{}).finally(()=>{if(active)setInitialized(true);});
    Coffre.getItem(storageKey).then(value=>{
      if(active){latestIds.current=restore(value);setIds(latestIds.current);setReady(true);}
    }).catch(()=>{if(active)setWarning(tr('Lecture du carnet impossible. Relance l’application.'));});
    return ()=>{active=false;};
  },[]);
  function save(key){
    if(!ready){Alert.alert(tr('Carnet indisponible'),warning||tr('Chargement en cours'));return;}
    const next=toggle(latestIds.current,key);
    latestIds.current=next;
    setIds(next);
    Coffre.setItem(storageKey,JSON.stringify(next))
      .then(()=>setWarning('')).catch(()=>{
        setWarning(tr('Les dernières modifications restent en mémoire uniquement.'));
        Alert.alert(tr('Sauvegarde impossible'),tr('Le carnet a changé pour cette session seulement.'));
      });
  }
  function show(item){setStack(old=>[...old,item]);}
  function navigate(i){
    Keyboard.dismiss();
    if(i!==tab)setTab(i);
    else scrollToTop(list.current,reduced);
  }
  const pool=category==='Lieux'?inRegion(catalogue.Lieux,region):catalogue[category];
  const visible=tab===1?findItems(pool,search):tab===2?saved:[];
  const row=item=><Card key={item.key} item={item} saved={ids.includes(item.key)} show={show} save={save} refresh={refreshed[item.key]}/>;
  if(!initialized)return <SafeAreaView style={s.page}><Text style={s.intro}>{tr('Ouverture de Teranga…')}</Text></SafeAreaView>;
  return <SafeAreaView style={s.page}>
    <StatusBar barStyle={isNight?'light-content':'dark-content'}/>
    <View style={s.brand}>
      <View style={s.identity}>
        <Image source={require('./baobab.png')} style={{width:36,height:36}} accessible={false}/>
        <Text style={s.logo}>Teranga <Text style={{color:accent}}>AI</Text></Text>
      </View>
      <View style={s.controls}>
        <View style={{alignItems:'center',gap:2}}>
        <Text style={s.hint}>{lang==='WO'?tr('Langue des réponses'):tr('Langue')}</Text>
        <View style={s.languages}>{['FR','EN','WO'].map(code=>
          <Pressable key={code} accessibilityRole="button" accessibilityState={{selected:lang===code}}
            accessibilityLabel={{FR:tr('Réponses en français'),EN:tr('Réponses en anglais'),WO:tr('Réponses en wolof')}[code]}
            onPress={()=>choose({lang:code})} style={[s.lang,lang===code&&{backgroundColor:gold}]}>
            <Text style={[s.small,lang===code&&{color:onGold}]}>{code}</Text>
          </Pressable>)}</View>
        </View>
        <Pressable accessibilityRole="button" accessibilityLabel={isNight?tr('Mode clair'):tr('Mode nuit')}
          style={s.mode} onPress={toggleTheme}>{icon(isNight?'sunny-outline':'moon-outline',accent,21)}</Pressable>
      </View>
    </View>
    <Animated.View style={{flex:1,opacity:progress.interpolate({inputRange:[0,1],outputRange:[0.72,1]}),
      transform:[{translateY:progress.interpolate({inputRange:[0,1],outputRange:[6,0]})}]}}>
    {tab===0 && <ScrollView ref={list} keyboardShouldPersistTaps="handled" keyboardDismissMode="on-drag" contentContainerStyle={s.space}>
      <View style={s.hero}>
        <Image accessible={false} style={{width:'100%',height:undefined,aspectRatio:828/330}} resizeMode="cover"
          source={isNight?require('./savane-mobile-nuit.webp'):require('./savane-mobile.webp')}/>
        <View style={s.flag}>{['#147f54','#ffca50','#db4b3b'].map(c=><View key={c} style={{flex:1,height:3,backgroundColor:c}}/>)}</View>
      </View>
      <View style={s.hello}>
        <Text accessibilityRole="header" style={s.greeting}>Salaam aleekum<Text style={{color:accent}}> !</Text></Text>
        <Text style={s.intro}>{tr('Que veux-tu savoir sur le Sénégal ?')}</Text>
      </View>
      <View style={s.ask}>
        <TextInput accessibilityLabel={tr('Question d’accueil')} placeholder={tr('Pose ta question…')} placeholderTextColor={muted}
          style={s.draft} multiline maxLength={1500} value={draft} onChangeText={setDraft} onFocus={prepare}/>
        <View style={s.tools}>
          <Pressable accessibilityRole="button" onPress={()=>setChoosing(!choosing)} accessibilityState={{expanded:choosing}}
            accessibilityLabel={tr('Profil ')+tr(profile)} style={s.profile}>
            {icon(profileIcons[profile],accent,18)}<Text style={s.small}>{tr(profile)}</Text>
            {icon(choosing?'chevron-up':'chevron-down',accent,15)}
          </Pressable>
          {['file','mic'].map(tool=><Pressable key={tool} accessibilityRole="button" style={s.mode}
            accessibilityLabel={tool==='mic'?tr('Dicter une question'):tr('Joindre un fichier')}
            onPress={()=>{Keyboard.dismiss();setPage({question:draft,tool,home:true});}}>
            {icon(tool==='mic'?'mic-outline':'attach-outline',accent,23)}
          </Pressable>)}
          <Pressable accessibilityRole="button" accessibilityLabel={draft.trim()?tr('Envoyer ma question'):tr('Poser une question')}
            style={s.send} onPress={draft.trim()?ask:()=>setPage({question:'',home:true})}>
            {icon('arrow-up',onGold,24)}
          </Pressable>
        </View>
      </View>
      {recent.length>0&&<Button label={tr('Reprendre la discussion')} symbol="chatbubbles-outline" action={()=>setPage({question:'',resume:true})}/>}
      {choosing&&<Choices options={Object.keys(profiles)} value={profile} grid select={profile=>{choose({profile});setChoosing(false);}}/>}
      <View style={s.group}>
        {[[tr('Créer mon CV'),'document-text-outline','/cv'],[tr('Écrire ma lettre de motivation'),'pencil-outline','/lettre-de-motivation'],[tr('Planifier mon voyage'),'calendar-outline','/trip-planner'],[tr('Aller à Gorée'),'boat-outline',null]].map(([label,symbol,path])=>
          <Pressable key={label} accessibilityRole="button" style={({pressed})=>[s.prompt,s.divider,pressed&&s.pressed]}
            onPress={()=>path?setPage(service(path)):show(catalogue.Lieux.find(x=>x.key==='goree'))}>
            {icon(symbol,accent,20)}<Text style={s.action}>{label}</Text>{icon('chevron-forward',muted,18)}
          </Pressable>)}
      </View>
      <Text style={s.tag}>{tr('POUR TOI')}</Text>
      <View style={s.group}>
        {profiles[profile].map((q,i)=><Pressable key={q} accessibilityRole="button"
          style={({pressed})=>[s.prompt,i>0&&s.divider,pressed&&s.pressed]} onPress={()=>setPage({question:tr(q)})}>
          <Text style={s.action}>{tr(q)}</Text>{icon('arrow-forward',accent,18)}
        </Pressable>)}
      </View>
      <Text style={s.section}>{tr('Explorer le Sénégal')}</Text>
      <View style={s.shortcuts}>{categories.map((name,i)=>
        <Pressable key={name} accessibilityRole="button" style={({pressed})=>[s.shortcut,pressed&&s.pressed]}
          onPress={()=>{setCategory(name);setSearch('');setRegion('Toutes');setFilters(false);navigate(1);}}>
          <View style={s.tile}>{icon(categoryIcons[i],accent,22)}</View><Text style={s.caption}>{tr(name)}</Text>
        </Pressable>)}</View>
      <Text style={s.section}>{tr('Escales à découvrir')}</Text>
      {['goree','saint-louis','saloum'].map(id=>row(catalogue.Lieux.find(x=>x.key===id)))}
      <Button label={tr('Explorer les 14 régions')} action={()=>{setCategory('Régions');setSearch('');navigate(1);}}/>
    </ScrollView>}
    {(tab===1||tab===2) && <FlatList key={tab} ref={list} data={visible} keyExtractor={item=>item.key}
      renderItem={({item})=>row(item)} contentContainerStyle={s.space} keyboardShouldPersistTaps="handled"
      keyboardDismissMode="on-drag" ListHeaderComponent={<View style={s.spaceHeader}>
        <Text accessibilityRole="header" style={s.title}>{tab===1?tr('Explorer'):tr('Mon carnet')}</Text>
        {tab===2&&copy?.slot===slot&&<>
          <Text style={s.description}>{tr('Discussion enregistrée ·')} {tr(profile)} · {lang}</Text>
          <Button label={tr('Relire et continuer')} symbol="chatbubbles-outline" action={()=>setPage({question:'',copy:copy.messages})}/>
          <Button label={tr('Supprimer la copie')} symbol="trash-outline" action={removeCopy}/>
        </>}
        {tab===1?<>
          <Text style={s.description}>{tr('Le guide reste disponible hors connexion.')}</Text>
          <Choices options={categories} value={category} select={v=>{setCategory(v);setFilters(false);setSearch('');}}/>
          {category==='Lieux'&&<>
            <Button label={region==='Toutes'?tr('Toutes les régions'):tr('Région · ')+region} symbol={filters?'chevron-up':'chevron-down'} action={()=>setFilters(!filters)}/>
            {filters&&<Choices options={['Toutes',...catalogue.Régions.map(x=>x.title)]} value={region}
              select={v=>{setRegion(v);setFilters(false);setSearch('');}}/>}
          </>}
          <TextInput autoCorrect={false} accessibilityLabel={tr('Rechercher dans la catégorie')} placeholder={tr('Rechercher dans cette catégorie')}
            placeholderTextColor={muted} value={search} style={s.input} onChangeText={setSearch} clearButtonMode="while-editing"/>
          {category==='Lieux'&&<DeviceTools key="near" show={show}/>}
          <Text style={s.tag}>{visible.length} / {pool.length} {tr('FICHES')}</Text>
        </>:<>
          <Text style={s.description}>{warning||tr('Tes favoris sont enregistrés sur cet appareil.')}</Text>
          <DeviceTools key="reminder"/>
          {saved.length>0&&<Button label={tr('Partager ma sélection')} symbol="share-outline" action={()=>
            Share.share({message:saved.map(x=>x.title+(x.latitude!=null?' — https://teranga-ai.fr/lieux/'+x.key:'')).join('\n')})
              .catch(()=>Alert.alert(tr('Partage indisponible')))}/>}
        </>}
      </View>}
      ListEmptyComponent={tab===1?<Button label={tr('Aucun résultat · Effacer la recherche')} action={()=>setSearch('')}/>:
        <Button label={tr('Explorer le guide pour ajouter une fiche')} action={()=>navigate(1)}/>}/>}
    {tab===3 && <ScrollView ref={list} contentContainerStyle={s.space}>
      <Text accessibilityRole="header" style={s.title}>{tr('Services')}</Text>
      <Text style={s.description}>{tr('Ces outils restent dans Teranga. Une connexion est nécessaire pour les services en ligne.')}</Text>
      <Text style={s.section}>{tr('Tous les services')}</Text>
      <Button leading="cash-outline" label={tr('Convertisseur EUR / FCFA')} action={()=>setPage({kind:'money'})}/>
      <Button leading="library-outline" label={tr('Tous les guides hors connexion')} action={()=>setPage({guide:'/guides'})}/>
      {services.map(([name,path],i)=><Button leading={serviceIcons[i]+'-outline'} key={path} symbol="chevron-forward" label={name} action={()=>setPage(service(path))}/>)}
      <Text style={s.section}>{tr('Confidentialité')}</Text>
      <Button leading="trash-outline" label={tr('Effacer mes données personnelles')} action={erasePersonal}/>
      {[[tr('Politique de confidentialité'),'shield-checkmark','/confidentialite'],[tr('Mentions légales'),'information-circle','/mentions-legales']].map(([label,symbol,path])=>
        <Button key={path} leading={symbol+'-outline'} symbol="chevron-forward" label={label} action={()=>setPage({url:'https://teranga-ai.fr'+path})}/>)}
      <Text style={s.section}>{tr('Version web intégrée')}</Text>
      <Text style={s.description}>{tr('Pour retrouver les options du site, ouvre une page en ligne. Les brouillons de l’application restent séparés.')}</Text>
      {[[tr('Accueil du site'),'/'],[tr('Planificateur complet'),'/trip-planner'],[tr('CV en ligne'),'/cv'],[tr('Lettre en ligne'),'/lettre-de-motivation'],[tr('Explorer en ligne'),'/explorer'],[tr('Opportunités en ligne'),'/opportunities']].map(([label,path])=>
        <Button key={path} leading="globe-outline" label={label} action={()=>setPage({url:'https://teranga-ai.fr'+path})}/>)}
    </ScrollView>}
    </Animated.View>
    <View style={s.nav}>{tabs.map((name,i)=>
      <Pressable key={name} accessibilityRole="tab" accessibilityState={{selected:i===tab}} onPress={()=>navigate(i)} style={[s.navItem,i===tab&&s.activeTab]}>
        {icon(i===tab?icons[i].replace('-outline',''):icons[i],i===tab?accent:muted,22)}
        <Text style={[s.navText,i===tab&&{color:accent,fontWeight:'800'}]}>{tr(name)}</Text>
      </Pressable>)}</View>
    {connection}
    {page&&<Modal visible animationType={reduced?'none':'slide'} onRequestClose={()=>{
      if(page.documents&&documentBack.current)documentBack.current();
      else if(page.trip&&tripBack.current)tripBack.current();
      else setPage(page.back||null);
    }}>
      <SafeAreaView style={s.page}>
        {page.url?<Online url={page.url} close={()=>setPage(page.back||null)}/>:
          page.documents?<Documents backRef={documentBack} initialMode={page.documents} close={()=>setPage(page.back||null)}/>:
          page.guide?<DirectoryScreen key={page.guide} path={page.guide} navigate={guide=>setPage({guide,back:page})} online={path=>setPage({url:"https://teranga-ai.fr"+path,back:page})} close={()=>setPage(page.back||null)}
            documents={documents=>setPage({documents,back:page})} ask={question=>setPage({question,back:page})}/>:
          page.kind?<PracticalScreen kind={page.kind} close={()=>setPage(null)} online={()=>setPage({guide:'/transport-senegal',back:page})}/>:
          page.trip?<TripScreen backRef={tripBack} profile={profile} lang={language} close={()=>setPage(null)}/>:
          <Discussion onHomeDraft={page.home?setDraft:undefined} saved={page.copy||(page.resume?recent:[])} saveCopy={saveCopy} remember={remember} initial={page.question} submit={page.submit} tool={page.tool} profile={profile} lang={language} close={()=>setPage(page.back||null)}/>}
      </SafeAreaView>
    </Modal>}
    {current&&<Detail profile={profile} trail={stack.map(x=>x.key)} key={current.key} item={current} saved={ids.includes(current.key)} lang={language}
      close={()=>{
        if(current.latitude!=null)refresh(old=>({...old,[current.key]:(old[current.key]||0)+1}));
        setStack(old=>old.slice(0,-1));
      }} save={()=>save(current.key)} show={show}/>}
  </SafeAreaView>;
}
const themeKey='teranga.theme.v1';
export default function App(){
  const [isNight,setNight]=useState(false);
  const pendingTheme=useRef(Promise.resolve());
  const [reduced,setReduced]=useState(true);
  useEffect(()=>{
    let live=true,updated=false;
    const sub=AccessibilityInfo.addEventListener('reduceMotionChanged',value=>{updated=true;setReduced(value);});
    AccessibilityInfo.isReduceMotionEnabled().then(value=>{if(live&&!updated)setReduced(value);}).catch(()=>{});
    return ()=>{live=false;sub.remove();};
  },[]);
  const changed=useRef(false);
  useEffect(()=>{
    let live=true;
    AsyncStorage.getItem(themeKey).then(value=>{
      if(live&&!changed.current)setNight(readTheme(value));
    }).catch(()=>{});
    return ()=>{live=false;};
  },[]);
  function toggleTheme(){
    const next=!isNight;
    changed.current=true;
    setNight(next);
    pendingTheme.current=pendingTheme.current.then(()=>AsyncStorage.setItem(themeKey,next?'night':'day'))
      .catch(()=>Alert.alert(tr('Thème non sauvegardé')));
  }
  return <SafeAreaProvider><ReducedMotion.Provider value={reduced}><Theme.Provider value={isNight?night:day}>
    <Recovery><Teranga isNight={isNight} toggleTheme={toggleTheme}/></Recovery>
  </Theme.Provider></ReducedMotion.Provider></SafeAreaProvider>;
}
const useTheme=themed(({ink,accent,muted,card,soft,paper,primary,onPrimary,line,gold})=>StyleSheet.create({
  grid:{width:'48%',paddingHorizontal:6,gap:6,borderRadius:14},
  split:{flexDirection:'row',gap:10},
  page:{flex:1,backgroundColor:paper},grow:{flex:1},
  brand:{paddingHorizontal:12,paddingVertical:8,flexDirection:'row',flexWrap:'wrap',alignItems:'center',justifyContent:'space-between',gap:4},
  identity:{flexDirection:'row',alignItems:'center',gap:4},controls:{flexDirection:'row',alignItems:'center',gap:6},
  languages:{borderRadius:28,borderWidth:1,borderColor:line,flexDirection:'row',padding:2,backgroundColor:card},
  hint:{fontSize:11,color:muted},
  lang:{minWidth:44,minHeight:44,alignItems:'center',justifyContent:'center',borderRadius:24},
  mode:{width:44,height:44,borderRadius:15,alignItems:'center',justifyContent:'center',backgroundColor:card,borderWidth:1,borderColor:line},
  logo:{fontSize:18,fontWeight:'900',letterSpacing:-0.6,color:ink},flag:{flexDirection:'row'},
  space:{paddingHorizontal:16,paddingTop:6,paddingBottom:30,gap:12},spaceHeader:{gap:12},
  hero:{marginHorizontal:-16,marginTop:-6},hello:{gap:7,paddingVertical:10,alignItems:'center'},
  greeting:{fontSize:32,fontWeight:'900',letterSpacing:-1.3,color:ink,textAlign:'center'},
  title:{fontSize:29,letterSpacing:-1,fontWeight:'800',color:ink},intro:{color:muted,fontSize:16,textAlign:'center'},
  ask:{backgroundColor:card,padding:12,borderRadius:26,borderWidth:1,borderColor:line,gap:8},
  tools:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:6},
  draft:{fontSize:17,color:ink,paddingHorizontal:4,minHeight:45,maxHeight:120},
  send:{width:46,height:46,borderRadius:23,alignItems:'center',justifyContent:'center',backgroundColor:gold},
  profile:{flexDirection:'row',gap:7,alignItems:'center',minHeight:44,paddingHorizontal:12,borderRadius:22,backgroundColor:soft,flex:1},
  group:{paddingHorizontal:4},
  prompt:{minHeight:56,paddingVertical:13,flexDirection:'row',alignItems:'center',gap:12},
  divider:{borderTopWidth:1,borderColor:line},
  shortcuts:{flexDirection:'row',gap:6,flexWrap:'wrap'},
  shortcut:{flexGrow:1,flexBasis:62,alignItems:'center',gap:6,paddingVertical:11,borderRadius:17,backgroundColor:card},
  tile:{width:39,height:39,borderRadius:15,backgroundColor:soft,alignItems:'center',justifyContent:'center'},
  caption:{fontSize:13,fontWeight:'600',color:ink,textAlign:'center'},
  detailHead:{backgroundColor:soft,gap:8,borderRadius:22,padding:19},
  tag:{fontWeight:'800',letterSpacing:1.3,fontSize:11,color:accent},section:{fontSize:21,fontWeight:'800',color:ink,marginTop:5},
  name:{fontSize:18,color:ink,fontWeight:'700',marginVertical:4},description:{color:muted,fontSize:15,lineHeight:21},
  body:{fontSize:17,color:ink,lineHeight:26},chip:{minHeight:44,minWidth:44,backgroundColor:soft,paddingHorizontal:10,
    justifyContent:'center',alignItems:'center',flexDirection:'row',borderRadius:22},
  small:{fontSize:14,fontWeight:'600',color:ink,flexShrink:1},wrap:{flexDirection:'row',flexWrap:'wrap',gap:6},
  button:{backgroundColor:card,minHeight:53,paddingHorizontal:16,paddingVertical:12,borderRadius:16,flexDirection:'row',alignItems:'center',gap:10},
  action:{flex:1,color:ink,fontWeight:'600',fontSize:16,lineHeight:22},dark:{backgroundColor:primary},
  light:{color:'white'},selected:{color:onPrimary},pressed:{opacity:.64},
  card:{backgroundColor:card,borderRadius:20,flexDirection:'row',alignItems:'flex-start',paddingRight:6,borderWidth:1,borderColor:line},
  cardMain:{flex:1,paddingLeft:12,paddingVertical:15,flexDirection:'row',alignItems:'center',gap:12},
  thumb:{width:68,height:82,borderRadius:14,overflow:'hidden',alignItems:'center',justifyContent:'center'},
  credit:{fontSize:11,color:muted,marginTop:4},
  bookmark:{width:44,height:44,borderRadius:15,alignItems:'center',justifyContent:'center',marginTop:6},
  input:{backgroundColor:card,fontSize:16,color:ink,borderRadius:14,minHeight:52,paddingHorizontal:14,borderWidth:1,borderColor:muted},
  nav:{flexDirection:'row',paddingVertical:6,paddingHorizontal:8,borderTopWidth:1,borderColor:line},
  activeTab:{backgroundColor:soft,borderRadius:18},
  navItem:{flex:1,minHeight:55,alignItems:'center',justifyContent:'center',gap:3},navText:{fontSize:12,color:muted,textAlign:'center'}
}));
