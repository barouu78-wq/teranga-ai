import React, {useEffect, useRef, useState} from 'react';
import {Alert, FlatList, Linking, Modal, Pressable, ScrollView, Share, StatusBar, StyleSheet, Text, TextInput, View} from 'react-native';
import {SafeAreaProvider, SafeAreaView} from 'react-native-safe-area-context';
import Ionicons from '@expo/vector-icons/Ionicons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import Baie from './Baie';
const {catalogue,items,findItems,toggle,restore,mapUrl} = require('./guide');

const {Theme,themed,day,night}=require('./theme');
const profileIcons={Voyageur:'airplane-outline',Résident:'home-outline',Diaspora:'globe-outline',Commerçant:'storefront-outline'};
const categoryIcons=['location-outline','map-outline','restaurant-outline','chatbox-ellipses-outline'];
const serviceIcons=['map','partly-sunny','bus','documents','globe','briefcase','document-text','school','rocket','storefront','medkit'];
const tabs=['Accueil','Explorer','Carnet','Services'];
const icons=['home-outline','compass-outline','bookmark-outline','grid-outline'];
const categories=Object.keys(catalogue);
const {profiles,preferences,inRegion,around}=require('./explorer');
import Online from './Online';
import Discussion from './Discussion';
const selectionKey='teranga.preferences.v1';
const services=[
  ['Itinéraire','/trip-planner'],['Météo de Dakar','/meteo-dakar'],['Transports','/transport-senegal'],
  ['Démarches','/demarches-senegal'],['Diaspora','/diaspora-senegalaise'],['Emploi','/emploi-senegal'],
  ['Créer un CV','/cv'],['Formation','/formation-senegal'],['Opportunités','/opportunities'],
  ['Entreprendre','/entreprendre-senegal'],['Urgences','/urgences']
];
const storageKey='teranga.carnet.v1';
const open=url=>Linking.openURL(url).catch(()=>Alert.alert('Lien indisponible','Vérifie ta connexion et réessaie.'));
const icon=(name,color=day.accent,size=22)=><Ionicons name={name} size={size} color={color} accessible={false}/>;

function Button({label,action,symbol='arrow-forward',dark=false,leading}){
  const {s,accent,onPrimary}=useTheme();
  return <Pressable accessibilityRole="button" onPress={action} style={({pressed})=>[s.button,dark&&s.dark,pressed&&s.pressed]}>
    {leading&&<View style={s.tile}>{icon(leading,accent,20)}</View>}
    <Text style={[s.action,dark&&s.selected]}>{label}</Text>{icon(symbol,dark?onPrimary:accent,20)}
  </Pressable>;
}
function Choices({options,value,select,grid=false}){
  const {s,accent,onPrimary}=useTheme();
  return <View style={s.wrap}>{options.map(option=>
    <Pressable key={option} accessibilityRole="button" accessibilityState={{selected:option===value}}
      onPress={()=>select(option)} style={[s.chip,grid&&s.grid,value===option&&s.dark]}>
      {grid&&icon(profileIcons[option],value===option?onPrimary:accent,17)}
      <Text style={[s.small,value===option&&s.selected]}>{option}</Text>
    </Pressable>)}</View>;
}
function Card({item,show,saved}){
  const {s,accent}=useTheme();
  return <Pressable accessibilityRole="button" onPress={()=>show(item)} style={({pressed})=>[s.card,pressed&&s.pressed]}>
    <View style={s.grow}>
      <Text style={s.tag}>{item.label.toUpperCase()}</Text>
      <Text style={s.name}>{item.title}</Text>
      <Text style={s.description} numberOfLines={2}>{item.text}</Text>
    </View>{icon(saved?'bookmark':'chevron-forward',accent,19)}
  </Pressable>;
}
function Detail({profile,item,close,saved,save,show,lang,trail}){
  const {s}=useTheme();
  const [page,setPage]=useState(null);
  const closePage=()=>setPage(null);
  const local=around(item,trail);
  const nearby=catalogue.Lieux.filter(p=>p.label===item.title);
  return <Modal visible animationType="slide" onRequestClose={page?closePage:close}>
    <SafeAreaView style={s.page}>
      {page&&(page.question?<Discussion initial={page.question} profile={profile} lang={lang} close={closePage}/>:<Online url={page} close={closePage}/>)}
      <ScrollView style={page?{display:'none'}:undefined} contentContainerStyle={s.space}>
        <Button label="Retour" action={close} symbol="arrow-back"/>
        <View style={s.detailHead}>
        <Text style={s.tag}>{item.label.toUpperCase()}</Text>
        <Text accessibilityRole="header" style={s.title}>{item.title}</Text>
        <Text selectable style={s.body}>{item.text}</Text>
        </View>
        <Button dark label={saved?'Retirer du carnet':'Garder dans mon carnet'} symbol={saved?'bookmark':'bookmark-outline'} action={save}/>
        <Button label="Demander à Teranga" symbol="chatbubble-outline" action={()=>setPage({question:'Parle-moi de '+item.title})}/>
        {item.latitude!=null && <View style={s.split}>
          <View style={s.grow}><Button label="Photos" symbol="images-outline" action={()=>setPage('https://teranga-ai.fr/lieux/'+item.key+'#gallery')}/></View>
          <View style={s.grow}><Button label="Carte" symbol="map-outline" action={()=>open(mapUrl(item))}/></View>
        </View>}
        {item.history && <Text selectable style={s.body}>{item.history}</Text>}
        {item.en && <Text style={s.body}>{item.en}</Text>}
        {[[item.see,'À découvrir'],[item.foods,'À goûter'],[item.where,'Où le trouver']].map(([value,label])=>
          value ? <View key={label}><Text style={s.name}>{label}</Text><Text style={s.body}>{value.replace(/;\s*/g,' · ')}</Text></View>:null)}
        {local.length>0&&<>
          <Text style={s.section}>Dans les environs</Text>
          <Text style={s.description}>Distances approximatives à vol d’oiseau depuis {item.title}.</Text>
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
  const [choosing,setChoosing]=useState(false);
  const [tab,setTab]=useState(0);
  const [profile,setProfile]=useState('Voyageur');
  const [lang,setLang]=useState('FR');
  const [page,setPage]=useState(null);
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
      .catch(()=>Alert.alert('Préférences non sauvegardées','Tes choix restent actifs pour cette session.'));
  }
  const [category,setCategory]=useState('Lieux');
  const [search,setSearch]=useState('');
  const [stack,setStack]=useState([]);
  const [ids,setIds]=useState([]);
  const [ready,setReady]=useState(false);
  const [warning,setWarning]=useState('');
  const list=useRef(null);
  const saving=useRef(Promise.resolve());
  const current=stack[stack.length-1];
  const saved=ids.map(id=>items.find(x=>x.key===id)).filter(Boolean);
  const language=lang.toLowerCase();
  useEffect(()=>{
    let active=true;
    const initial=choices.current;
    AsyncStorage.getItem(selectionKey).then(raw=>{
      if(!active||choices.current!==initial)return;
      const value=preferences(raw);
      choices.current=value;
      setProfile(value.profile);
      setLang(value.lang);
    }).catch(()=>{});
    AsyncStorage.getItem(storageKey).then(value=>{
      if(active){setIds(restore(value));setReady(true);}
    }).catch(()=>{if(active)setWarning('Lecture du carnet impossible. Relance l’application.');});
    return ()=>{active=false;};
  },[]);
  function save(){
    if(!ready){Alert.alert('Carnet indisponible',warning||'Chargement en cours');return;}
    const next=toggle(ids,current.key);
    setIds(next);
    saving.current=saving.current.then(()=>AsyncStorage.setItem(storageKey,JSON.stringify(next)))
      .then(()=>setWarning('')).catch(()=>{
        setWarning('Les dernières modifications restent en mémoire uniquement.');
        Alert.alert('Sauvegarde impossible','Le carnet a changé pour cette session seulement.');
      });
  }
  function show(item){setStack(old=>[...old,item]);}
  function navigate(i){
    if(i!==tab)setTab(i);
    else list.current?.scrollToOffset({offset:0,animated:true});
  }
  const pool=category==='Lieux'?inRegion(catalogue.Lieux,region):catalogue[category];
  const visible=tab===1?findItems(pool,search):tab===2?saved:[];
  const row=item=><Card key={item.key} item={item} saved={ids.includes(item.key)} show={show}/>;
  return <SafeAreaView style={s.page}>
    <StatusBar barStyle={isNight?'light-content':'dark-content'}/>
    <View style={s.brand}>
      <View style={s.mark}>{icon('sunny',onGold,22)}</View>
      <Text style={s.logo}>Teranga <Text style={{color:accent}}>AI</Text></Text>
      <Pressable accessibilityRole="button" accessibilityLabel={isNight?'Mode clair':'Mode nuit'}
        style={s.mode} onPress={toggleTheme}>{icon(isNight?'sunny-outline':'moon-outline',accent,21)}</Pressable>
    </View>
    {tab===0 && <ScrollView contentContainerStyle={s.space}>
      <View style={s.hero}>
        <View style={s.heroTop}>
          <View style={s.kicker}>
            <View style={s.flag}>{['#43B882','#FFCB72','#F77557'].map(c=><View key={c} style={{width:9,height:5,backgroundColor:c}}/>)}</View>
            <Text style={[s.tag,{color:gold}]}>SÉNÉGAL  /  GUIDE LOCAL</Text>
          </View>
          <Text accessibilityRole="header" style={[s.title,s.light]}>Dalal ak jàmm</Text>
          <Text style={s.intro}>Bienvenue au Sénégal</Text>
        </View>
        <Baie/>
      </View>
      <Pressable accessibilityRole="button" onPress={()=>setPage({question:''})}
        style={({pressed})=>[s.ask,pressed&&s.pressed]}>
        {icon('chatbubbles-outline',onGold,23)}
        <Text style={[s.action,{color:onGold,fontWeight:'800'}]}>Poser une question</Text>
        {icon('arrow-forward',onGold,21)}
      </Pressable>
      <View style={s.settings}>
        <Pressable accessibilityRole="button" accessibilityLabel={'Profil '+profile} accessibilityState={{expanded:choosing}}
          style={s.profile} onPress={()=>setChoosing(!choosing)}>
          {icon(profileIcons[profile],accent,18)}
          <Text style={s.small}>{profile}</Text>
          {icon(choosing?'chevron-up':'chevron-down',accent,15)}
        </Pressable>
        <Choices options={['FR','EN','WO']} value={lang} select={lang=>choose({lang})}/>
      </View>
      {choosing&&<Choices options={Object.keys(profiles)} value={profile} grid select={profile=>{choose({profile});setChoosing(false);}}/>}
      <Text style={s.tag}>POUR TOI</Text>
      <View style={s.group}>
        {profiles[profile].map((q,i)=><Pressable key={q} accessibilityRole="button"
          style={({pressed})=>[s.prompt,i>0&&s.divider,pressed&&s.pressed]} onPress={()=>setPage({question:q})}>
          <Text style={s.action}>{q}</Text>{icon('arrow-forward',accent,18)}
        </Pressable>)}
      </View>
      <Text style={s.section}>Explorer le Sénégal</Text>
      <View style={s.shortcuts}>{categories.map((name,i)=>
        <Pressable key={name} accessibilityRole="button" style={({pressed})=>[s.shortcut,pressed&&s.pressed]}
          onPress={()=>{setCategory(name);setSearch('');setRegion('Toutes');setFilters(false);navigate(1);}}>
          <View style={s.tile}>{icon(categoryIcons[i],accent,22)}</View><Text style={s.caption}>{name}</Text>
        </Pressable>)}</View>
      <Text style={s.section}>Escales à découvrir</Text>
      {['goree','saint-louis','saloum'].map(id=>row(catalogue.Lieux.find(x=>x.key===id)))}
      <Button label="Explorer les 14 régions" action={()=>{setCategory('Régions');setSearch('');navigate(1);}}/>
    </ScrollView>}
    {(tab===1||tab===2) && <FlatList key={tab} ref={list} data={visible} keyExtractor={item=>item.key}
      renderItem={({item})=>row(item)} contentContainerStyle={s.space} keyboardShouldPersistTaps="handled"
      keyboardDismissMode="on-drag" ListHeaderComponent={<View style={s.spaceHeader}>
        <Text accessibilityRole="header" style={s.title}>{tab===1?'Explorer':'Mon carnet'}</Text>
        {tab===1?<>
          <Text style={s.description}>Le guide reste disponible hors connexion.</Text>
          <Choices options={categories} value={category} select={v=>{setCategory(v);setFilters(false);setSearch('');}}/>
          {category==='Lieux'&&<>
            <Button label={region==='Toutes'?'Toutes les régions':'Région · '+region} symbol={filters?'chevron-up':'chevron-down'} action={()=>setFilters(!filters)}/>
            {filters&&<Choices options={['Toutes',...catalogue.Régions.map(x=>x.title)]} value={region}
              select={v=>{setRegion(v);setFilters(false);setSearch('');}}/>}
          </>}
          <TextInput autoCorrect={false} accessibilityLabel="Rechercher dans la catégorie" placeholder="Rechercher dans cette catégorie"
            placeholderTextColor={muted} value={search} style={s.input} onChangeText={setSearch} clearButtonMode="while-editing"/>
          <Text style={s.tag}>{visible.length} / {pool.length} FICHES</Text>
        </>:<>
          <Text style={s.description}>{warning||'Tes favoris sont enregistrés sur cet appareil.'}</Text>
          {saved.length>0&&<Button label="Partager ma sélection" symbol="share-outline" action={()=>
            Share.share({message:saved.map(x=>x.title+(x.latitude!=null?' — https://teranga-ai.fr/lieux/'+x.key:'')).join('\n')})
              .catch(()=>Alert.alert('Partage indisponible'))}/>}
        </>}
      </View>}
      ListEmptyComponent={tab===1?<Button label="Aucun résultat · Effacer la recherche" action={()=>setSearch('')}/>:
        <Button label="Explorer le guide pour ajouter une fiche" action={()=>navigate(1)}/>}/>}
    {tab===3 && <ScrollView contentContainerStyle={s.space}>
      <Text accessibilityRole="header" style={s.title}>Services</Text>
      <Text style={s.description}>Ces outils s’ouvrent sur teranga-ai.fr et nécessitent une connexion.</Text>
      {services.map(([name,path],i)=><Button leading={serviceIcons[i]+'-outline'} key={path} symbol="open-outline" label={name} action={()=>open('https://teranga-ai.fr'+path)}/>)}
    </ScrollView>}
    <View style={s.nav}>{tabs.map((name,i)=>
      <Pressable key={name} accessibilityRole="tab" accessibilityState={{selected:i===tab}} onPress={()=>navigate(i)} style={[s.navItem,i===tab&&s.activeTab]}>
        {icon(i===tab?icons[i].replace('-outline',''):icons[i],i===tab?accent:muted,22)}
        <Text style={[s.navText,i===tab&&{color:accent,fontWeight:'800'}]}>{name}</Text>
      </Pressable>)}</View>
    {page&&<Modal visible animationType="slide" onRequestClose={()=>setPage(null)}>
      <SafeAreaView style={s.page}><Discussion initial={page.question} profile={profile} lang={language} close={()=>setPage(null)}/></SafeAreaView>
    </Modal>}
    {current&&<Detail profile={profile} trail={stack.map(x=>x.key)} key={current.key} item={current} saved={ids.includes(current.key)} lang={language}
      close={()=>setStack(old=>old.slice(0,-1))} save={save} show={show}/>}
  </SafeAreaView>;
}
const themeKey='teranga.theme.v1';
export default function App(){
  const [isNight,setNight]=useState(false);
  const changed=useRef(false);
  useEffect(()=>{
    let live=true;
    AsyncStorage.getItem(themeKey).then(value=>{
      if(live&&!changed.current)setNight(value==='night');
    }).catch(()=>{});
    return ()=>{live=false;};
  },[]);
  function toggleTheme(){
    changed.current=true;
    setNight(!isNight);
    AsyncStorage.setItem(themeKey,isNight?'day':'night').catch(()=>Alert.alert('Thème non sauvegardé'));
  }
  return <SafeAreaProvider><Theme.Provider value={isNight?night:day}>
    <Teranga isNight={isNight} toggleTheme={toggleTheme}/>
  </Theme.Provider></SafeAreaProvider>;
}
const useTheme=themed(({ink,accent,muted,card,soft,paper,primary,onPrimary,line,sea,gold})=>StyleSheet.create({
  grid:{width:'48%',paddingHorizontal:6,gap:6,borderRadius:14},
  split:{flexDirection:'row',gap:10},
  page:{flex:1,backgroundColor:paper},grow:{flex:1},
  brand:{paddingLeft:20,paddingRight:56,paddingVertical:6,flexDirection:'row',alignItems:'center',gap:9},
  mark:{width:34,height:34,borderRadius:17,backgroundColor:gold,justifyContent:'center',alignItems:'center'},
  mode:{width:44,height:44,borderRadius:22,alignItems:'center',justifyContent:'center',backgroundColor:soft},
  logo:{fontSize:22,fontWeight:'900',letterSpacing:-1,color:ink,flex:1},flag:{flexDirection:'row',gap:2},
  kicker:{flexDirection:'row',alignItems:'center',flexWrap:'wrap',gap:9,marginBottom:4},
  space:{paddingHorizontal:16,paddingTop:6,paddingBottom:30,gap:12},spaceHeader:{gap:12},
  hero:{backgroundColor:sea,borderRadius:26,overflow:'hidden'},heroTop:{paddingHorizontal:20,paddingTop:19,gap:2},
  title:{fontSize:29,letterSpacing:-1,fontWeight:'800',color:ink},intro:{color:'#D0E8DE',fontSize:16},
  ask:{backgroundColor:gold,flexDirection:'row',alignItems:'center',paddingHorizontal:18,paddingVertical:14,
    gap:12,minHeight:56,borderRadius:19,marginTop:-33,marginHorizontal:14},
  settings:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:7,flexWrap:'wrap'},
  profile:{flexDirection:'row',gap:7,alignItems:'center',minHeight:44,paddingHorizontal:12,borderRadius:22,backgroundColor:card,maxWidth:'100%'},
  group:{backgroundColor:card,borderRadius:19,paddingHorizontal:16},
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
  card:{padding:16,backgroundColor:card,borderRadius:18,flexDirection:'row',alignItems:'center',gap:10},
  input:{backgroundColor:card,fontSize:16,color:ink,borderRadius:14,minHeight:52,paddingHorizontal:14,borderWidth:1,borderColor:muted},
  nav:{flexDirection:'row',paddingVertical:6,paddingHorizontal:8,borderTopWidth:1,borderColor:line},
  activeTab:{backgroundColor:soft,borderRadius:18},
  navItem:{flex:1,minHeight:55,alignItems:'center',justifyContent:'center',gap:3},navText:{fontSize:12,color:muted,textAlign:'center'}
}));
