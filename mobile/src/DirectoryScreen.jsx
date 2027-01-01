import React,{useState} from 'react';
import {Alert,Linking,Pressable,ScrollView,StyleSheet,Text,TextInput,View} from 'react-native';
import Ionicons from '@expo/vector-icons/Ionicons';
const {guides,entries,pages,sectors}=require('./directory');
const {themed}=require('./theme');
const {tr}=require('./langue');

function external(url){
  if(!/^https:\/\//.test(url))return;
  Alert.alert(tr('Ouvrir ce site externe ?'),url,[{text:tr('Annuler'),style:'cancel'},
    {text:tr('Ouvrir'),onPress:()=>Linking.openURL(url).catch(()=>Alert.alert(tr('Lien indisponible')))}]);
}
export default function DirectoryScreen({path,close,ask,documents,navigate,online}){
  const {s,accent,muted}=useTheme();
  const [query,search]=useState('');
  const [sector,choose]=useState('');
  const [expanded,toggle]=useState(null);
  const index=path==='/guides';
  const page=index?{title:tr('Guides du Sénégal'),intro:tr('Consulte les fiches sans connexion. Vérifie les informations qui peuvent évoluer sur le site.')}:pages[path], urgent=path==='/urgences';
  const results=index?guides(query):entries(path,query,sector);
  const action=(title,onPress,icon='arrow-forward-outline')=>
    <Pressable key={title} accessibilityRole="button" onPress={onPress} style={s.row}>
      <Text style={s.link}>{title}</Text><Ionicons name={icon} color={accent} size={20}/>
    </Pressable>;
  return <View style={s.root}>
    <View style={s.head}>{action(tr('Retour'),close,'arrow-back-outline')}</View>
    <ScrollView keyboardShouldPersistTaps="handled" keyboardDismissMode="on-drag" contentContainerStyle={s.list}>
      <Text accessibilityRole="header" style={s.title}>{page.title}</Text>
      <Text style={s.body}>{page.intro}</Text>
      {page.jobs&&<View style={s.card}>
        {action(tr('Créer mon CV'),()=>documents('cv'))}
        {action(tr('Écrire ma lettre de motivation'),()=>documents('lettre'))}
        <Text style={s.note}>{tr('Les annonces sont publiées par les sites de recrutement. Vérifie leur date avant de postuler.')}</Text>
      </View>}
      {!urgent&&<TextInput accessibilityLabel={tr('Rechercher dans ce service')} placeholder={tr('Rechercher dans ce service')}
        placeholderTextColor={muted} style={s.input} value={query} onChangeText={search} clearButtonMode="while-editing"/>}
      {(path==='/opportunities'||path==='/partners')&&<View style={s.wrap}>
        {Object.entries({'':tr('Tous'),...sectors}).filter(([id])=>!id||page.sections.some(item=>item.categories?.includes(id))).map(([id,label])=>
          <Pressable key={id} accessibilityRole="button" accessibilityState={{selected:sector===id}}
            style={[s.chip,id===sector&&s.active]} onPress={()=>choose(id)}>
            <Text style={[s.body,id===sector&&s.selected]}>{tr(label)}</Text></Pressable>)}
      </View>}
      {!results.length&&action(tr('Aucun résultat · Tout afficher'),()=>{search('');choose('');},'refresh-outline')}
      {index&&!query&&<View style={s.card}>
        <Text style={s.heading}>{tr('En ligne dans Teranga')}</Text>
        {action(tr('Tous les outils du site'),()=>online('/'))}
        {action(tr('Avis'),()=>online('/avis'))}
        {action(tr('Offres partenaires'),()=>online('/offres-partenaires'))}
        {action('Senegal travel guide · English',()=>online('/en/senegal-travel-guide'))}
      </View>}
      {results.map(item=>{
        if(index)return <View key={item.path} style={s.card}>{action(item.title,()=>navigate(item.path))}</View>;
        const open=urgent||!!item.categories||page.jobs?.includes(item)||expanded===item;
        return <View key={item.title} style={s.card}>
          {urgent||item.categories||page.jobs?.includes(item)?<Text style={s.heading}>{item.title}</Text>:
            <Pressable accessibilityRole="button" accessibilityState={{expanded:open}} style={s.row} onPress={()=>toggle(open?null:item)}>
              <Text style={s.heading}>{item.title}</Text><Ionicons name={open?'chevron-up':'chevron-down'} size={20} color={accent}/>
            </Pressable>}
          {open&&<>
            {item.dial&&action(tr('Appeler le ')+item.number,()=>Linking.openURL('tel:'+item.dial).catch(()=>Alert.alert(tr('Compose le ')+item.number)), 'call-outline')}
            {item.email&&action(item.email,()=>Linking.openURL('mailto:'+item.email).catch(()=>Alert.alert(tr('Écris à ')+item.email)),'mail-outline')}
            <Text selectable style={s.body}>{item.text}</Text>
            {item.links?.map(l=>action(l.label,()=>external(l.url),'open-outline'))}
            {!urgent&&!page.jobs?.includes(item)&&action(tr('Demander à Teranga'),()=>ask(tr('Peux-tu me guider sur ce sujet au Sénégal — ')+item.title+' ?'),'chatbubble-outline')}
          </>}
        </View>;
      })}
      {!index&&action(tr('Consulter la page du site'),()=>online(path),'globe-outline')}
      {page.prompts&&!query&&<View style={s.card}>
        <Text style={s.heading}>{tr('Questions à Teranga')}</Text>
        {page.prompts.map(([label,q])=>action(label,()=>ask(q)))}
      </View>}
      {urgent&&<View style={s.card}>
        <Text style={s.note}>{tr('Contacts vérifiés le 27 décembre 2026. La consultation est disponible hors connexion. Un réseau téléphonique est nécessaire pour appeler.')}</Text>
        {action(tr('SAMU national'),()=>external('https://samu.sn/'),'open-outline')}
        {action(tr('Gendarmerie nationale'),()=>external('https://www.gendarmerie.sn/'),'open-outline')}
        {action(tr('France Diplomatie'),()=>external('https://www.diplomatie.gouv.fr/fr/information-par-pays/senegal/conseils-aux-voyageurs-contacts-utiles'),'open-outline')}
      </View>}
    </ScrollView>
  </View>;
}
const useTheme=themed(({ink,accent,paper,card,muted,line,primary,onPrimary,soft})=>StyleSheet.create({
  root:{flex:1,backgroundColor:paper},head:{paddingHorizontal:18,alignItems:'flex-start'},
  list:{padding:16,paddingBottom:36,gap:12},title:{color:ink,fontSize:30,fontWeight:'900'},
  card:{padding:16,borderRadius:18,backgroundColor:card,gap:9},
  row:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:10,minHeight:44},
  heading:{fontSize:18,fontWeight:'700',color:ink,flexShrink:1},body:{fontSize:16,lineHeight:24,color:ink},
  link:{fontSize:16,fontWeight:'700',color:accent,flexShrink:1},note:{fontSize:14,lineHeight:21,color:muted},
  input:{padding:14,borderRadius:16,borderWidth:1,borderColor:line,color:ink,fontSize:16,backgroundColor:card},
  wrap:{flexDirection:'row',flexWrap:'wrap',gap:6},chip:{paddingHorizontal:12,paddingVertical:10,backgroundColor:soft,borderRadius:22},
  active:{backgroundColor:primary},selected:{color:onPrimary}
}));
