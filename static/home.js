const $ = id => document.getElementById(id);
const messages=$('messages'), input=$('input'), send=$('send'), mic=$('mic'), stage=$('stage'), hero=$('hero');
const reduceMotion=window.matchMedia('(prefers-reduced-motion:reduce)').matches;
const storageGet=(key,fallback='')=>{try{return localStorage.getItem(key)??fallback}catch(_){return fallback}};
const storageSet=(key,value)=>{try{localStorage.setItem(key,value)}catch(_) {}};
const storageRemove=(key)=>{try{localStorage.removeItem(key)}catch(_) {}};
// Stockage sûr : si le navigateur bloque localStorage/sessionStorage (mode
// privé, cookies bloqués), on garde les valeurs en mémoire au lieu de planter
// — un accès qui lève une erreur arrêtait le bouton en plein milieu.
const safeStore=kind=>{
  let store=null;const mem=new Map();
  try{store=window[kind];const k='__teranga_test';store.setItem(k,'1');store.removeItem(k);}catch(_){store=null;}
  return{
    getItem:k=>{try{if(store)return store.getItem(k);}catch(_){}return mem.has(k)?mem.get(k):null;},
    setItem:(k,v)=>{mem.set(k,String(v));try{if(store)store.setItem(k,String(v));}catch(_){}},
    removeItem:k=>{mem.delete(k);try{if(store)store.removeItem(k);}catch(_){}},
  };
};
const LS=safeStore('localStorage'),SS=safeStore('sessionStorage');
const T={
fr:{
  sub:'Assistant Sénégal',ph:'Pose ta question…',send:'Envoyer',
  welcome:'Salut, je suis Teranga AI. Que veux-tu savoir sur le Sénégal ?',
  timeout:'Délai dépassé. Réessaie.',rateLimit:'Trop de demandes pour le moment. Réessaie dans quelques minutes.',err:'Service indisponible.',
  searching:'Je cherche des informations à jour…',
  vOn:'Voix IA auto on',vOff:'Voix IA auto off',listen:'Écouter',copy:'Copier',copied:'Copié',
  share:'Partager',stop:'Arrêter',retry:'Réessayer',resetAsk:'Effacer la conversation ?',skip:'Aller au contenu',
  sources:'Sources',copyLink:'Copier le lien',feedback:'Donner mon avis',linkCopied:'Lien copié',
  shareText:'Teranga AI — l’assistant du Sénégal (français, anglais, wolof). Météo, taxi, visa, cuisine :',
  install:'Installer l’app',navHome:'Accueil',navPlaces:'Lieux',navTrip:'Voyage',navSos:'Urgences',
  heroTitle:'Une question sur le Sénégal ?',whoTitle:'Je suis…',topicsTitle:'Thèmes rapides',topicQs:'{t} : questions fréquentes',discoverTitle:'À découvrir',allPlaces:'Tous les lieux',regionOf:'Région de {r}',heroPh:'Ex. Comment refaire ma carte d’identité ?',planTitle:'Planifier mon voyage',planHint:'Un programme jour par jour en 1 minute',appTitle:'Télécharger l’appli Android',appHint:'APK ou Google Play · deviens testeur',cvTitle:'Faire mon CV gratuit',cvHint:'Pour l’emploi au Sénégal · prêt en PDF',
  journeyTravel:'Voyager au Sénégal',journeyTravelHint:'Explorer et planifier',journeyProject:'Mon projet',journeyProjectHint:'Jeunesse · idée → revenus',journeyDiscover:'Découvrir le Sénégal',journeyDiscoverHint:'Culture, histoire, gastronomie',journeyChat:'Assistant Teranga',journeyChatHint:'Poser une question',
  heroText:'Vie quotidienne, papiers, santé, argent, culture, voyage — toutes tes questions sur le Sénégal.',
  hint:'Réponse en direct · Entrée pour envoyer',
  hintTouch:'Réponse en direct',
  cards:[
    {q:"Quel temps fait-il à Dakar aujourd'hui ?",t:'Météo Dakar',d:'Ciel, chaleur et vent du jour'},
    {q:"Parle-moi de l'île de Gorée et de la Maison des Esclaves.",t:'Gorée',d:'Histoire et photo'},
    {q:"Raconte brièvement l'histoire de Dakar et montre la ville.",t:'Histoire Dakar',d:'Ville, origine, photo'},
    {q:"Quelles sont les spécialités culinaires de chaque région du Sénégal ?",t:'Spécialités',d:'Plats du Nord, Centre, Casamance'},
    {q:"Où manger à Dakar selon le quartier : Plateau, Médina, Almadies, Ngor, Ouakam ?",t:'Où manger',d:'Quartier, plage ou marché'},
    {q:"Présente la géographie du Sénégal : régions, grandes villes et Casamance.",t:'Régions',d:'14 régions et grandes villes'}
  ]
},
en:{
  sub:'Senegal assistant',ph:'Ask a question…',send:'Send',
  welcome:'Hi, I am Teranga AI. What do you want to know about Senegal?',
  timeout:'Timed out. Try again.',rateLimit:'Too many requests right now. Try again in a few minutes.',err:'Service unavailable.',
  searching:'Looking for up-to-date information…',
  vOn:'Auto voice on',vOff:'Auto voice off',listen:'Listen',copy:'Copy',copied:'Copied',
  share:'Share',stop:'Stop',retry:'Retry',resetAsk:'Clear the conversation?',skip:'Skip to content',
  sources:'Sources',copyLink:'Copy link',feedback:'Give feedback',linkCopied:'Link copied',
  shareText:'Teranga AI — Senegal assistant (French, English, Wolof). Weather, taxi, visa, food:',
  install:'Install app',navHome:'Home',navPlaces:'Places',navTrip:'Trip',navSos:'Emergency',
  heroTitle:'A question about Senegal?',whoTitle:'I am…',topicsTitle:'Quick topics',topicQs:'{t}: common questions',discoverTitle:'Discover',allPlaces:'All places',regionOf:'{r} region',heroPh:'E.g. How do I renew my ID card?',planTitle:'Plan my trip',planHint:'A day-by-day plan in 1 minute',appTitle:'Get the Android app',appHint:'APK or Google Play · become a tester',cvTitle:'Free CV builder (in French)',cvHint:'For jobs in Senegal · ready as a PDF',
  journeyTravel:'Travel Senegal',journeyTravelHint:'Explore and plan',journeyProject:'My project',journeyProjectHint:'Youth · idea → income',journeyDiscover:'Discover Senegal',journeyDiscoverHint:'Culture, history, food',journeyChat:'Teranga Assistant',journeyChatHint:'Ask a question',
  heroText:'Daily life, paperwork, health, money, culture, travel — all your questions about Senegal.',
  hint:'Live answers · Enter to send',
  hintTouch:'Live answers',
  cards:[
    {q:'What is the weather like in Dakar today?',t:'Dakar weather',d:'Sky, heat and wind today'},
    {q:'Tell me about Goree Island and the House of Slaves.',t:'Goree',d:'History and photo'},
    {q:'Briefly tell the history of Dakar and show the city.',t:'Dakar history',d:'City, origin, photo'},
    {q:'What are the regional food specialties across Senegal?',t:'Specialties',d:'Dishes from North, Center, Casamance'},
    {q:'Where should I eat in Dakar by area: Plateau, Medina, Almadies, Ngor, Ouakam?',t:'Where to eat',d:'Neighborhood, beach or market'},
    {q:'Explain the geography of Senegal: regions, main cities and Casamance.',t:'Regions',d:'14 regions and main cities'}
  ]
},
wo:{
  sub:'Assistant Senegaal',ph:'Laajal…',send:'Yónnee',
  welcome:'Salaam, maa ngi doon Teranga AI. Lan nga bëgg xam ci Senegaal?',
  timeout:'Dafa yàgg. Jéemaatal.',rateLimit:'Dañoo bari laaj léegi. Jéemaatal ci kanam.',err:'Service bañ na.',
  vOn:'Baat auto on',vOff:'Baat auto off',listen:'Dégg',copy:'Koppi',copied:'Koppi na',
  share:'Séddoo',stop:'Taxal',retry:'Jéemaatal',resetAsk:'Dindi waxtaan wi?',
  sources:'Téere',copyLink:'Koppi lien',linkCopied:'Lien koppi na',
  shareText:'Teranga AI — assistant Senegaal (français, anglais, wolof). Tàkk-tàkk, taksi, visa, ñam :',
  install:'Yebal app bi',navHome:'Accueil',navPlaces:'Lieux',navTrip:'Tukki',navSos:'Urgences',
  journeyTravel:'Tukki ci Senegaal',journeyTravelHint:'Seet ak waajal',journeyProject:'Sama projet',journeyProjectHint:'Xale yi · xalaat → xaalis',journeyDiscover:'Xam Senegaal',journeyDiscoverHint:'Aada, taarix, ñam',journeyChat:'Assistant Teranga',journeyChatHint:'Laaj benn mbir',
  heroTitle:'Sa ndimbal ci Senegaal.',
  heroText:'Taw, taksi, ñam, aada ak dund — jaabaw yu leer, te du sos lu dul dëgg.',
  hint:'Tontu ci kaw · Enter ngir yónnee',
  hintTouch:'Tontu ci kaw',
  cards:[
    {q:"Lan mooy tàkk-tàkk Dakaar tey?",t:'Tàkk-tàkk',d:'Asamaan, tàngaay ak ngelaw'},
    {q:"Nettali Gorée ak Maison des Esclaves.",t:'Gorée',d:'Tàriix ak nataal'},
    {q:"Nettali ma taariixu Ndakaaru, te won ma dëkk bi.",t:'Tàriix Dakaar',d:'Dëkk, tàriix, nataal'},
    {q:'Ban ñam aju ci réegion yu Senegaal?',t:'Ñam réegion',d:'Nord, centre, Kasamans'},
    {q:'Fan laa wara lekk ci Dakaar: Plateau, Medina, Almadies, Ngor, Ouakam?',t:'Lekk',d:'Quartier, teex walla marché'},
    {q:'Won ma géographie Senegaal: régions, dëkk yu mag ak Kasamans.',t:'Réegion',d:'14 régions ak dëkk yu mag'}
  ]
},
ff:{
  sub:'Ballal Senegaal',ph:'Naamndu…',send:'Neldu',
  welcome:'Jam tan, miin woni Teranga AI. Hol ko njiɗɗaa anndude e Senegaal?',
  timeout:'Sahaa booyii. Fuɗɗit.',rateLimit:'Naamne ɗuuɗe jooni. Fuɗɗito caggal seeɗa.',err:'Sarwiis jaɓaani.',
  vOn:'Sawtu auto on',vOff:'Sawtu auto off',listen:'Heɗo',copy:'Natal',copied:'Natalaa',
  share:'Lollin',stop:'Dartin',retry:'Fuɗɗit',resetAsk:'Momtu yeewtere nde?',
  sources:'Iwdiiji',copyLink:'Natal jokkol',linkCopied:'Jokkol nataa',
  shareText:'Teranga AI — ballal Senegaal (farayse, english, wolof).',
  install:'Aaf app',navHome:'Jaɓɓorgo',navPlaces:'Lieux',navTrip:'Yahdu',navSos:'Urgences',
  journeyTravel:'Yahrude e Senegaal',journeyTravelHint:'Yiytu e waajta',journeyProject:'Projet am',journeyProjectHint:'Sukaaɓe · miijo → ceede',journeyDiscover:'Anndu Senegaal',journeyDiscoverHint:'Aada, taarik, ñaamdu',journeyChat:'Ballal Teranga',journeyChatHint:'Naamnu ɗum',
  heroTitle:'Ballal maa e Senegaal.',
  heroText:'Kaanawol, taksi, ñaamdu, aada e dund — jaabawol ɗoɗɗo, wonaa ɗum fefindaa.',
  hint:'Jaabawol e sahaa. Sawtu nde ɓadiima pulaar.',
  hintTouch:'Jaabawol e sahaa. Sawtu ɓadiima.',
  cards:[
    {q:'Hol kaanawol Dakaar hannde?',t:'Kaanawol',d:'Dakaar hannde'},
    {q:'Haal Gorée e Maison des Esclaves.',t:'Gorée',d:'Aada e natal'},
    {q:'Hol ñaamdu Dakaar e diiwe: Plateau, Medina, Almadies, Ngor, Ouakam?',t:'Ñaamdu',d:'Diiwal, geec walla luumo'},
    {q:'Hol geografi Senegaal: diiwe, gure mawɗe e Kasamans?',t:'Diiwe',d:'Diiwe 14 e gure'},
    {q:'Haal Aada Dakaar e hollu wuro ngo.',t:'Aada Dakaar',d:'Wuro, aada, natal'},
    {q:'Hol ñaamdu diiwe Senegaal kala?',t:'Ñaamdu diiwe',d:'Fuuta, hakkunde, Kasamans'}
  ]
}
};
const voiceMap={fr:'fr-FR',en:'en-US',wo:'wo-SN',ff:'fr-FR'};
const AUDIENCE_EXTRA={
fr:{
 resident:[['Vie quotidienne','Aide-moi à gérer ma vie quotidienne au Sénégal : transport, démarches, paiements et services.'],['Démarches','Quelles démarches administratives dois-je vérifier pour ma situation au Sénégal ?'],['Budget maison','Aide-moi à organiser mon budget mensuel en FCFA.'],['Services locaux','Comment trouver les bons services dans mon quartier ?']],
 diaspora:[['Préparer mon retour','Je prépare un séjour ou un retour au Sénégal : aide-moi à organiser les priorités.'],['Maison & famille','Quelles choses dois-je prévoir pour gérer une maison ou aider ma famille au Sénégal ?'],['Argent à distance','Comment organiser mes transferts et dépenses au Sénégal en limitant les frais ?'],['Investir','Quelles informations dois-je vérifier avant un projet ou un investissement au Sénégal ?']]
},
en:{
 resident:[['Daily life','Help me manage daily life in Senegal: transport, paperwork, payments and services.'],['Paperwork','Which administrative requirements should I verify for my situation in Senegal?'],['Home budget','Help me organize my monthly budget in CFA francs.'],['Local services','How can I find the right services in my area?']],
 diaspora:[['Plan my return','I am preparing a stay or return to Senegal. Help me organize the priorities.'],['Home & family','What should I plan for managing a home or helping family in Senegal?'],['Money from abroad','How can I organize transfers and spending in Senegal while limiting fees?'],['Investing','What should I verify before a project or investment in Senegal?']]
},
wo:{
 resident:[['Dund','Jàppale ma doxal dund bés bu nekk ci Senegaal: yoon, formalité, fey ak services.'],['Formalité','Yan formalité laa wara seet ngir sama situation ci Senegaal?'],['Budget kër','Jàppale ma tëral sama budget weer ci CFA.'],['Services','Naka laa mëna gis services yi ci sama quartier?']],
 diaspora:[['Waxtu dellusi','Maa ngi waajal tukki walla dellusi Senegaal; jàppale ma defar yi ëpp solo.'],['Kër ak waa kër','Lan laa wara waajal ngir sama kër walla dimbali sama waa kër ci Senegaal?'],['Xaalis dale biti','Naka laa mëna tëral yónnee xaalis ak dépense ci Senegaal te moytu frais?'],['Investir','Yan mbir laa wara seet bala ma tàmbali projet walla investissement ci Senegaal?']]
},
ff:{
 resident:[['Dundugol','Wallu-mi e doxude dund bés e Senegaal: laawol, formalité, feyde e sarwiis.'],['Formalité','Hol formalité mi wara ƴeewta ngam xaalis am e Senegaal?'],['Budget suudu','Wallu-mi feewtude budget am e CFA e yontere.'],['Sarwiis','No mi yiyirta sarwiis ɗe moƴƴi e quartier am?']],
 diaspora:[['Waajta ruttorde','Mi waajtii yahdugol walla ruttorde e Senegaal; wallu-mi feewtude ko ɓuri nafde.'],['Suudu e ɓeyngu','Hol ko mi waajta ngam suudu walla wallude ɓeyngu am e Senegaal?'],['Ceede daga ley','No mi doxirta yónnude ceede e dépense e Senegaal, ngam faamde frais?'],['Investir','Hol ko mi ƴeewta hade mi fuɗɗa projet walla investissement e Senegaal?']]
}
};
const MONEY_SIM={
fr:{
tourist:[['Argent & change',"Convertis mon argent en FCFA et explique-moi les frais à prévoir."],['SIM & Internet',"Quelle SIM ou eSIM choisir au Sénégal pour un séjour touristique ?"]],
merchant:[['Change & frais',"Comment gérer les paiements en FCFA, le change et les frais pour mon activité ?"]]
},
en:{
tourist:[['Money & exchange','Convert my money to CFA francs and explain the fees I should expect.'],['SIM & internet','Which SIM or eSIM should I choose for a tourist stay in Senegal?']],
merchant:[['Exchange & fees','How should I manage CFA payments, exchange and fees for my business?']]
},
wo:{
tourist:[['Xaalis & change',"Naka laa mëna soppi sama xaalis ci CFA, te lan mooy frais yi?"],['SIM & Internet',"Ban SIM walla eSIM laa wara jënd ci Senegaal ngir tukki?"]],
merchant:[['Change & frais',"Naka laa wara doxal fey ci CFA, change ak frais ci sama liggéey?"]]
},
ff:{
tourist:[['Ceede e change','No mi waylirta ceede am e CFA, e hol frais mi heftina?'],['SIM e Internet','Hol SIM walla eSIM mi waawi moƴƴude ngam yahdugol e Senegaal?']],
merchant:[['Change e frais','No mi doxirta feyde e CFA, change e frais e golle am?']]
}
};
const FX_CACHE={EUR:655.957,USD:577.070,GBP:762.860};
let fxRates={...FX_CACHE};
function formatCfa(v){return new Intl.NumberFormat(lang==='en'?'en-US':'fr-FR',{maximumFractionDigits:0}).format(Math.round(v))+' FCFA';}
function updateFx(){
  const amount=Math.max(0,Number(String($('fxAmount').value).replace(',','.'))||0);
  const from=$('fxFrom').value;
  $('fxResult').textContent=formatCfa(amount*(fxRates[from]||FX_CACHE[from]||655.957));
}
function formatFxDate(value){
  if(!value)return '';
  const date=new Date(value);
  if(Number.isNaN(date.getTime()))return '';
  try{
    return new Intl.DateTimeFormat(
      lang==='en'?'en-US':lang==='wo'?'wo':lang==='ff'?'ff':'fr-FR',
      {weekday:'long',day:'numeric',month:'long',year:'numeric'}
    ).format(date);
  }catch(_){
    return date.toLocaleDateString();
  }
}
async function loadFx(){
  try{
    const res=await fetch('/exchange-rates',{cache:'no-store',signal:timeoutSignal(15000)});
    if(res.ok){
      const data=await res.json();
      if(data.rates&&typeof data.rates==='object')fxRates={...fxRates,...data.rates};
      const ref=data.date?('Taux de référence du '+data.date):(data.live===false?(lang==='en'?'Indicative rate (BCEAO unavailable)':'Taux indicatif (BCEAO indisponible)'):'Taux de référence BCEAO');
      const checked=formatFxDate(data.checked_at);
      $('fxUpdated').textContent=checked
        ? (lang==='en' ? ref.replace('Taux de référence du ','Reference rate ')+' · checked '+checked
          : lang==='wo' ? ref+' · seet '+checked
          : lang==='ff' ? ref+' · ƴeewtaa '+checked
          : ref+' · vérifié '+checked)
        : ref;
    }else if(res.status===429){
      const waitSeconds=Math.min(300,Math.max(1,Number.parseInt(res.headers.get('Retry-After')||'0',10)||15));
      $('fxUpdated').textContent=lang==='en'
        ? 'Too many requests · retry in '+waitSeconds+'s'
        : lang==='wo'
          ? 'Demaal bu bare · dellusi ci '+waitSeconds+'s'
          : lang==='ff'
            ? 'Ɓeydugol ɗaɓɓitanɗe · fuɗɗito e '+waitSeconds+'s'
            : 'Trop de demandes · réessaie dans '+waitSeconds+' s';
    }
  }catch(_){}
  updateFx();
}
$('fxAmount').addEventListener('input',updateFx);$('fxFrom').addEventListener('change',updateFx);
setInterval(loadFx,10*60*1000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')loadFx();});
const AUDIENCE={
fr:{
 general:[['Voyage',"Que faire au Sénégal en une semaine ?"],['Argent',"Combien font 100 euros en FCFA ?"],['Santé',"Où trouver une pharmacie de garde ?"],['Arnaques',"On m'a arnaqué sur Wave, que faire ?"]],
 tourist:[['Visite guidée',"Sois mon guide : raconte-moi l'histoire de Gorée et ce qu'il faut y voir."],['Négocier au marché',"Comment négocier au marché Sandaga ? Donne-moi la méthode et les phrases utiles en wolof."],['Météo & tenue',"Quel temps fait-il à Dakar aujourd'hui et comment m'habiller ?"],['Itinéraire',"Comment aller de l'aéroport AIBD à mon hôtel et combien prévoir ?"],['Budget',"Quel budget prévoir par jour au Sénégal ?"],['Sécurité pratique',"Quels conseils pratiques pour visiter Dakar, Gorée et la Petite Côte ?"],['À manger',"Que goûter au Sénégal et où chercher ces plats ?"],['Phrases',"Donne-moi quelques phrases utiles en wolof pour voyager."]],
 merchant:[['Prix & marge',"Aide-moi à fixer le prix de mon produit et ma marge."],['Vendre en ligne',"Comment présenter mes produits et vendre en ligne au Sénégal ?"],['WhatsApp Business',"Comment organiser mes commandes clients avec WhatsApp ?"],['Paiement',"Quels moyens de paiement utiliser pour encaisser mes clients ?"],['Stock',"Aide-moi à organiser mon stock et éviter les ruptures."],['Client étranger',"Comment accueillir et vendre à un client touristique étranger ?"]]
},
en:{
 general:[['Travel',"What can I do in Senegal in one week?"],['Money',"How much is 100 euros in CFA francs?"],['Health',"Where can I find an on-duty pharmacy?"],['Scams',"I was scammed on Wave, what should I do?"]],
 tourist:[['Guided tour','Be my guide: tell me the history of Gorée and what to see there.'],['Market bargaining','How do I bargain at Sandaga market? Give me the method and useful Wolof phrases.'],['Weather & packing','What is the weather like in Dakar today and what should I pack?'],['Getting around','How do I get from AIBD airport to my hotel and what should I budget?'],['Daily budget','What daily budget should I plan for Senegal?'],['Practical safety','What practical tips should I know for visiting Dakar, Goree and Petite Cote?'],['Food','What Senegalese dishes should I try and where can I look for them?'],['Useful Wolof','Give me useful Wolof phrases for travelling.']],
 merchant:[['Pricing & margin','Help me set a price and margin for my product.'],['Sell online','How can I present and sell my products online in Senegal?'],['WhatsApp Business','How can I organize customer orders with WhatsApp?'],['Payments','What payment methods can I use to collect customer payments?'],['Stock','Help me organize stock and avoid running out.'],['Foreign customers','How can I welcome and sell to a foreign tourist customer?']]
},
wo:{
 general:[['Formalité','Yan formalité laa wara seet ngir sama situation ci Senegaal?'],['Dund','Jàppale ma doxal dund bés bu nekk ci Senegaal: yoon, formalité, fey ak services.'],['Xaalis dale biti','Naka laa mëna tëral yónnee xaalis ak dépense ci Senegaal te moytu frais?'],['Ñam',"Yan ñam yu Senegaal laa wara jéem, te fan laa leen mëna gis?"],['Tàkk-tàkk ak yére',"Lan mooy tàkk-tàkk Dakar tey, te ban yére laa wara sol?"],['Budget kër','Jàppale ma tëral sama budget weer ci CFA.'],['Jaay online',"Naka laa mëna wone te jaay sama produit online ci Senegaal?"],['Wolof',"Jox ma ay wax yu am solo ci Wolof ngir tukki."]],
 tourist:[['Guide',"Sois mon guide : raconte-moi l'histoire de Gorée et ce qu'il faut y voir."],['Waxaale njëg',"Comment négocier au marché Sandaga ? Donne-moi la méthode et les phrases utiles en wolof."],['Tàkk-tàkk ak yére',"Lan mooy tàkk-tàkk Dakar tey, te ban yére laa wara sol?"],['Yoon',"Naka laa dem AIBD ba sama hôtel, te ñaata laa wara def budget?"],['Budget',"Ñaata laa wara def budget bés bu nekk ci Senegaal?"],['Jëfandikoo',"Yan ndigal yu am solo laa wara xam ngir visiter Dakar ak Gorée?"],['Ñam',"Yan ñam yu Senegaal laa wara jéem, te fan laa leen mëna gis?"],['Wolof',"Jox ma ay wax yu am solo ci Wolof ngir tukki."]],
 merchant:[['Njëg ak marge',"Jàppale ma defar njëg ak marge ci sama produit."],['Jaay online',"Naka laa mëna wone te jaay sama produit online ci Senegaal?"],['WhatsApp',"Naka laa mëna tëral commande yi ci WhatsApp?"],['Fey',"Yan yoon yu fey laa mëna jëfandikoo ngir sama clients?"],['Stock',"Jàppale ma tëral stock bi te moytu rupture."],['Client toubab',"Naka laa mëna dalal te jaay ak client turist bu jóge biti?"]]
},
ff:{
 general:[['Formalité','Hol formalité mi wara ƴeewta ngam xaalis am e Senegaal?'],['Dundugol','Wallu-mi e doxude dund bés e Senegaal: laawol, formalité, feyde e sarwiis.'],['Ceede daga ley','No mi doxirta yónnude ceede e dépense e Senegaal, ngam faamde frais?'],['Ñaamdu','Hol ñaamdu Senegaal mi ƴeewta, e hol mi yiyta ɗum?'],['Kaanawol e cuɓgol','Hol kaanawol Dakar hannde, hol cuɓgol mi waɗa?'],['Budget suudu','Wallu-mi feewtude budget am e CFA e yontere.'],['Jaaygol online','No mi hollirta e jaayata ko mi jogii online e Senegaal?'],['Wolof','Hokku-mi konngi Wolof ɗi nafata ngam yahrude.']],
 tourist:[['Guide',"Sois mon guide : raconte-moi l'histoire de Gorée et ce qu'il faut y voir."],['Marché',"Comment négocier au marché Sandaga ? Donne-moi la méthode et les phrases utiles en wolof."],['Kaanawol e cuɓgol','Hol kaanawol Dakar hannde, hol cuɓgol mi waɗa?'],['Laawol','No mbaydi mi AIBD haa hôtel am, e hol ko mi heftin e budget?'],['Budget','Hol budget mi waɗa ñalawma e Senegaal?'],['Jokkondiral','Hol cuɓe mawɗe mi anndu ngam yahrude Dakar e Gorée?'],['Ñaamdu','Hol ñaamdu Senegaal mi ƴeewta, e hol mi yiyta ɗum?'],['Wolof','Hokku-mi konngi Wolof ɗi nafata ngam yahrude.']],
 merchant:[['Ndeeƴre e marge','Wallu-mi waɗde ndeeƴre e marge ngam ko mi jaayata.'],['Jaaygol online','No mi hollirta e jaayata ko mi jogii online e Senegaal?'],['WhatsApp','No mi waɗirta commandi kliyanji e WhatsApp?'],['Feyde','Hol laawol feyde mi waawi huutoraade e kliyanji am?'],['Stock','Wallu-mi feewtude stock am, ngam alaa rupture.'],['Kliyan yahrude','No mi jaɓirta e jaayirta e kliyan turistowo jogiiɗo e ley?']]
}
};
// « Tout le Sénégal » par défaut : sans profil choisi, Teranga répond à toute question, pas seulement au voyage.
let audience=storageGet('teranga-audience','general');
// Une valeur périmée ou altérée du stockage ne doit ni vider les suggestions ni partir telle quelle au serveur.
if(!['general','tourist','resident','diaspora','merchant'].includes(audience))audience='general';
const audienceContext={
 tourist:{
  fr:"Profil actif : touriste. Oriente prioritairement vers des réponses pratiques pour voyager : déplacements, budget indicatif, horaires à vérifier, sécurité pratique, culture, nourriture, langues utiles et expériences. Signale les informations qui changent et propose des étapes concrètes.",
  en:"Active profile: tourist. Prioritize practical travel help: transport, indicative budgets, schedules to verify, practical safety, culture, food, useful languages and experiences. Flag changing information and give concrete next steps.",
  wo:"Profil bi mooy tukki. Jox ndimbal bu jëm ci yoon, budget, waxtu yu wara ñu seet, aar, aada, ñam ak wax yu am solo. Wax lu mëna soppi, te jox jéego yu leer.",
  ff:"Profil ngol yahduɗo. Hokkude ballal e laawol, budget, waqtuji, kisal, aada, ñaamdu e konngi nafata. Hollu ko waawi waylude, tee hokku peeje ɗeŋngal."
 },
 resident:{
  fr:"Profil actif : résident. Oriente vers la vie quotidienne au Sénégal : démarches, services, transport, budget, paiements et informations locales à vérifier.",
  en:"Active profile: resident. Prioritize daily life in Senegal: paperwork, services, transport, budgets, payments and local information to verify.",
  wo:"Profil bi mooy dëkkkat. Jox ndimbal ci dund bés bu nekk, formalité, services, yoon, budget ak fey.",
  ff:"Profil ngol moƴƴi e ley. Hokkude ballal e dund bés bu nekk, formalités, services, laawol, budget e feyde."
 },
 diaspora:{
  fr:"Profil actif : diaspora. Oriente vers la préparation de séjours et retours, la gestion à distance, la famille, les dépenses, les démarches et les projets au Sénégal. Distingue toujours les informations indicatives des règles ou tarifs à vérifier.",
  en:"Active profile: diaspora. Prioritize preparing stays and returns, remote management, family, spending, paperwork and projects in Senegal. Clearly distinguish indicative information from rules or fees that should be verified.",
  wo:"Profil bi mooy diaspora. Jox ndimbal ci waajal tukki walla dellu, doxal daga woɗnde, ɓeyngu, dépense, formalité ak projet ci Senegaal. Seetal lu wara ƴeewte.",
  ff:"Profil ngol moƴƴi e diaspora. Hokkude ballal e waajtagol yahdugol walla artugol, doxal daga woɗnde, ɓeyngu, ceede, formalités e projette e Senegaal."
 },
 merchant:{
  fr:"Profil actif : commerçant. Oriente prioritairement vers des réponses utiles à une petite activité au Sénégal : prix et marge, offre, clientèle, vente en ligne, WhatsApp, paiements, stock, livraison, formalités et accueil des touristes. Donne des méthodes simples, des exemples chiffrés clairement présentés comme indicatifs et vérifie les règles ou tarifs actuels si nécessaire.",
  en:"Active profile: merchant. Prioritize practical help for a small business in Senegal: pricing and margins, offers, customers, online sales, WhatsApp, payments, stock, delivery, formalities and serving tourists. Give simple methods, clearly label example figures as indicative, and verify current rules or fees when needed.",
  wo:"Profil bi mooy jaaykat. Jox ndimbal bu jëm ci njëg ak marge, clients, jaay online, WhatsApp, fey, stock, livraison, formalités ak accueil turist yi. Jëfandikoo yoon yu yomb, te bu amee xaalis wax ne misaal la; seet lu bees bu ko soxla.",
  ff:"Profil ngol jaaytoowo. Hokkude ballal e ndeeƴre e marge, clients, jaaygol online, WhatsApp, feyde, stock, yahrude e formalités, e jaɓɓugol yahduɓe. Huutoro laawol hoyre, hollu misaaliji ceede ko misaal tan, tee ƴeewto ko hesɗi so ina waɗi."
 }
};

// Une icône fixe par bouton (même ordre dans toutes les langues) : deviner l'icône
// d'après le titre traduit donnait des doublons et des erreurs selon la langue.
const AUDIENCE_ICONS={
 general:['doc','people','exchange','route','safety','home','culture','shop','guide','chat'],
 tourist:['guide','market','weather','route','money','safety','food','chat','exchange','wifi'],
 resident:['home','doc','money','place'],
 diaspora:['route','home','exchange','invest'],
 merchant:['tag','shop','chat','pay','stock','people','exchange']
};
// « Tout le Sénégal » en français et en anglais : quatre thèmes depuis le 10 novembre 2026, réordonnés. L'icône suit le
// thème (relecture Codex de #597) ; les listes en wolof et en pulaar gardent l'ordre de AUDIENCE_ICONS.general.
const GENERAL_ICONS={Voyage:'route',Travel:'route',Argent:'exchange',Money:'exchange',Santé:'people',Health:'people',
  Arnaques:'safety',Scams:'safety'};
// Thèmes rapides de « Tout le Sénégal » (V5) : trois questions fréquentes par thème, la première est celle que le
// thème posait avant. Français et anglais seulement : en wolof, le thème pose directement sa question (pas de
// traduction inventée).
const THEME_QS={
fr:{
 'Santé':["Où trouver une pharmacie de garde ?","Comment se protéger du paludisme ?","C'est quoi la CMU ?"],
 'Argent':["Combien font 100 euros en FCFA ?","J'ai reçu de l'argent par erreur, que faire ?","Comment comparer deux transferts d'argent ?"],
 'Voyage':["Que faire au Sénégal en une semaine ?","Faut-il un visa pour le Sénégal ?","Quelle est la meilleure saison pour visiter le Sénégal ?"],
 'Arnaques':["On m'a arnaqué sur Wave, que faire ?","« Voici mon nouveau numéro » : est-ce une arnaque ?","Comment protéger mon code secret Wave ou Orange Money ?"]
},
en:{
 'Health':["Where can I find an on-duty pharmacy?","How do I protect myself from malaria?","What is the CMU health coverage?"],
 'Money':["How much is 100 euros in CFA francs?","I received money by mistake, what should I do?","How do I compare two money transfers?"],
 'Travel':["What can I do in Senegal in one week?","Do I need a visa for Senegal?","When is the best time to visit Senegal?"],
 'Scams':["I was scammed on Wave, what should I do?","“This is my new number”: is it a scam?","How do I protect my Wave or Orange Money PIN?"]
}
};
const THEME_QS_ARROW='<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function closeThemeQs(){
  const panel=$('themeQs');if(panel)panel.hidden=true;
  document.querySelectorAll('#heroChips [aria-expanded="true"]').forEach(b=>b.setAttribute('aria-expanded','false'));
}
function toggleThemeQs(chip){
  const wasOpen=chip.getAttribute('aria-expanded')==='true';
  closeThemeQs();
  const qs=(THEME_QS[lang]||{})[chip.dataset.topic];
  if(wasOpen||!qs)return;
  const t=T[lang];
  $('themeQsTitle').textContent=(t.topicQs||T.fr.topicQs).replace('{t}',chip.dataset.topic);
  $('themeQsList').replaceChildren(...qs.map(q=>{const b=document.createElement('button');b.type='button';b.dataset.q=q;
    const span=document.createElement('span');span.textContent=q;b.append(span);b.insertAdjacentHTML('beforeend',THEME_QS_ARROW);return b;}));
  chip.setAttribute('aria-expanded','true');
  $('themeQs').hidden=false;
  // Sous les thèmes, le panneau peut tomber sous la barre d'onglets : il remonte juste assez pour être lu.
  const calme=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  $('themeQs').scrollIntoView({block:'nearest',behavior:calme?'auto':'smooth'});
}
function renderAudience(){
  const t=T[lang], a=AUDIENCE[lang]||AUDIENCE.fr;
  const generalLabels=lang==='en'?['All of Senegal','Any question']:lang==='wo'?['Ñépp','Laaj lépp']:['Tout le Sénégal','Toutes tes questions'];
  $('audienceGeneral').textContent=generalLabels[0];$('audienceGeneralHint').textContent=generalLabels[1];
  const labels=lang==='fr'?['Touriste','Voyager facilement','Résident','Vivre au Sénégal','Diaspora','Préparer et gérer à distance','Commerçant','Vendre et travailler']:lang==='en'?['Tourist','Travel easily','Resident','Live in Senegal','Diaspora','Plan and manage remotely','Merchant','Sell and work']:lang==='wo'?['Tukki','Dem ak yomb','Dundkat','Dund ci Senegaal','Diaspora','Waajal ak doxal ci sore','Jaaykat','Jaay ak liggéey']:['Yahduɗo','Yahrude e hoyre','Dunndotoowo','Dund e Senegaal','Diaspora','Waajta e doxal daga woɗnde','Jaaytoowo','Jaayde e golle'];
  $('audienceTourist').textContent=labels[0];$('audienceTouristHint').textContent=labels[1];
  $('audienceResident').textContent=labels[2];$('audienceResidentHint').textContent=labels[3];
  $('audienceDiaspora').textContent=labels[4];$('audienceDiasporaHint').textContent=labels[5];
  $('audienceMerchant').textContent=labels[6];$('audienceMerchantHint').textContent=labels[7];
  document.querySelectorAll('.audience-btn').forEach(b=>{const on=b.dataset.audience===audience;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on?'true':'false');});
  const rows=[...(a[audience]||[]),...((AUDIENCE_EXTRA[lang]&&AUDIENCE_EXTRA[lang][audience])||[]),...((MONEY_SIM[lang]&&MONEY_SIM[lang][audience])||[])];
  const icons=AUDIENCE_ICONS[audience]||[];
  const cards=rows.map(([t,q],i)=>({t,q,d:'',icon:(audience==='general'&&GENERAL_ICONS[t])||icons[i]}));
  const frag=document.createDocumentFragment(),chips=document.createDocumentFragment();
  cards.forEach((c,i)=>{
    const card=document.createElement('button');card.className='card';card.type='button';card.dataset.q=c.q;card.setAttribute('aria-label',c.t);
    const ico=document.createElement('div');ico.className='ico';ico.innerHTML=(c.icon&&CARD_ICONS[c.icon])||cardIcon(c.t);
    const b=document.createElement('b');b.textContent=c.t;card.append(ico,b);frag.appendChild(card);
    const chip=document.createElement('button');chip.type='button';chip.dataset.q=c.q;chip.textContent=c.t;chip.setAttribute('aria-label',c.t);chips.appendChild(chip);
  });
  $('cards').replaceChildren(frag);$('chips').replaceChildren(chips);
  const heroChips=$('heroChips');
  // Thèmes rapides (V5) : jusqu'à dix ; ceux de « Tout le Sénégal » ouvrent leurs questions fréquentes.
  const topicQs=audience==='general'?THEME_QS[lang]:null;
  if(heroChips)heroChips.replaceChildren(...cards.slice(0,4).map(c=>{const b=document.createElement('button');b.type='button';b.dataset.q=c.q;b.textContent=c.t;
    if(topicQs&&topicQs[c.t]){b.dataset.topic=c.t;b.setAttribute('aria-expanded','false');b.setAttribute('aria-controls','themeQs');}
    return b;}));
  closeThemeQs();
  $('audienceLabel').textContent=t.whoTitle||T.fr.whoTitle;
  $('topicsTitle').textContent=t.topicsTitle||T.fr.topicsTitle;
}

// ?lang=… (widget partenaire, pages en anglais) prime sur la langue mémorisée.
const urlParams=(()=>{try{return new URLSearchParams(location.search)}catch(_){return new URLSearchParams()}})();
let lang=['fr','en','wo','ff'].includes(urlParams.get('lang'))?urlParams.get('lang'):storageGet('teranga-lang','fr');
if(!T[lang])lang='fr';
let history=[], rec=null, listening=false, audio=null, autoVoice=storageGet('teranga-voice','1')!=='0', voiceConversation=false, voiceWaitingForAnswer=false, voiceSpeaking=false, voiceText='', inflight=null;
let persistTimer=0, scrollRaf=0, stickToBottom=true, lastLang='';
// Conversation neuve à chaque visite (demande du propriétaire, 5 nov. 2026) : gardée seulement dans l'onglet
// (sessionStorage) et 30 minutes après la dernière activité ; plus rien dans le téléphone (localStorage).
const CHAT_IDLE_MS=30*60*1000;
let lastActivity=Date.now();
// Logo Teranga (même dessin que l'en-tête) à la place de l'émoji 🌴.
const AVATAR_SVG='<svg viewBox="0 0 100 100" aria-hidden="true"><use href="#sn-logo"/></svg>'; // logo (baobab doré) dessiné une fois dans home.html (#sn-logo)
function cleanReply(text){
  // Conserver le code tel quel, y compris pendant la réception d'un bloc incomplet.
  const literals=[];
  return String(text||'')
    .replace(/\x00/g,'')
    .replace(/```([\s\S]*?)(?:```|$)|`([^`\n]+)`|https?:\/\/[^\s<>()\[\]]+/g,(match,block,inline)=>{
      const value=block===undefined?(inline??match):block.replace(/^[a-zA-Z0-9_+#.-]*[ \t]*\r?\n/,'').replace(/\r?\n$/,'');
      literals.push(value);
      return '\x00'+(literals.length-1)+'\x00';
    })
    .replace(/\*\*([^*]+)\*\*/g,'$1')
    .replace(/__([^_]+)__/g,'$1')
    .replace(/(^|\s)\*(?!\s)([^*\n]*[^\s*])\*(?=\s|$|[.,;!?])/g,'$1$2')
    .replace(/\*\*/g,'')
    .replace(/__/g,'')
    .replace(/^#{1,6}\s+/gm,'')
    .replace(/^\s*[-*•]\s+/gm,'• ')
    .replace(/\n{3,}/g,'\n\n')
    .trim()
    .replace(/\x00(\d+)\x00/g,(_,index)=>literals[Number(index)]);
}
function cookie(name){
  const m=document.cookie.match(new RegExp('(?:^|; )'+name+'=([^;]*)'));
  return m?decodeURIComponent(m[1]):'';
}
function headers(extra){
  return Object.assign({'Content-Type':'application/json','X-CSRF-Token':cookie('teranga_csrf')}, extra||{});
}
// Délai par défaut des requêtes sans signal : un serveur qui ne répond pas ne
// doit jamais laisser un bouton bloqué sur « Construction… ».
function timeoutSignal(ms){
  try{if(window.AbortSignal&&AbortSignal.timeout)return AbortSignal.timeout(ms);}catch(_){}
  const c=new AbortController();setTimeout(()=>c.abort(),ms);return c.signal;
}
function friendlyError(err){
  const name=err&&err.name;
  if(name==='TimeoutError'||name==='AbortError')return T[lang].timeout;
  if(!err||err instanceof TypeError||!err.message)return T[lang].err;
  return err.message;
}
async function refreshCsrf(){
  try{
    const res=await fetch('/csrf',{credentials:'same-origin',cache:'no-store',signal:timeoutSignal(10000)});
    const data=await res.json().catch(()=>({}));
    return data.token||cookie('teranga_csrf');
  }catch(e){return cookie('teranga_csrf');}
}
async function postJSON(url,body,extra,signal){
  signal=signal||timeoutSignal(45000);
  let res=await fetch(url,{method:'POST',headers:headers(extra),body,credentials:'same-origin',signal});
  if(res.status===403){
    const data=await res.clone().json().catch(()=>({}));
    if(String(data.error||'').includes('csrf')||String(data.error||'').includes('Jeton')){
      const token=await refreshCsrf();
      const retryExtra=Object.assign({},extra||{},token?{'X-CSRF-Token':token}:{});
      res=await fetch(url,{method:'POST',headers:headers(retryExtra),body,credentials:'same-origin',signal});
    }
  }
  return res;
}
function isTouch(){return window.matchMedia('(pointer:coarse)').matches;}
function setChatMode(on){
  document.body.classList.toggle('has-chat',on);
  hero.classList.toggle('is-hidden',on);
}
function hideHero(){setChatMode(true);}
function showHero(){setChatMode(false);}
function applyThemeColor(){
  $('themeColor').content=document.body.dataset.theme==='dark'?'#0b0d10':'#fbf8f1';
}
const THEME_LABELS={
  fr:{auto:'Thème : automatique (jour/nuit)',light:'Thème : clair',dark:'Thème : sombre'},
  en:{auto:'Theme: automatic (day/night)',light:'Theme: light',dark:'Theme: dark'}
};
const FETE_TEXT={
  fr:{independance:'🇸🇳 Bonne fête de l’Indépendance !',korite:'🌙 Korité bu neex !',tabaski:'🐑 Tabaski mubarak !',magal:'🕌 Bon Grand Magal de Touba !','nouvel-an':'✨ Bonne année !',
      joj:'JOJ Dakar 2026 : le guide pratique'},
  en:{independance:'🇸🇳 Happy Independence Day!',korite:'🌙 Eid Mubarak!',tabaski:'🐑 Tabaski Mubarak!',magal:'🕌 Blessed Grand Magal of Touba!','nouvel-an':'✨ Happy New Year!',
      joj:'Dakar 2026 Youth Olympics: guide (in French)'}
};
// JOJ Dakar 2026 : une carte (#jojCard) remplace le bandeau ; FETE_TEXT.joj devient son nom pour les lecteurs d'écran.
// Dates lues dans static/theme.js (seule copie, vérifiée contre services/events.py par tests/test_evenements_expires.py).
// La carte vit dans un <template> (#jojCardTpl) : hors des Jeux, son texte n'est pas dans la page.
const JOJ_RANGE=window.terangaTheme&&window.terangaTheme.range?window.terangaTheme.range('joj',2026):null;
const JOJ_START=JOJ_RANGE?new Date(JOJ_RANGE.start[0],JOJ_RANGE.start[1]-1,JOJ_RANGE.start[2]):null;
const JOJ_DAYS=JOJ_RANGE?JOJ_RANGE.days:0;
const JOJ_TEXT={
  fr:{kicker:'Jeux Olympiques de la Jeunesse',where:'31 oct. – 13 nov. · Dakar, Diamniadio, Saly',cta:'Le guide pratique',day:n=>'Jour '+n+' sur '+JOJ_DAYS},
  en:{kicker:'Youth Olympic Games',where:'31 Oct – 13 Nov · Dakar, Diamniadio, Saly',cta:'Guide (in French)',day:n=>'Day '+n+' of '+JOJ_DAYS}
};
// Jour des Jeux (1 à 14) à la date du visiteur, ou 0 en dehors (fête forcée par ?fete=joj).
function jojDay(date){
  if(!JOJ_START)return 0;
  const today=new Date(date.getFullYear(),date.getMonth(),date.getDate());
  const n=Math.round((today-JOJ_START)/86400000)+1;  // arrondi : un jour de changement d'heure dure 23 ou 25 h
  return n>=1&&n<=JOJ_DAYS?n:0;
}
// Ajoute la carte à la page (une seule fois) ; faux si le modèle manque.
function jojCard(){
  if($('jojCard'))return true;
  const tpl=$('jojCardTpl');
  if(!tpl||!tpl.content)return false;
  tpl.replaceWith(tpl.content.cloneNode(true));
  return !!$('jojCard');
}
function renderJojCard(){
  if(!jojCard())return false;
  const t=JOJ_TEXT[lang]||JOJ_TEXT.fr,n=jojDay(new Date());
  $('jojKicker').textContent=t.kicker;$('jojWhere').textContent=t.where;$('jojCta').textContent=t.cta;
  $('jojDay').textContent=n?t.day(n):'';
  $('jojCard').setAttribute('aria-label',(FETE_TEXT[lang]||FETE_TEXT.fr).joj+(n?' · '+t.day(n):''));
  return true;
}
function applyTheme(){
  const api=window.terangaTheme;
  const mode=api?api.readMode():(storageGet('teranga-theme','')||'auto');
  const theme=api?api.resolve(mode):(mode==='dark'?'dark':'light');
  document.body.dataset.theme=theme;
  document.body.dataset.themeMode=mode;
  const btn=$('themeBtn');
  if(btn){
    const labels=THEME_LABELS[lang]||THEME_LABELS.fr;
    btn.dataset.mode=mode;btn.title=labels[mode];btn.setAttribute('aria-label',labels[mode]);
  }
  applyThemeColor();
}
function applyFete(){
  const name=window.terangaTheme?window.terangaTheme.fete():'';
  const text=name&&((FETE_TEXT[lang]||FETE_TEXT.fr)[name]);
  const banner=$('feteBanner');
  // Carte JOJ introuvable (page ancienne en cache) : aucune fête plutôt qu'une carte vide.
  if(text&&(name!=='joj'||renderJojCard())){
    document.body.dataset.fete=name;
    banner.textContent=name==='joj'?'':text;
  }
  else{delete document.body.dataset.fete;banner.textContent='';}
}
function sharePayload(){
  const url=location.origin+'/';
  return {title:'Teranga AI',text:T[lang].shareText+' '+url,url};
}
function bindShare(){
  const p=sharePayload();
  const wa=$('waShare');
  if(wa)wa.href='https://wa.me/?text='+encodeURIComponent(p.text);
  const copy=$('copyLink');
  if(copy)copy.textContent=T[lang].copyLink;
  const feedback=$('feedbackLink');
  if(feedback)feedback.textContent=T[lang].feedback||T.fr.feedback;
  const inst=$('installBtn');
  if(inst)inst.textContent=T[lang].install;
}
async function shareApp(){
  const p=sharePayload();
  try{
    if(navigator.share){await navigator.share(p);return;}
  }catch(e){if(e&&e.name==='AbortError')return;}
  window.open('https://wa.me/?text='+encodeURIComponent(p.text),'_blank','noopener');
}
function nearBottom(){
  return stage.scrollHeight - stage.scrollTop - stage.clientHeight < 80;
}
function scrollStage(force){
  if(!force && !stickToBottom)return;
  if(scrollRaf)return;
  scrollRaf=requestAnimationFrame(()=>{
    scrollRaf=0;
    stage.scrollTop=stage.scrollHeight;
  });
}
function addMsg(role,text,opts){
  const row=document.createElement('div');
  row.className='msg '+role+((opts&&opts.animate&&!reduceMotion)?' is-new':'');
  if(role==='assistant'){
    const av=document.createElement('div');av.className='avatar';av.setAttribute('aria-hidden','true');av.innerHTML=AVATAR_SVG;row.appendChild(av);
  }
  const col=document.createElement('div');col.className='col';
  const b=document.createElement('div');b.className='bubble';
  b.appendChild(document.createTextNode(text||''));
  col.appendChild(b);row.appendChild(col);
  messages.appendChild(row);
  scrollStage(true);
  return {row,b,col};
}
function addActs(col,text,itineraryEdit,shareToken,question){
  const acts=document.createElement('div');acts.className='acts';
  // Signaler une réponse (exigé par Google Play pour les contenus générés par IA).
  const report=document.createElement('button');report.type='button';report.className='report';
  report.textContent=lang==='en'?'Report':'Signaler';
  report.title=lang==='en'?'Report an inappropriate or wrong answer':'Signaler une réponse inappropriée ou fausse';
  report.onclick=async()=>{
    if(report.disabled)return;
    if(!window.confirm(lang==='en'?'Report this answer as inappropriate or wrong?':'Signaler cette réponse comme inappropriée ou fausse ?'))return;
    report.disabled=true;
    try{
      if(!cookie('teranga_csrf'))await refreshCsrf();
      const res=await postJSON('/api/report',JSON.stringify({question:String(question||'').slice(0,500),reply:String(text||'').slice(0,1500),reason:'inappropriate'}));
      if(!res.ok)throw new Error('report');
      report.textContent=lang==='en'?'Reported ✓':'Signalé ✓';
    }catch(_){report.disabled=false;report.textContent=lang==='en'?'Retry report':'Réessayer';}
  };
  const listen=document.createElement('button');listen.type='button';listen.textContent=T[lang].listen;
  listen.onclick=()=>{
    // Deuxième appui pendant la lecture : arrêt immédiat.
    if(listen.dataset.speaking==='1'){stopSpeakingForListening();resetListenButton(listen);return;}
    speak(text,listen);
  };
  const copy=document.createElement('button');copy.type='button';copy.textContent=T[lang].copy;
  copy.onclick=async()=>{
    try{await navigator.clipboard.writeText(text);copy.textContent=T[lang].copied;setTimeout(()=>copy.textContent=T[lang].copy,1200);}catch(e){}
  };
  const share=document.createElement('button');share.type='button';share.textContent=T[lang].share;
  share.onclick=async()=>{
    try{
      // Lien signé par le serveur : la réponse partagée ne peut pas être falsifiée.
      const url=shareToken?location.origin+'/partage'+(lang==='en'?'?lang=en':'')+'#'+shareToken:'';
      if(navigator.share)await navigator.share(url?{title:'Teranga AI',url}:{title:'Teranga AI',text});
      else {await navigator.clipboard.writeText(url||text);share.textContent=T[lang].copied;setTimeout(()=>share.textContent=T[lang].share,1200);}
    }catch(e){}
  };
  if(itineraryEdit&&itineraryEdit.requires_confirmation){
    try{SS.setItem('teranga-trip-edit-proposal',JSON.stringify(itineraryEdit))}catch(_){}
    const edit=document.createElement('button');edit.type='button';edit.textContent=lang==="en"?"Review trip change":"Revoir la modification";
    edit.onclick=()=>{window.location.href="/trip-planner?lang="+encodeURIComponent(lang)+"&audience="+encodeURIComponent(audience)};
    acts.appendChild(edit);
  }
  if((SS.getItem("teranga-trip-context")||"").trim()){
    const planner=document.createElement("button");planner.type="button";planner.textContent=lang==="en"?"Adjust in Planner":"Ajuster dans le Planner";
    planner.onclick=()=>{window.location.href="/trip-planner?lang="+encodeURIComponent(lang)+"&audience="+encodeURIComponent(audience)};
    acts.appendChild(planner);
  }
  acts.append(listen,copy,share,report);col.appendChild(acts);
}
function addCityImage(col,image){
  const list=Array.isArray(image)?image:(image&&image.url?[image]:[]);
  const gallery=document.createElement('div');gallery.className='city-gallery';
  // Ignorer les anciennes vignettes externes lors de la restauration de l’historique.
  list.slice(0,8).forEach(item=>{
    if(!item||!item.url||item.credit==='Google Images')return;
    const box=document.createElement('figure');box.className='city-pic';
    const img=document.createElement('img');
    const proxy=item.display_url||('/image-proxy?url='+encodeURIComponent(item.url));
    img.src=proxy;img.alt=item.alt||'';img.loading='lazy';
    img.onerror=()=>{
      if(img.dataset.directFallback)return;
      img.dataset.directFallback='1';
      img.src=item.url;
    };
    box.append(img);gallery.appendChild(box);
  });
  if(gallery.children.length)col.appendChild(gallery);
}
// « Mon projet » intégré au chat : après une réponse sur un projet, un bouton
// construit le plan (étapes, progression, pistes) directement dans la conversation.
function addProjectOffer(col,idea){
  idea=String(idea||'').trim().slice(0,2000);
  if(!idea)return;
  const box=document.createElement('div');box.className='project-offer';
  const btn=document.createElement('button');btn.type='button';btn.className='project-offer-btn';
  const idle=lang==='en'?'Build my project plan':'Construire mon plan';
  btn.textContent=idle;
  const more=document.createElement('button');more.type='button';more.className='project-offer-more';
  more.textContent=lang==='en'?'Add budget, city…':'Préciser budget, ville…';
  more.onclick=()=>{const f=$('projectIdea');if(f)f.value=idea;openProjectModal();};
  const out=document.createElement('div');out.className='project-offer-result';
  btn.onclick=async()=>{
    if(btn.disabled)return;
    btn.disabled=true;btn.textContent=lang==='en'?'Building…':'Construction…';out.textContent='';
    try{
      if(!cookie('teranga_csrf'))await refreshCsrf();
      const res=await postJSON('/api/projects/plan',JSON.stringify({idea}));
      const data=await res.json().catch(()=>({}));
      if(!res.ok||!data.project)throw new Error(data.error||T[lang].err);
      renderInlineProject(out,data.project);
      btn.remove();more.remove();
      try{LS.setItem('teranga-project-last',JSON.stringify(data.project));}catch(_){}
    }catch(err){
      const p=document.createElement('p');p.className='project-error';p.textContent=friendlyError(err);out.replaceChildren(p);
      btn.disabled=false;btn.textContent=idle;
    }
  };
  box.append(btn,more,out);col.appendChild(box);
}
// Boutons de suite (version 9) : les 2 ou 3 suggestions que le serveur joint déjà à chaque réponse
// (`ux.followups`, services/intelligence.py). Un appui pose la suggestion comme nouvelle question, sauf
// « Préciser ma demande », qui remet le curseur dans la zone de saisie. Une seule rangée : sous la dernière réponse.
const FOLLOWUP_CLARIFY='Préciser ma demande';
// Page en anglais : libellés du serveur traduits ; un libellé inconnu n'a pas de bouton plutôt qu'un bouton en français.
const FOLLOWUP_EN={'Budget':'Budget','Transport':'Transport','Programme détaillé':'Detailed itinerary',
  'Itinéraire':'Route','Prix':'Prices','Alternative':'Alternatives','Options':'Options','Localiser':'Show on a map',
  "Plan d'action":'Action plan','Opportunités':'Opportunities','Offres':'Job offers','CV':'CV','Formations':'Courses',
  'Conditions':'Requirements',"Plan d'apprentissage":'Learning plan','Financement':'Funding','Comparer':'Compare',
  'Demain':'Tomorrow','Cette semaine':'This week','Prévisions':'Forecast','Plus de photos':'More photos',
  'Que voir ?':'What to see?','Préciser ma demande':'Refine my question','Que faire ensuite ?':'What next?'};
function followupLabel(item){
  if(lang!=='en')return item;  // wolof et pulaar : le français, comme le reste des textes non traduits
  const at=item.match(/^(.+?) à (.+)$/);  // « Prix à Dakar » → « Prices in Dakar »
  if(at&&FOLLOWUP_EN[at[1]])return FOLLOWUP_EN[at[1]]+' in '+at[2];
  return FOLLOWUP_EN[item]||'';
}
function clearFollowups(){document.querySelectorAll('.followups,.more-details').forEach(row=>row.remove());}
// « Plus de détails » (V5) : l'IA donne d'abord l'essentiel ; ce bouton envoie la question comme si on l'avait tapée.
// Wolof : libellé français en attendant la relecture du wolof par un locuteur natif (pas de traduction inventée).
function moreDetailsLabel(){return lang==='en'?'More details':'Plus de détails';}
// Les deux libellés : la langue peut changer entre la question et un rechargement.
function isMoreDetails(text){return text==='Plus de détails'||text==='More details';}
// Dernière vraie question (pas « Plus de détails ») : celle qu'on met sur l'image partagée.
function lastRealQuestion(){for(let i=history.length-1;i>=0;i--){const m=history[i];if(m&&m.role==='user'&&!isMoreDetails(m.content))return m.content;}return '';}
function addMoreDetails(col){
  const btn=document.createElement('button');btn.type='button';btn.className='more-details';btn.textContent=moreDetailsLabel();
  btn.onclick=()=>ask(moreDetailsLabel());
  answerRow(col).prepend(btn);
}
// Ligne sous la réponse : « Plus de détails » puis « Partager en image » (boutons de 44 px).
function answerRow(col){
  let row=col.querySelector(':scope > .answer-row');
  if(row)return row;
  row=document.createElement('div');row.className='answer-row';
  const bubble=col.querySelector('.bubble');  // juste sous la réponse, avant les boutons Écouter, Copier…
  if(bubble)bubble.after(row);else col.appendChild(row);
  return row;
}
// Partager une réponse en image (V5) : image 1080 × 1920 au format statut (WhatsApp, TikTok, Instagram), dessinée dans
// le téléphone avec la question, la réponse et teranga-ai.fr. Rien n'est envoyé au serveur, aucune bibliothèque.
// Wolof : textes français en attendant la relecture du wolof par un locuteur natif (pas de traduction inventée).
const SHARE_IMG_TXT={
  fr:{button:'Partager en image',share:'Partager',save:"Enregistrer l'image",close:'Fermer',bg:'Fond',nuit:'Nuit dorée',vert:'Vert',sable:'Sable',
    question:'QUESTION',source:'Réponse de Teranga AI, assistant IA',ask:'Pose ta question sur le Sénégal',more:'La suite sur teranga-ai.fr',
    note:"L'adresse teranga-ai.fr est sur l'image.",preview:"Aperçu de l'image à partager",text:'Pose ta question sur le Sénégal : https://teranga-ai.fr'},
  en:{button:'Share as image',share:'Share',save:'Save image',close:'Close',bg:'Background',nuit:'Golden night',vert:'Green',sable:'Sand',
    question:'QUESTION',source:'Answer from Teranga AI, an AI assistant',ask:'Ask your question about Senegal',more:'Read more on teranga-ai.fr',
    note:'The teranga-ai.fr address is on the image.',preview:'Preview of the image to share',text:'Ask your question about Senegal: https://teranga-ai.fr'}
};
function shareImgTxt(){return SHARE_IMG_TXT[lang]||SHARE_IMG_TXT.fr;}
const SHARE_IMG_FONDS={
  nuit:{bg:'#0b0d10',panel:'#14171c',ink:'#f5efe3',title:'#f6dfa8',gold:'#e8b04b',muted:'#a9a296',line:'rgba(232,176,75,.28)',pill:'#e8b04b',pillInk:'#0b0d10'},
  vert:{bg:'#0f6a43',panel:'#0b5636',ink:'#fff6dc',title:'#f5d58a',gold:'#f5d58a',muted:'rgba(255,246,220,.82)',line:'rgba(245,213,138,.36)',pill:'#f5d58a',pillInk:'#0b3d27'},
  sable:{bg:'#fbf8f1',panel:'#f1ead8',ink:'#14110d',title:'#14110d',gold:'#8a6100',muted:'#5e574b',line:'rgba(20,17,13,.16)',pill:'#14110d',pillInk:'#f5d58a'}
};
let shareImg=null,shareImgFond='nuit';
function addShareImage(col,question,answer){
  const btn=document.createElement('button');btn.type='button';btn.className='share-img-btn';btn.textContent=shareImgTxt().button;
  btn.onclick=()=>openShareImg(question,answer,btn);
  answerRow(col).appendChild(btn);
}
// Lignes d'un texte dans une largeur donnée ; au-delà de maxLines, la dernière ligne finit par « … ».
function shareImgLines(ctx,text,maxW,maxLines){
  const lines=[];
  for(const p of String(text||'').split(/\n+/)){
    let line='';
    for(let w of p.replace(/\s+/g,' ').trim().split(' ').filter(Boolean)){
      // Mot plus large que la ligne (un lien) : coupé en morceaux qui tiennent (relecture Gitar de #580).
      while(w.length>1&&ctx.measureText(w).width>maxW){
        let n=w.length-1;
        while(n>1&&ctx.measureText(w.slice(0,n)).width>maxW)n--;
        if(line){lines.push(line);line='';}
        lines.push(w.slice(0,n));w=w.slice(n);
      }
      const test=line?line+' '+w:w;
      if(line&&ctx.measureText(test).width>maxW){lines.push(line);line=w;}else line=test;
    }
    if(line)lines.push(line);
  }
  if(lines.length<=maxLines)return {lines,cut:false};
  const kept=lines.slice(0,maxLines);
  let last=kept[maxLines-1];
  while(last&&ctx.measureText(last+' …').width>maxW)last=last.includes(' ')?last.slice(0,last.lastIndexOf(' ')):last.slice(0,-1);
  kept[maxLines-1]=last+' …';
  return {lines:kept,cut:true};
}
function shareImgRound(ctx,x,y,w,h,r){ctx.beginPath();if(ctx.roundRect)ctx.roundRect(x,y,w,h,r);else ctx.rect(x,y,w,h);}
// Logo : les mêmes tracés que le baobab doré du site (#sn-logo dans home.html).
function shareImgLogo(ctx,x,y,size){
  ctx.save();ctx.translate(x,y);ctx.scale(size/100,size/100);
  ctx.fillStyle='#e8b04b';ctx.beginPath();ctx.arc(50,50,44,0,Math.PI*2);ctx.fill();
  ctx.fillStyle='#0b0d10';
  ctx.fill(new Path2D('M19.8 82 Q50 75 80.2 82 A44 44 0 0 1 19.8 82 Z'));
  ctx.fill(new Path2D('M37 85 Q44 72 43 57 L57 57 Q56 72 63 85 Z'));
  ctx.strokeStyle='#0b0d10';ctx.lineWidth=5.5;ctx.lineCap='round';ctx.lineJoin='round';
  ['M46 58 L36 46 L28 42','M36 46 L34 37','M50 57 L50 37','M50 45 L43 35','M50 43 L57 33','M54 58 L64 46 L72 42','M64 46 L66 37'].forEach(d=>ctx.stroke(new Path2D(d)));
  ctx.restore();
}
async function drawShareImage(question,answer,fond){
  const W=1080,H=1920,P=90,c=SHARE_IMG_FONDS[fond]||SHARE_IMG_FONDS.nuit,t=shareImgTxt();
  const display='"Bricolage Grotesque",system-ui,sans-serif',body='"Atkinson Hyperlegible",system-ui,sans-serif';
  try{await Promise.all(['700 64px '+display,'600 58px '+display,'400 46px '+body,'700 34px '+body].map(f=>document.fonts.load(f)));}catch(_){}
  const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle=c.bg;ctx.fillRect(0,0,W,H);
  ctx.strokeStyle=c.line;ctx.lineWidth=3;
  for(const r of [330,220]){ctx.beginPath();ctx.arc(W-30,30,r,0,Math.PI*2);ctx.stroke();}
  shareImgLogo(ctx,P,96,110);
  ctx.font='700 64px '+display;ctx.fillStyle=c.title;ctx.fillText('Teranga ',P+140,172);
  ctx.fillStyle=c.gold;ctx.fillText('AI',P+140+ctx.measureText('Teranga ').width,172);
  // Mesure d'abord (question, puis réponse dans la place qui reste), dessin ensuite : le bloc est centré entre le
  // logo et le pied, un peu plus haut que le milieu.
  const top=280,bottom=1500,footer=1560,pad=50,lh=66,x0=P-20,pw=W-2*P+40,inner=pw-2*pad,more=70;
  const q=String(question||'').trim();
  ctx.font='600 58px '+display;
  const ql=q?shareImgLines(ctx,lang==='en'?'“'+q+'”':'« '+q+' »',W-2*P,4).lines:[];
  const qh=q?60+ql.length*72+50:0;
  ctx.font='400 46px '+body;
  const room=bottom-top-qh-2*pad;
  let a=shareImgLines(ctx,answer,inner,Math.max(3,Math.floor(room/lh)));
  if(a.cut)a=shareImgLines(ctx,answer,inner,Math.max(3,Math.floor((room-more)/lh)));
  const ph=2*pad+a.lines.length*lh+(a.cut?more:0);
  let y=top+Math.max(0,Math.round((bottom-top-qh-ph)*0.42));
  if(q){
    ctx.font='700 34px '+body;ctx.fillStyle=c.gold;ctx.fillText(t.question,P,y+34);y+=60;
    ctx.font='600 58px '+display;ctx.fillStyle=c.ink;
    for(const l of ql){y+=72;ctx.fillText(l,P,y);}
    y+=50;
  }
  // La réponse, dans un panneau ; coupée proprement si elle ne tient pas.
  ctx.fillStyle=c.panel;shareImgRound(ctx,x0,y,pw,ph,40);ctx.fill();
  ctx.strokeStyle=c.line;ctx.lineWidth=2;ctx.stroke();
  ctx.font='400 46px '+body;ctx.fillStyle=c.ink;let ty=y+pad;
  for(const l of a.lines){ctx.fillText(l,x0+pad,ty+48);ty+=lh;}
  if(a.cut){ctx.font='700 38px '+body;ctx.fillStyle=c.gold;ctx.fillText(t.more,x0+pad,ty+52);}
  // Pied : d'où vient la réponse et l'adresse du site.
  ctx.strokeStyle=c.line;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(P,footer);ctx.lineTo(W-P,footer);ctx.stroke();
  ctx.font='400 32px '+body;ctx.fillStyle=c.muted;ctx.fillText(t.source,P,footer+64);
  ctx.font='400 38px '+body;ctx.fillText(t.ask,P,footer+150);
  ctx.font='700 78px '+display;ctx.fillStyle=c.ink;ctx.fillText('teranga-ai.fr',P,footer+245);
  const s=130,px=W-P-s,py=footer+130;
  ctx.fillStyle=c.pill;shareImgRound(ctx,px,py,s,s,34);ctx.fill();
  ctx.strokeStyle=c.pillInk;ctx.lineWidth=9;ctx.lineCap='round';ctx.lineJoin='round';
  ctx.beginPath();ctx.moveTo(px+38,py+s/2);ctx.lineTo(px+s-38,py+s/2);ctx.moveTo(px+s/2+6,py+36);ctx.lineTo(px+s-38,py+s/2);ctx.lineTo(px+s/2+6,py+s-36);ctx.stroke();
  return new Promise(ok=>canvas.toBlob(ok,'image/png'));
}
function shareImgDialog(){
  let d=$('shareImgDialog');
  if(d)return d;
  d=document.createElement('div');d.id='shareImgDialog';d.className='share-img';d.hidden=true;
  d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-labelledby','shareImgTitle');
  // Gabarit fixe (aucun texte venu de l'utilisateur ou de l'IA) ; les libellés sont posés en textContent.
  d.innerHTML='<div class="share-img-panel"><div class="share-img-head"><h2 id="shareImgTitle"></h2>'
    +'<button type="button" class="share-img-close" id="shareImgClose"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div>'
    +'<div class="share-img-frame"><img id="shareImgPreview" alt=""></div>'
    +'<div class="share-img-bgs" role="group" id="shareImgBgs"></div>'
    +'<button type="button" class="share-img-go" id="shareImgShare"></button>'
    +'<button type="button" class="share-img-save" id="shareImgSave"></button>'
    +'<p class="share-img-note" id="shareImgNote"></p></div>';
  document.body.appendChild(d);
  for(const fond of Object.keys(SHARE_IMG_FONDS)){
    const b=document.createElement('button');b.type='button';b.dataset.fond=fond;
    const dot=document.createElement('span');dot.className='share-img-dot';dot.style.background=SHARE_IMG_FONDS[fond].bg;
    b.append(dot,document.createElement('span'));
    b.onclick=()=>{shareImgFond=fond;if(shareImg){shareImg.fond=fond;renderShareImg();}shareImgLabels();};
    $('shareImgBgs').appendChild(b);
  }
  $('shareImgClose').onclick=closeShareImg;
  $('shareImgShare').onclick=shareImgShare;
  $('shareImgSave').onclick=shareImgSave;
  $('shareImgPreview').addEventListener('load',()=>{const img=$('shareImgPreview');img.dataset.fond=img.dataset.pending||'';});
  d.addEventListener('click',e=>{if(e.target===d)closeShareImg();});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!d.hidden){e.preventDefault();closeShareImg();}});
  d.addEventListener('keydown',e=>{
    if(e.key!=='Tab')return;  // le focus reste dans la fenêtre
    const items=[...d.querySelectorAll('button:not([disabled])')];
    if(!items.length)return;
    const first=items[0],last=items[items.length-1];
    if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
    else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
  });
  return d;
}
function shareImgLabels(){
  const t=shareImgTxt();
  $('shareImgTitle').textContent=t.button;
  $('shareImgClose').setAttribute('aria-label',t.close);
  $('shareImgPreview').alt=t.preview;
  $('shareImgBgs').setAttribute('aria-label',t.bg);
  $('shareImgBgs').querySelectorAll('button').forEach(b=>{b.lastChild.textContent=t[b.dataset.fond];b.setAttribute('aria-pressed',b.dataset.fond===shareImgFond?'true':'false');});
  $('shareImgShare').textContent=t.share;$('shareImgSave').textContent=t.save;$('shareImgNote').textContent=t.note;
}
async function renderShareImg(){
  const s=shareImg;if(!s)return;
  const fond=s.fond;
  $('shareImgShare').disabled=$('shareImgSave').disabled=true;
  const blob=await drawShareImage(s.question,s.answer,fond);
  if(!blob||shareImg!==s||s.fond!==fond)return;  // fenêtre fermée ou autre fond choisi entre-temps
  if(s.url)URL.revokeObjectURL(s.url);
  s.blob=blob;s.url=URL.createObjectURL(blob);
  const img=$('shareImgPreview');img.dataset.pending=fond;img.src=s.url;
  $('shareImgShare').disabled=$('shareImgSave').disabled=false;
}
function openShareImg(question,answer,opener){
  const d=shareImgDialog();
  shareImg={question:String(question||'').slice(0,300),answer:String(answer||''),fond:shareImgFond,opener};
  shareImgLabels();
  d.hidden=false;document.body.classList.add('share-img-open');
  $('shareImgClose').focus();  // « Partager » reste désactivé tant que l'image se dessine
  renderShareImg();
}
function closeShareImg(){
  const d=$('shareImgDialog');if(!d||d.hidden)return;
  d.hidden=true;document.body.classList.remove('share-img-open');
  const s=shareImg;shareImg=null;
  if(s&&s.url)URL.revokeObjectURL(s.url);
  $('shareImgPreview').removeAttribute('src');delete $('shareImgPreview').dataset.fond;
  if(s&&s.opener&&s.opener.isConnected)s.opener.focus();
}
async function shareImgShare(){
  const s=shareImg;if(!s||!s.blob)return;
  const file=new File([s.blob],'teranga-ai.png',{type:'image/png'});
  try{
    if(navigator.canShare&&navigator.canShare({files:[file]})){await navigator.share({files:[file],title:'Teranga AI',text:shareImgTxt().text});return;}
  }catch(e){if(e&&e.name==='AbortError')return;}  // partage annulé : rien d'autre
  shareImgSave();  // pas de partage de fichier (ordinateur) : l'image est enregistrée
}
function shareImgSave(){
  const s=shareImg;if(!s||!s.url)return;
  const a=document.createElement('a');a.href=s.url;a.download='teranga-ai.png';
  document.body.appendChild(a);a.click();a.remove();
}
function addFollowups(col,ux){
  clearFollowups();
  if(!ux||ux.show_followups!==true||!Array.isArray(ux.followups))return;
  const items=[];
  for(const raw of ux.followups){
    const item=String(raw||'').trim().slice(0,80);
    // from_reply : options de la question finale de l'IA, déjà dans la langue de la réponse (services/reply_choices.py).
    const label=item?(ux.from_reply===true?item:followupLabel(item)):'';
    if(label&&!items.some(x=>x.label===label))items.push({item,label});
    if(items.length===3)break;
  }
  if(!items.length)return;
  const row=document.createElement('div');row.className='followups';row.setAttribute('role','group');
  row.setAttribute('aria-label',lang==='en'?'To continue':'Pour continuer');
  for(const {item,label} of items){
    const btn=document.createElement('button');btn.type='button';btn.className='followup';btn.textContent=label;
    // startsWith : « Préciser ma demande à Dakar » (lieu ajouté par un serveur plus ancien) reste ce bouton.
    btn.onclick=()=>{if(item.startsWith(FOLLOWUP_CLARIFY)){input.focus();return;}ask(label);};
    row.appendChild(btn);
  }
  col.appendChild(row);
}
function renderInlineProject(container,p){
  const h=document.createElement('h3');h.textContent=(p.name||(lang==='en'?'Your project':'Ton projet'));
  const meta=document.createElement('p');meta.className='project-meta';
  meta.textContent=[p.category,p.city,p.budget_fcfa?new Intl.NumberFormat('fr-FR').format(p.budget_fcfa)+' FCFA':''].filter(Boolean).join(' · ');
  const next=document.createElement('p');const strong=document.createElement('strong');
  strong.textContent=lang==='en'?'Next action: ':'Prochaine action : ';
  next.append(strong,document.createTextNode(p.next_action||(lang==='en'?'Validate your idea in the field.':'Valider ton idée sur le terrain.')));
  const list=document.createElement('ol');list.className='project-steps';
  (p.steps||[]).forEach(step=>{const li=document.createElement('li');const b=document.createElement('b');b.textContent=step.title||'';const s=document.createElement('span');s.textContent=step.action||'';li.append(b,s);list.appendChild(li);});
  container.replaceChildren(h,meta,next,list);
  renderProjectProgress(container,p);
  const links=document.createElement('div');links.className='place-links';
  const q='?category='+encodeURIComponent(p.category||'')+'&city='+encodeURIComponent(p.city||'');
  const opp=document.createElement('a');opp.href='/opportunities'+q;opp.textContent=lang==='en'?'Opportunities':'Opportunités';
  const partner=document.createElement('a');partner.href='/partners'+q;partner.textContent=lang==='en'?'Partners':'Partenaires';
  links.append(opp,partner);container.appendChild(links);
}
// Lien vers la fiche /lieux des lieux cités dans la question.
function addPlaceLinks(col,places){
  const list=(Array.isArray(places)?places:[]).filter(p=>p&&typeof p.id==='string'&&/^[a-z0-9-]+$/.test(p.id)).slice(0,2);
  if(!list.length)return;
  const box=document.createElement('div');box.className='place-links';
  list.forEach(p=>{
    const a=document.createElement('a');a.href='/lieux/'+p.id;
    a.textContent=(lang==='en'?'Place guide: ':'Fiche : ')+String(p.name||'');
    box.appendChild(a);
    // Liens « Réserver » (partenaires affiliés) : uniquement nos redirections /go/.
    (Array.isArray(p.book)?p.book:[]).slice(0,2).forEach(b=>{
      if(!b||typeof b.href!=='string'||!/^\/go\/[a-z]+\?/.test(b.href))return;
      const link=document.createElement('a');link.href=b.href;link.rel='sponsored nofollow';link.target='_blank';
      link.textContent=String(b.label||'');
      link.title=lang==='en'?'Partner link: Teranga AI may earn a commission':'Lien partenaire : Teranga AI peut recevoir une commission';
      box.appendChild(link);
    });
  });
  col.appendChild(box);
}
function addMap(col,map){
  if(!map||!map.url)return;
  const box=document.createElement('div');box.className='city-map';
  if(map.embed){
    const frame=document.createElement('iframe');
    frame.src=map.embed;frame.loading='lazy';frame.referrerPolicy='no-referrer-when-downgrade';
    frame.title=map.label||'Carte';frame.allowFullscreen=true;
    box.appendChild(frame);
  }
  const a=document.createElement('a');
  a.href=map.url;a.target='_blank';a.rel='noopener noreferrer';
  a.textContent='Ouvrir dans Google Maps'+(map.label?' · '+map.label:'');
  box.appendChild(a);col.appendChild(box);
}
function addSources(col,sources){
  if(!sources||!sources.length)return;
  const box=document.createElement('div');box.className='sources';
  const label=document.createElement('b');label.textContent=T[lang].sources;box.appendChild(label);
  sources.slice(0,5).forEach(src=>{
    if(!src||!src.url)return;
    const a=document.createElement('a');
    a.href=src.url;a.target='_blank';a.rel='noopener noreferrer';
    a.textContent=src.title||src.url.replace(/^https?:\/\/(www\.)?/,'');
    box.appendChild(a);
  });
  if(box.childElementCount>1)col.appendChild(box);
}
function resumeVoiceListening(delay=220){
  if(!voiceConversation||voiceSpeaking||voiceWaitingForAnswer||inflight)return;
  if(!rec)return;
  clearTimeout(resumeVoiceTimer);
  resumeVoiceTimer=setTimeout(()=>{
    if(!voiceConversation||voiceSpeaking||voiceWaitingForAnswer||inflight||listening)return;
    try{rec.start();}catch(_){}
  },delay);
}

const CARD_ICONS={
  guide:'<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.7"/><path d="m15.5 8.5-2.2 4.8-4.8 2.2 2.2-4.8 4.8-2.2Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
  market:'<svg viewBox="0 0 24 24" fill="none"><path d="M5 8h14l-1.2 11.2a2 2 0 0 1-2 1.8H8.2a2 2 0 0 1-2-1.8L5 8Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 10V7a3 3 0 0 1 6 0v3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  weather:'<svg viewBox="0 0 24 24" fill="none"><path d="M8 4.5V3M3.5 8H2M4.8 4.8 3.8 3.8M12.2 4.8l1-1" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="M10.5 8.6A3.5 3.5 0 0 0 5 10.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="M7.5 19h9a3.5 3.5 0 0 0 .4-7A5 5 0 0 0 7.3 13 3 3 0 0 0 7.5 19Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
  route:'<svg viewBox="0 0 24 24" fill="none"><circle cx="6" cy="18" r="2.2" stroke="currentColor" stroke-width="1.7"/><path d="M18 9.5s3-3.1 3-5.2a3 3 0 0 0-6 0c0 2.1 3 5.2 3 5.2Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M8.2 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  money:'<svg viewBox="0 0 24 24" fill="none"><rect x="3" y="6" width="18" height="13" rx="3" stroke="currentColor" stroke-width="1.7"/><path d="M3 10h18" stroke="currentColor" stroke-width="1.7"/><circle cx="16.5" cy="14.5" r="1.4" fill="currentColor"/></svg>',
  safety:'<svg viewBox="0 0 24 24" fill="none"><path d="M12 3 5 6v5.5c0 4.3 3 8 7 9.5 4-1.5 7-5.2 7-9.5V6l-7-3Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="m9 12 2.2 2.2L15.5 10" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  food:'<svg viewBox="0 0 24 24" fill="none"><path d="M3 12h18a9 9 0 0 1-18 0Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M8 8c0-1.5 1-1.5 1-3M12 8c0-1.5 1-1.5 1-3M16 8c0-1.5 1-1.5 1-3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  culture:'<svg viewBox="0 0 24 24" fill="none"><path d="M3 9 12 4l9 5H3Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M5 9v9M9.5 9v9M14.5 9v9M19 9v9M3 20h18" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  chat:'<svg viewBox="0 0 24 24" fill="none"><path d="M4 19.5 5.3 16A8 8 0 1 1 8 18.7L4 19.5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 10.5h6M9 13.5h4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  shop:'<svg viewBox="0 0 24 24" fill="none"><rect x="3" y="4" width="18" height="12" rx="2" stroke="currentColor" stroke-width="1.7"/><path d="M8 20h8M12 16v4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="m9 9 2 2 4-4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  pay:'<svg viewBox="0 0 24 24" fill="none"><rect x="7" y="2.5" width="10" height="19" rx="2.5" stroke="currentColor" stroke-width="1.7"/><path d="M10.5 18.5h3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="M12 7v6M10 8.6c0-.9.9-1.4 2-1.4s2 .5 2 1.3c0 1.8-4 1-4 2.8 0 .8.9 1.3 2 1.3s2-.5 2-1.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  stock:'<svg viewBox="0 0 24 24" fill="none"><path d="M12 3 20 7v10l-8 4-8-4V7l8-4Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="m4 7 8 4 8-4M12 11v10" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
  people:'<svg viewBox="0 0 24 24" fill="none"><circle cx="9" cy="8" r="3.2" stroke="currentColor" stroke-width="1.7"/><path d="M3 20c.6-3.4 3-5.5 6-5.5s5.4 2.1 6 5.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="M16 5.2a3 3 0 0 1 0 5.6M18 14.8c1.6.8 2.7 2.6 3 5.2" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  home:'<svg viewBox="0 0 24 24" fill="none"><path d="M4 11 12 4l8 7v8a1 1 0 0 1-1 1h-4v-5h-6v5H5a1 1 0 0 1-1-1v-8Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
  doc:'<svg viewBox="0 0 24 24" fill="none"><path d="M7 3h7l4 4v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M14 3v4h4M9 12h6M9 16h4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  wifi:'<svg viewBox="0 0 24 24" fill="none"><path d="M3 9.5a13 13 0 0 1 18 0M6 13a8.5 8.5 0 0 1 12 0M9 16.5a4 4 0 0 1 6 0" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="12" cy="19.5" r="1.2" fill="currentColor"/></svg>',
  exchange:'<svg viewBox="0 0 24 24" fill="none"><path d="M4 8h13l-3.5-3.5M20 16H7l3.5 3.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  invest:'<svg viewBox="0 0 24 24" fill="none"><path d="M4 19h16" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><path d="m5 15 4.5-4.5 3.5 3.5L19 8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/><path d="M15 8h4v4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  tag:'<svg viewBox="0 0 24 24" fill="none"><path d="M3.5 12.5V4.5a1 1 0 0 1 1-1h8l8 8-9 9-8-8Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><circle cx="8.5" cy="8.5" r="1.4" fill="currentColor"/></svg>',
  place:'<svg viewBox="0 0 24 24" fill="none"><path d="M12 21s6-5.2 6-10a6 6 0 1 0-12 0c0 4.8 6 10 6 10Z" stroke="currentColor" stroke-width="1.7"/><circle cx="12" cy="11" r="2.2" stroke="currentColor" stroke-width="1.7"/></svg>',
};
const CARD_ICON_RULES=[
  ['chat',/whatsapp/i],
  ['pay',/paiement|payment|^fey/i],
  ['shop',/en ligne|online/i],
  ['stock',/stock/i],
  ['people',/client|customer|kliyan/i],
  ['wifi',/\bsim\b|internet|esim/i],
  ['doc',/d[ée]marche|paperwork|formalit/i],
  ['home',/maison|home|famille|family|quotidien|daily life|dund|kër|suudu/i],
  ['chat',/phrases|wolof|langue/i],
  ['guide',/visite guid|guided tour|^guide$/i],
  ['market',/n[ée]gocier|(?:^|\s)march[ée]|bargain|waxaale/i],
  ['weather',/m[ée]t[ée]o|weather|climat|pluie|tenue|t[àa]kk|kaanawol/i],
  ['money',/budget|prix|price|co[ûu]t|cost|fcfa|argent|money|xaalis|transfert|transfer|marge|pricing|taux|change|ceede|feyde|invest/i],
  ['safety',/s[ée]curit|safety|safe|\baar\b|kisal|sant[ée]|health|j[ëe]fandikoo|jokkondiral/i],
  ['food',/manger|\beat\b|lekk|sp[ée]cialt|sp[ée]cialit|ñam|plat|cuisine|food|restaurant|resto|ñaamdu/i],
  ['route',/itin[ée]raire|trajet|route|transport|taxi|\bbus\b|ferry|a[ée]roport|aibd|yoon|laawol|voyage|trip|getting around|retour|return|dellu|ruttorde/i],
  ['culture',/histoire|history|t[àa]riix|culture|aada|patrimoine|heritage|mus[ée]e/i],
];
function cardIcon(title){
  const rule=CARD_ICON_RULES.find(([,re])=>re.test(String(title||'')));
  return CARD_ICONS[rule?rule[0]:'place'];
}
function renderCards(){
  if(lastLang===lang)return;
  lastLang=lang;
  const t=T[lang];
  const cardFrag=document.createDocumentFragment();
  const chipFrag=document.createDocumentFragment();
  t.cards.slice(0,4).forEach((c,i)=>{
    const card=document.createElement('button');
    card.className='card';card.type='button';card.dataset.q=c.q;card.setAttribute('aria-label',c.t);
    const ico=document.createElement('div');ico.className='ico';ico.innerHTML=cardIcon(c.t);
    const b=document.createElement('b');b.textContent=c.t;
    card.append(ico,b);cardFrag.appendChild(card);
    const chip=document.createElement('button');
    chip.type='button';chip.dataset.q=c.q;chip.textContent=c.t;chip.setAttribute('aria-label',c.t);
    chipFrag.appendChild(chip);
  });
  $('cards').replaceChildren(cardFrag);
  $('chips').replaceChildren(chipFrag);
}
function renderJourneyLabels(){
  const t=T[lang];
  $('journeyTravel').textContent=t.journeyTravel;$('journeyTravelHint').textContent=t.journeyTravelHint;

  $('journeyDiscover').textContent=t.journeyDiscover;$('journeyDiscoverHint').textContent=t.journeyDiscoverHint;
  $('journeyChat').textContent=t.journeyChat;$('journeyChatHint').textContent=t.journeyChatHint;
}
function setJourney(journey){try{SS.setItem('teranga-journey',journey)}catch(_){}}
function setLang(next){
  lang=next;LS.setItem('teranga-lang',next);
  if(document.body.dataset.themeMode){applyTheme();applyFete();}
  document.querySelectorAll('#langs button').forEach(b=>{const active=b.dataset.lang===next;b.classList.toggle('on',active);b.setAttribute('aria-pressed',active?'true':'false');});
  const t=T[lang];
  $('sub').textContent=t.sub;input.placeholder=t.ph;sendLabel(t.send);pieceLabels();
  setVoiceToggle(autoVoice);
  $('heroTitle').textContent=t.heroTitle;$('heroText').textContent=t.heroText;
  if($('discoverTitle'))$('discoverTitle').textContent=t.discoverTitle||T.fr.discoverTitle;
  if($('skipLink'))$('skipLink').textContent=t.skip||T.fr.skip;
  if($('allPlaces'))$('allPlaces').textContent=t.allPlaces||T.fr.allPlaces;
  // Cartes « À découvrir » (tirées par le serveur) : la région dans la langue choisie ; « UNESCO » ne change pas.
  document.querySelectorAll('.place-tile[data-region]:not([data-unesco])').forEach(tile=>{
    const sub=tile.querySelector('small');if(sub)sub.textContent=(t.regionOf||T.fr.regionOf).replace('{r}',tile.dataset.region);
  });
  if($('heroInput'))$('heroInput').placeholder=t.heroPh||t.ph;
  // Carte mise en avant : l'appli Android (téléchargement et test fermé Google Play).
  // Dans l'appli elle-même (TWA ou écran d'accueil), elle redevient « Planifier mon voyage ».
  if($('planCtaTitle')){var inApp=matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: window-controls-overlay)').matches||document.referrer.indexOf('android-app://')===0;$('planCta').href=inApp?'/trip-planner':'/telecharger';$('planCtaTitle').textContent=inApp?(t.planTitle||t.journeyTravel):(t.appTitle||'Télécharger l’appli Android');$('planCtaHint').textContent=inApp?(t.planHint||t.journeyTravelHint):(t.appHint||'APK ou Google Play · deviens testeur');}
  if($('cvCtaTitle')){$('cvCtaTitle').textContent=t.cvTitle||T.fr.cvTitle;$('cvCtaHint').textContent=t.cvHint||T.fr.cvHint;}
  renderJourneyLabels();
  $('hint').textContent=isTouch()?t.hintTouch:t.hint;
  const tabs=document.querySelectorAll('#tabbar [data-tab]');
  if(tabs[0])tabs[0].lastChild.nodeValue=t.navHome;
  if(tabs[1])tabs[1].lastChild.nodeValue=t.navPlaces;
  if(tabs[2])tabs[2].lastChild.nodeValue=t.navTrip;
  if(tabs[3])tabs[3].lastChild.nodeValue=t.navSos;
  document.documentElement.lang=next==='wo'?'wo':next;
  renderCards();
  renderAudience();
  $('fxTitle').textContent=lang==='en'?'Currency converter':lang==='wo'?'Soppi xaalis':lang==='ff'?'Waylugol ceede':'Convertisseur';
  $('fxFoldTitle').textContent=lang==='fr'?'Convertisseur euro, dollar, livre':$('fxTitle').textContent;
  $('fxFoldHint').textContent=lang==='fr'?'vers le franc CFA':'EUR, USD, GBP → FCFA';
  $('fxNote').textContent=lang==='en'?'Indicative reference rate. The amount actually received may vary by provider and fees.':lang==='wo'?'Tauxu misaal la; xaalis bi nga jot mëna wuute ak frais yi.':lang==='ff'?'Tauxu misaal tan; ceede ɗe njiytaaɗe waawi waylude e frais.':'Taux de référence indicatif. Le montant réellement obtenu peut varier selon l’établissement et les frais.';
  bindShare();
  renderVoiceState();
  if(rec)rec.lang=voiceMap[lang];
}
document.querySelectorAll('.audience-btn').forEach(btn=>btn.addEventListener('click',()=>{
  const nextAudience=String(btn.dataset.audience||'').trim();
  if(!['general','tourist','resident','diaspora','merchant'].includes(nextAudience))return;
  audience=nextAudience;
  try{LS.setItem('teranga-audience',audience)}catch(_){}
  renderAudience();
}));
function themeInit(){
  applyTheme();
  applyFete();
  window.addEventListener('teranga-theme-change',applyTheme);
}

function renderProjectTracking(container,project){
  const tracking=project.tracking||{};
  const box=document.createElement('div');box.className='project-progress';
  const title=document.createElement('div');title.className='project-progress-title';title.textContent='Modèle de suivi';box.appendChild(title);
  const objective=document.createElement('p');objective.textContent=tracking.objective||'';box.appendChild(objective);
  const indicators=document.createElement('ul');indicators.className='project-steps';
  (tracking.indicators||[]).forEach(item=>{const li=document.createElement('li');li.textContent=item;indicators.appendChild(li);});
  box.appendChild(indicators);
  const review=document.createElement('p');review.textContent=tracking.next_review||'';box.appendChild(review);
  container.querySelector('.project-tracking')?.remove();
  box.classList.add('project-tracking');
  container.appendChild(box);
}
async function advanceProjectStage(container,project,stage){
  try{
    if(!cookie('teranga_csrf'))await refreshCsrf();
    let res=await postJSON('/api/projects/advance',JSON.stringify({project,stage}));
    if(res.status===403){
      await refreshCsrf();
      res=await postJSON('/api/projects/advance',JSON.stringify({project,stage}));
    }
    const data=await res.json().catch(()=>({}));
    if(!res.ok||!data.project)throw new Error(data.error||T[lang].err);
    Object.assign(project,data.project);
    try{LS.setItem('teranga-project-last',JSON.stringify(project));}catch(_){}
    renderProjectProgress(container,project);
    renderProjectTracking(container,project);
  }catch(_){
    renderProjectProgress(container,project);
  }
}
function renderProjectProgress(container,project){
  const labels=['Idée','Validation','Prototype','Premiers clients','Revenus'];
  const stages=Array.isArray(project.stage_order)&&project.stage_order.length===5?project.stage_order:['idea','validation','prototype','first_customers','revenue'];
  let current=stages.indexOf(project.stage); if(current<0)current=0;
  // Classe propre à la frise d'étapes : « .project-progress » désigne aussi le suivi et les opportunités, et retirer
  // la première trouvée effaçait la case « Opportunités & partenaires » au 2e clic (audit du 27/11/2026).
  const wrap=document.createElement('div');wrap.className='project-progress project-stage-widget';
  const title=document.createElement('div');title.className='project-progress-title';title.textContent='Progression du projet';wrap.appendChild(title);
  const hint=document.createElement('p');hint.className='project-progress-hint';hint.textContent='Choisis la prochaine étape à travailler.';wrap.appendChild(hint);
  const row=document.createElement('div');row.className='project-stage-row';
  stages.forEach((stage,index)=>{
    const btn=document.createElement('button');btn.type='button';btn.className='project-stage '+(index===current?'on ':'')+(index<current?'done':'');btn.textContent=labels[index];
    btn.disabled=index<=current;
    btn.addEventListener('click',async()=>{
      if(btn.disabled)return;
      row.querySelectorAll('button').forEach(item=>item.disabled=true);
      btn.textContent='…';
      await advanceProjectStage(container,project,stage);
    });
    row.appendChild(btn);
  });
  wrap.appendChild(row);
  container.querySelector('.project-stage-widget')?.remove();
  container.appendChild(wrap);
}
// Fenêtre « Mon projet » : le focus revient au bouton qui l'a ouverte, et Tab reste dans la fenêtre (comme la
// fenêtre de partage d'image), sinon le clavier passait derrière elle (audit du 27/11/2026).
let projectOpener=null;
function openProjectModal(){
  const modal=$('projectModal');
  if(!modal)return;
  projectOpener=document.activeElement instanceof HTMLElement?document.activeElement:null;
  modal.classList.add('open');modal.setAttribute('aria-hidden','false');
  $('projectIdea')?.focus();
}
function closeProjectModal(){
  const modal=$('projectModal');
  if(!modal||!modal.classList.contains('open'))return;
  modal.classList.remove('open');modal.setAttribute('aria-hidden','true');
  const opener=projectOpener;projectOpener=null;
  if(opener&&opener.isConnected)opener.focus();
}
// Écouté sur toute la page : si le focus est sorti de la fenêtre (champ masqué après la génération), Tab l'y ramène.
document.addEventListener('keydown',e=>{
  const modal=$('projectModal');
  if(e.key!=='Tab'||!modal||!modal.classList.contains('open'))return;
  const items=[...modal.querySelectorAll('button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),a[href]')].filter(el=>el.offsetParent!==null);
  if(!items.length)return;
  const first=items[0],last=items[items.length-1];
  if(!modal.contains(document.activeElement)){e.preventDefault();(e.shiftKey?last:first).focus();}
  else if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
  else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
});
$('journeyStrip').querySelector('[data-journey="travel"]')?.addEventListener('click',()=>{
  setJourney('travel');
  const place=SS.getItem('teranga-place-name')||'';
  window.location.href='/trip-planner?lang='+encodeURIComponent(lang)+'&audience='+encodeURIComponent(audience)+(place?'&context_place='+encodeURIComponent(place):'');
});
$('journeyStrip').querySelector('[data-journey="discover"]')?.addEventListener('click',()=>{
  setJourney('discover');
  ask(lang==='en'?'Help me discover Senegal: regions, culture, history and places to visit.':lang==='wo'?'Jàngal ma Senegaal: régions, aada, taarix ak barab yu ñu mëna seet.':lang==='ff'?'Wallu-mi yiytude Senegaal: diiwe, aada, taarik e nokkuuji yahrude.':'Aide-moi à découvrir le Sénégal : régions, culture, histoire et lieux à visiter.');
});
$('journeyStrip').querySelector('[data-journey="chat"]')?.addEventListener('click',()=>{
  setJourney('chat');
  hideHero();
  input.focus();
});
$('projectClose')?.addEventListener('click',closeProjectModal);
$('projectModal')?.addEventListener('click',e=>{if(e.target.id==='projectModal')closeProjectModal();});
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeProjectModal();});
$('projectForm')?.addEventListener('submit',async e=>{
  e.preventDefault();
  const error=$('projectError'),result=$('projectResult'),button=$('projectSubmit');
  if(button.disabled)return;
  const idleLabel=button.textContent;
  error.textContent='';result.hidden=true;$('projectResultActions').hidden=true;button.disabled=true;button.textContent=lang==='en'?'Building…':'Construction…';
  const amount=value=>{const raw=String($(value)?.value||'').replace(/[^0-9]/g,'');return raw?Number(raw):null;};
  try{
    if(!cookie('teranga_csrf'))await refreshCsrf();
    const payload={
      idea:$('projectIdea').value.trim(),city:$('projectCity').value.trim(),
      budget_fcfa:amount('projectBudget'),category:$('projectCategory').value,skills:$('projectSkills').value.trim(),
      available_time:$('projectTime').value.trim(),goal_fcfa:amount('projectGoal')
    };
    let res=await postJSON('/api/projects/plan',JSON.stringify(payload));
    if(res.status===403){await refreshCsrf();res=await postJSON('/api/projects/plan',JSON.stringify(payload));}
    const data=await res.json().catch(()=>({}));
    if(!res.ok)throw new Error(data.error||T[lang].err);
    const p=data.project||{};
    result.innerHTML='';
    const h=document.createElement('h3');h.tabIndex=-1;h.textContent=(p.name||'Ton projet');result.appendChild(h);
    const meta=document.createElement('p');meta.textContent=[p.category,p.city,p.budget_fcfa?new Intl.NumberFormat('fr-FR').format(p.budget_fcfa)+' FCFA':''].filter(Boolean).join(' · ');result.appendChild(meta);
    const next=document.createElement('p');next.innerHTML='<strong>Prochaine action :</strong> ';const nextText=document.createTextNode(p.next_action||'Valider ton idée sur le terrain.');next.appendChild(nextText);result.appendChild(next);
    const list=document.createElement('ol');list.className='project-steps';
    (p.steps||[]).forEach(step=>{const li=document.createElement('li');const b=document.createElement('b');b.textContent=step.title||'';const s=document.createElement('span');s.textContent=step.action||'';li.append(b,s);list.appendChild(li);});
    result.appendChild(list);
    renderProjectProgress(result,p);
    renderProjectTracking(result,p);
    const matchBox=document.createElement('div');matchBox.className='project-progress';
    matchBox.innerHTML='<div class="project-progress-title">Prochaines pistes</div><p>Recherche des opportunités et partenaires adaptés…</p>';
    result.appendChild(matchBox);
    try{
      let matchRes=await postJSON('/api/projects/matches',JSON.stringify({project:p}));
      if(matchRes.status===403){await refreshCsrf();matchRes=await postJSON('/api/projects/matches',JSON.stringify({project:p}));}
      const matchData=await matchRes.json().catch(()=>({}));
      if(matchRes.ok&&matchData.matches){
        const m=matchData.matches;
        matchBox.innerHTML='<div class="project-progress-title">Opportunités & partenaires</div>';
        const summary=document.createElement('p');
        summary.textContent=(m.counts?.opportunities||0)+' opportunité(s) · '+(m.counts?.partners||0)+' partenaire(s) correspondant à ton projet.';
        matchBox.appendChild(summary);
        if(m.opportunities?.length){
          const ul=document.createElement('ul');ul.className='project-steps';
          m.opportunities.slice(0,3).forEach(item=>{const li=document.createElement('li');const b=document.createElement('b');b.textContent=item.title||item.organization;const s=document.createElement('span');s.textContent=' · '+(item.organization||'');li.append(b,s);ul.appendChild(li);});
          matchBox.appendChild(ul);
        }
        const links=document.createElement('div');links.style.cssText='display:flex;gap:8px;flex-wrap:wrap';
        const opp=document.createElement('a');opp.href='/opportunities?category='+encodeURIComponent(p.category||'')+'&city='+encodeURIComponent(p.city||'');opp.textContent='Voir le radar';opp.style.cssText='text-decoration:none;padding:9px 11px;border:1px solid var(--line);border-radius:10px;font-weight:800;color:inherit';
        const partner=document.createElement('a');partner.href='/partners?category='+encodeURIComponent(p.category||'')+'&city='+encodeURIComponent(p.city||'');partner.textContent='Voir les partenaires';partner.style.cssText='text-decoration:none;padding:9px 11px;border:1px solid var(--line);border-radius:10px;font-weight:800;color:inherit';
        links.append(opp,partner);matchBox.appendChild(links);
      }
    }catch(_){}
    result.hidden=false;
    $('projectForm').hidden=true;
    $('projectResultActions').hidden=false;
    h.focus();  // le bouton qui avait le focus vient d'être masqué : le lecteur d'écran lit le résultat
    try{LS.setItem('teranga-project-last',JSON.stringify(p));}catch(_){}
  }catch(err){error.textContent=friendlyError(err);}
  finally{button.disabled=false;button.textContent=idleLabel;}
});
$('projectNew')?.addEventListener('click',()=>{
  $('projectForm').reset();
  $('projectForm').hidden=false;
  $('projectResult').hidden=true;
  $('projectResultActions').hidden=true;
  $('projectError').textContent='';
  document.querySelector('.project-more')?.removeAttribute('open');
  $('projectIdea')?.focus();
});
// Journey buttons are wired individually above so each action has one deterministic handler.
$('tabbar').addEventListener('click',e=>{
  // Accueil : retour au début ; les autres onglets sont de vrais liens (/lieux, /trip-planner, /urgences).
  const btn=e.target.closest('button[data-tab="home"]');
  if(!btn)return;
  showHero();stage.scrollTop=0;
});
function clearConversation(){
  if(inflight)inflight.abort();
  history=[];messages.replaceChildren();showHero();
  SS.removeItem('teranga-history');
  LS.removeItem('teranga-history');
}
function reset(){
  if(history.length&&!confirm(T[lang].resetAsk))return;
  clearConversation();
}
// Onglet retrouvé après 30 minutes sans activité : nouvelle conversation, sans demander confirmation.
document.addEventListener('visibilitychange',()=>{
  if(document.visibilityState==='visible'&&history.length&&!inflight&&Date.now()-lastActivity>=CHAT_IDLE_MS)clearConversation();
});
let resumeVoiceTimer=0;
function answerExtras(item){
  const extras={};
  const image=Array.isArray(item.image)?item.image.slice(0,4):(item.image&&item.image.url?item.image:null);
  if(image)extras.image=image;
  if(item.map&&item.map.url)extras.map=item.map;
  if(Array.isArray(item.sources)&&item.sources.length)extras.sources=item.sources.slice(0,6);
  // Trop volumineux : on retire d'abord les sources, puis on réduit les photos,
  // pour garder au moins la carte et une photo.
  try{
    if(JSON.stringify(extras).length>=6000)delete extras.sources;
    while(Array.isArray(extras.image)&&extras.image.length>1&&JSON.stringify(extras).length>=6000)extras.image=extras.image.slice(0,-1);
    return JSON.stringify(extras).length<6000?extras:(extras.map?{map:extras.map}:{});
  }catch(_){return {}}
}
// Conserver la question et la réponse affichées, y compris les retraits du premier bloc.
function historyContent(item){
  return String(item.content||'').slice(0,item.role==='assistant'?8000:2000);
}
function persist(){
  lastActivity=Date.now();
  clearTimeout(persistTimer);
  persistTimer=setTimeout(()=>{
    try{
      const safeHistory=history.slice(-12).map(item=>({
        role:item&&item.role==='assistant'?'assistant':'user',
        content:historyContent(item),
        // Lien de partage signé : conservé pour repartager après un rechargement.
        ...(item&&item.role==='assistant'&&typeof item.share==='string'&&item.share.length<12000?{share:item.share}:{}),
        // Photos, carte et sources : retrouvées après un rechargement (taille bornée).
        ...(item&&item.role==='assistant'?answerExtras(item):{})
      })).filter(item=>item.content);
      const payload=JSON.stringify({version:2,lang,history:safeHistory,updatedAt:Date.now()});
      SS.setItem('teranga-history',payload);
    }catch(e){}
  },250);
}
function restore(){
  try{
    LS.removeItem('teranga-history');  // ancienne version : conversation gardée sans limite dans le téléphone
    const raw=SS.getItem('teranga-history');
    if(!raw)return;
    const data=JSON.parse(raw);
    const age=Date.now()-Number(data.updatedAt||0);
    if(!(age>=0&&age<CHAT_IDLE_MS)){SS.removeItem('teranga-history');return;}  // nouvelle visite : chat vide
    lastActivity=Number(data.updatedAt);
    // ?lang=… (widget partenaire, pages anglaises) prime sur la langue de la conversation enregistrée.
    if(data.lang&&T[data.lang]&&!T[urlParams.get('lang')])lang=data.lang;
    if(Array.isArray(data.history)&&data.history.length){
      const restored=data.history.slice(-12).filter(item=>item && (item.role==='user'||item.role==='assistant') && typeof item.content==='string' && item.content.trim()).map(item=>({role:item.role,content:historyContent(item),...(typeof item.share==='string'&&item.share.length<12000?{share:item.share}:{}),...(item.role==='assistant'?answerExtras(item):{})})).filter(item=>item.content);
      if(!restored.length){
        SS.removeItem('teranga-history');
        LS.removeItem('teranga-history');
        return;
      }
      history=restored;
      hideHero();
      const frag=document.createDocumentFragment();
      let lastCol=null,lastAsked='';
      history.forEach(item=>{
        const row=document.createElement('div');
        row.className='msg '+item.role;
        if(item.role==='assistant'){
          const av=document.createElement('div');av.className='avatar';av.setAttribute('aria-hidden','true');av.innerHTML=AVATAR_SVG;row.appendChild(av);
        }
        const col=document.createElement('div');col.className='col';
        const b=document.createElement('div');b.className='bubble';
        b.textContent=item.content||'';
        col.appendChild(b);
        if(item.role==='user'&&!isMoreDetails(item.content))lastAsked=item.content;
        if(item.role==='assistant'){
          addActs(col,item.content||'',null,item.share||'');
          addShareImage(col,lastAsked,item.content||'');
          addCityImage(col,item.image);
          addMap(col,item.map);
          addSources(col,item.sources);
        }
        lastCol=col;
        row.appendChild(col);
        frag.appendChild(row);
      });
      // « Plus de détails » revient sous la dernière réponse (pas si elle répond déjà à « Plus de détails »).
      const last=history[history.length-1],asked=history[history.length-2];
      if(lastCol&&last&&last.role==='assistant'&&!(asked&&isMoreDetails(asked.content)))addMoreDetails(lastCol);
      messages.appendChild(frag);
      stage.scrollTop=stage.scrollHeight;
    }
  }catch(e){}
}
// Fichier joint (« Go fichiers » du propriétaire, 15 novembre 2026) : une photo (réduite ici), un PDF ou un Word de
// 2 Mo au plus part avec la question suivante, puis il est oublié : seul son nom reste dans la bulle. Le serveur
// revérifie tout (services/fichiers.py).
const PIECE_MAX=2*1024*1024,PIECE_DOCX='application/vnd.openxmlformats-officedocument.wordprocessingml.document';
const PIECE_TEXT={
  fr:{add:'Joindre un fichier (photo, PDF ou Word)',title:'Joindre un fichier',remove:'Retirer le fichier',
    note:'Lu par l’IA pour te répondre, jamais gardé par Teranga. Évite carte d’identité, carte bancaire et mots de passe.',
    type:'Ce type de fichier n’est pas accepté : photo, PDF ou Word (.docx).',size:'Fichier trop lourd : 2 Mo au plus.',
    read:'Fichier illisible. Choisis-le de nouveau.',ask:'Explique-moi ce document.',added:'Fichier ajouté : ',
    photo:'Photo',pdf:'PDF',word:'Word',ko:'Ko',mo:'Mo'},
  en:{add:'Attach a file (photo, PDF or Word)',title:'Attach a file',remove:'Remove the file',
    note:'Read by the AI to answer you, never kept by Teranga. Avoid ID cards, bank cards and passwords.',
    type:'This file type is not accepted: photo, PDF or Word (.docx).',size:'File too large: 2 MB at most.',
    read:'Unreadable file. Please choose it again.',ask:'Explain this document to me.',added:'File added: ',
    photo:'Photo',pdf:'PDF',word:'Word',ko:'KB',mo:'MB'}
};
const PIECE_ICON='<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M7 3h7l5 5v12a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M14 3v5h5M9 13h6M9 16.5h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
let piece=null;
function pieceText(){return PIECE_TEXT[lang]||PIECE_TEXT.fr;}
function sendLabel(text){const l=send.querySelector('.send-label');if(l)l.textContent=text;else send.textContent=text;}
function pieceLabels(){
  const t=pieceText();
  for(const id of ['joindre','heroJoindre']){const b=$(id);if(b){b.setAttribute('aria-label',t.add);b.title=t.title;}}
  if(piece)renderPiece();
}
function pieceSize(n,t){return n<1048576?Math.max(1,Math.round(n/1024))+' '+t.ko:(n/1048576).toFixed(1).replace('.',lang==='en'?'.':',')+' '+t.mo;}
function readAsBase64(blob){
  return new Promise((ok,ko)=>{const r=new FileReader();r.onload=()=>ok(String(r.result).split(',')[1]||'');r.onerror=()=>ko(new Error('read'));r.readAsDataURL(blob);});
}
async function photoJpeg(file){
  // 1 568 px au plus (la taille que l'IA lit), fond blanc pour les PNG transparents, JPEG de qualité 0,85.
  const bmp=await createImageBitmap(file);
  const k=Math.min(1,1568/Math.max(bmp.width,bmp.height));
  const c=document.createElement('canvas');c.width=Math.max(1,Math.round(bmp.width*k));c.height=Math.max(1,Math.round(bmp.height*k));
  const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.drawImage(bmp,0,0,c.width,c.height);
  if(bmp.close)bmp.close();
  const blob=await new Promise(ok=>c.toBlob(ok,'image/jpeg',0.85));
  if(!blob)throw new Error('read');
  return blob;
}
async function readPiece(file){
  const nom=String(file.name||'fichier').slice(-80);
  let type=file.type||'',blob=file;
  if(!type&&/\.docx$/i.test(nom))type=PIECE_DOCX;
  if(!type&&/\.pdf$/i.test(nom))type='application/pdf';
  if(/^image\//.test(type)){
    // Une photo de l'iPhone (HEIC) est convertie ici quand le navigateur sait la lire.
    try{blob=await photoJpeg(file);type='image/jpeg';}
    catch(_){if(!/^image\/(jpeg|png|webp)$/.test(type))throw new Error('type');}
  }else if(type!=='application/pdf'&&type!==PIECE_DOCX)throw new Error('type');
  if(blob.size>PIECE_MAX)throw new Error('size');
  const genre=type===PIECE_DOCX?'word':(type==='application/pdf'?'pdf':'photo');
  return {nom,type,genre,taille:blob.size,donnees:await readAsBase64(blob)};
}
function renderPiece(error){
  const t=pieceText();
  for(const id of ['piece','heroPiece']){
    const zone=$(id);if(!zone)continue;
    zone.replaceChildren();
    zone.hidden=!piece&&!error;
    if(error){const p=document.createElement('p');p.className='piece-err';p.textContent=error;zone.appendChild(p);continue;}
    if(!piece)continue;
    const row=document.createElement('div');row.className='piece';
    row.insertAdjacentHTML('afterbegin',PIECE_ICON);
    const name=document.createElement('span');name.textContent=piece.nom;
    const small=document.createElement('small');small.textContent=t[piece.genre]+' · '+pieceSize(piece.taille,t);name.appendChild(small);
    const rm=document.createElement('button');rm.type='button';rm.title=t.remove;rm.setAttribute('aria-label',t.remove+' '+piece.nom);
    rm.innerHTML='<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
    rm.onclick=()=>{piece=null;renderPiece();$('pieceStatus').textContent='';const back=hero&&!hero.hidden&&$('heroJoindre')&&$('heroJoindre').offsetParent?$('heroJoindre'):$('joindre');back.focus();};
    const note=document.createElement('p');note.className='piece-note';note.textContent=t.note;
    row.append(name,rm);zone.append(row,note);
  }
}
function addPieceLine(bubble,nom){
  const line=document.createElement('span');line.className='msg-piece';
  line.insertAdjacentHTML('afterbegin',PIECE_ICON);line.appendChild(document.createTextNode(nom));
  bubble.appendChild(line);
}
async function ask(preset,fromVoice=false,isRetry=false,retryPiece=null){
  // Un renvoi (« Réessayer ») reprend le fichier de SA question, jamais celui d'une question envoyée depuis.
  const sending=isRetry?retryPiece:piece;
  let text=(preset||input.value).trim();
  if(!text&&sending)text=pieceText().ask;  // un fichier seul : « Explique-moi ce document. »
  if(!text||send.disabled)return;
  // Une seule question à la fois : un clic pendant une réponse ne lance pas
  // une seconde requête (qui dérèglerait le bouton Envoyer/Arrêter).
  if(inflight){send.classList.remove('nudge');void send.offsetWidth;send.classList.add('nudge');return;}
  hideHero();
  clearFollowups();  // nouvelle question : les suggestions de la réponse précédente ne servent plus
  const last=history[history.length-1];
  // Après un autre échange, replacer la question juste avant sa nouvelle réponse.
  if(!isRetry||last?.role!=='user'||last.content!==text){
    const sent=addMsg('user',text,{animate:true});
    if(sending)addPieceLine(sent.b,sending.nom);
    history.push({role:'user',content:text});
    persist();
  }
  if(!isRetry){
    // Conversion Google Ads « question » : ne part qu'après « Accepter » (static/google-ads-consent.js).
    if(window.terangaAdsConversion)window.terangaAdsConversion('question');
    if(sending){piece=null;renderPiece();}
    input.value='';input.style.height='';$('count').textContent='0 / 2000';
  }
  send.disabled=false;sendLabel(T[lang].stop);
  send.dataset.mode='stop';
  const wait=addMsg('assistant','',{animate:true});
  wait.row.classList.add('thinking');
  const node=wait.b.firstChild;
  const cursor=document.createElement('span');cursor.className='cursor';
  const dots=document.createElement('div');dots.className='typing';
  dots.append(document.createElement('i'),document.createElement('i'),document.createElement('i'));
  wait.b.replaceWith(dots);
  // Recherche web lancée par le modèle (événement « st ») : une phrase sous les points, retirée avec eux.
  let searching=null;
  const dropSearching=()=>{if(searching){searching.remove();searching=null;}};
  const ctrl=new AbortController();inflight=ctrl;
  resetVoiceStreamTts();  // nouvelle réponse : la voix repart de zéro (rien du tour précédent, voix de nouveau permise)
  // Délai d'INACTIVITÉ : une longue réponse qui arrive encore n'est jamais coupée.
  let kill=0,timedOut=false;
  const arm=()=>{clearTimeout(kill);kill=setTimeout(()=>{timedOut=true;ctrl.abort();},40000);};
  arm();
  let reply='', sources=[], image=null, map=null, itineraryEdit=null, shareToken='', places=[], ux=null;
  // État du flux, hors du try : en cas d'erreur, le catch arrête l'affichage prévu, garde le texte déjà reçu et
  // retire le curseur (sinon la bulle restait « en train d'écrire » et l'erreur était écrasée : audit du 27/11/2026).
  let live='', pending='', shown=false, paint=0, reader=null;
  try{
  // Préparé dans le try : une erreur imprévue libère toujours le bouton (finally).
  const body=JSON.stringify({message:text,history:history.slice(-12),language:lang,audience,hote:SS.getItem('teranga-hote')||'',fichier:sending?{nom:sending.nom,type:sending.type,donnees:sending.donnees}:undefined,context_place:SS.getItem('teranga-place-name')||'',trip_context:SS.getItem('teranga-trip-context')||'',trip_edit_request:((SS.getItem('teranga-trip-context')||'').trim()?text:'')});
    // Coupure réseau avant toute réponse (redémarrage du serveur, réseau mobile) :
    // un seul nouvel essai automatique, 2 s plus tard.
    let res;
    try{res=await postJSON('/chat',body,null,ctrl.signal);}
    catch(first){
      if(first.name!=='TypeError'||navigator.onLine===false)throw first;
      await new Promise(ok=>setTimeout(ok,2000));arm();
      res=await postJSON('/chat',body,null,ctrl.signal);
    }
    if(!res.ok){
      const data=await res.json().catch(()=>({}));
      const error=new Error(data.error||T[lang].err);
      error.status=res.status;
      error.retryAfter=res.headers.get('Retry-After')||'';
      throw error;
    }
    const flush=()=>{
      paint=0;
      if(!pending)return;
      live+=pending;pending='';
      if(!shown){
        dropSearching();
        dots.replaceWith(wait.b);
        wait.row.classList.remove('thinking');
        wait.b.classList.add('live');
        if(!reduceMotion)wait.b.appendChild(cursor);
        shown=true;
      }
      node.nodeValue=cleanReply(live);
      scrollStage();
    };
    const queue=chunk=>{
      pending+=chunk;
      feedVoiceStreamTts(chunk);
      if(!paint)paint=requestAnimationFrame(flush);
    };
    // Un seul traitement des événements, pour les lignes complètes comme pour la dernière.
    const applyEvent=ev=>{
      if(ev.error)throw new Error(ev.error);
      if(ev.st==='web'){
        if(!shown&&!searching&&dots.parentNode){
          searching=document.createElement('p');searching.className='typing-status';
          searching.setAttribute('role','status');searching.textContent=T[lang].searching||T.fr.searching;
          dots.after(searching);scrollStage();
        }
      }
      if(ev.d)queue(ev.d);
      if(ev.s)sources=ev.s;
      if(ev.img)image=ev.img;
      if(ev.map)map=ev.map;
      if(ev.itinerary_edit)itineraryEdit=ev.itinerary_edit;
      if(ev.share)shareToken=ev.share;
      if(Array.isArray(ev.places))places=ev.places;
      if(ev.ux&&typeof ev.ux==='object')ux=ev.ux;
    };
    const readLine=line=>{
      if(!line.trim())return;
      let event;
      try{event=JSON.parse(line);}catch{throw new Error(T[lang].err);}
      applyEvent(event);
    };
    reader=res.body.getReader();
    const dec=new TextDecoder();
    let buf='';
    while(true){
      const {value,done}=await reader.read();
      if(done)break;
      arm();
      buf+=dec.decode(value,{stream:true});
      const parts=buf.split('\n');buf=parts.pop();
      for(let i=0;i<parts.length;i++){
        readLine(parts[i]);
      }
    }
    readLine(buf+dec.decode());
    if(paint){cancelAnimationFrame(paint);flush();}
    reply=live.trim();
    if(!reply){
      const res2=await postJSON('/chat',body,{'X-Teranga-Mode':'json'},ctrl.signal);
      const data=await res2.json().catch(()=>({}));
      if(!res2.ok){
        const error=new Error(data.error||T[lang].err);
        error.status=res2.status;
        error.retryAfter=res2.headers.get('Retry-After')||'';
        throw error;
      }
      reply=(data.reply||'').trim();
      if(data.sources)sources=data.sources;
      if(data.image)image=data.image;
      if(data.map)map=data.map;
      if(data.itinerary_edit)itineraryEdit=data.itinerary_edit;
      if(data.share)shareToken=data.share;
      if(Array.isArray(data.places))places=data.places;
      if(data.ux&&typeof data.ux==='object')ux=data.ux;
      pending=reply;flush();
    }
    reply=cleanReply(reply);
    dropSearching();
    if(!shown){dots.replaceWith(wait.b);wait.row.classList.remove('thinking');node.nodeValue=reply||T[lang].err;}
    else {wait.row.classList.remove('thinking');node.nodeValue=reply;if(cursor.parentNode)cursor.remove();}
    wait.b.classList.remove('live');
    addActs(wait.col,reply,itineraryEdit,shareToken,text);
    addCityImage(wait.col,image);
    addMap(wait.col,map);
    addPlaceLinks(wait.col,places);
    if(ux&&ux.intent==='project')addProjectOffer(wait.col,text);
    if(reply)addFollowups(wait.col,ux);
    if(reply&&!isMoreDetails(text))addMoreDetails(wait.col);  // pas sous la réponse détaillée elle-même
    if(reply)addShareImage(wait.col,isMoreDetails(text)?lastRealQuestion():text,reply);
    // Source chips (Wikipedia, etc.) stay hidden in the chat UI.
    history.push({role:'assistant',content:reply,sources,image,map,share:shareToken});
    history=history.slice(-12);
    persist();
    if(autoVoice&&reply){
      voiceWaitingForAnswer=true;
      // Conversation vocale : la suite de la réponse part d'un seul appel (la première partie est déjà partie
      // pendant le flux). Question écrite : toute la réponse. Voix coupée pendant la réponse : rien.
      if(!flushVoiceStreamTts(reply)&&!voiceStreamTtsMuted)queueVoiceSpeech(reply);
    }
  }catch(err){
    const aborted=err.name==='AbortError';
    let raw=err.message||T[lang].err;
    if(raw==='csrf'||/jeton|Load failed|Failed to fetch|network/i.test(raw))
      raw=T[lang].timeout;
    // Sans réseau : le dire clairement et proposer les guides gardés hors ligne.
    const offline=navigator.onLine===false;
    const msg=offline
      ?(lang==='en'?'You are offline. Teranga needs internet to answer; guides you already opened stay available.':'Tu es hors ligne. Teranga a besoin d’internet pour répondre ; les guides déjà ouverts restent consultables.')
      :aborted
      ?(timedOut?T[lang].timeout:(lang==='en'?'Answer stopped.':'Réponse interrompue.'))
      :err.status===429
        ?T[lang].rateLimit
        :raw;
    dropSearching();
    if(paint){cancelAnimationFrame(paint);paint=0;}
    if(reader)reader.cancel().catch(()=>{});  // flux du serveur fermé : plus rien n'arrive après l'erreur
    if(dots.parentNode)dots.replaceWith(wait.b);
    wait.row.classList.remove('thinking');
    if(cursor.parentNode)cursor.remove();
    wait.b.classList.remove('live');
    // Le texte déjà reçu (et lu) reste ; l'erreur s'ajoute dessous au lieu de le remplacer.
    const partial=cleanReply(live+pending);
    node.nodeValue=partial?partial+'\n\n'+msg:msg;
    if(offline){
      const link=document.createElement('a');link.href='/offline';link.className='speak';
      link.textContent=lang==='en'?'Saved guides':'Guides hors ligne';
      wait.col.appendChild(link);
    }
    // Arrêt volontaire : pas de bouton ; coupure par délai ou erreur : « Réessayer ».
    if(!aborted||timedOut){
      const retry=document.createElement('button');
      retry.className='speak';retry.type='button';retry.textContent=T[lang].retry;
      retry.onclick=()=>{
        if(inflight||send.disabled)return;
        if(wait.row.parentNode)wait.row.remove();
        ask(text,fromVoice,true,sending);
      };
      wait.col.appendChild(retry);
      if(err.status===429){
        const waitSeconds=Math.min(300,Math.max(1,Number.parseInt(err.retryAfter||'0',10)||0));
        if(waitSeconds){
          retry.disabled=true;
          retry.textContent=T[lang].retry+' · '+waitSeconds+'s';
          let remaining=waitSeconds;
          const timer=setInterval(()=>{
            remaining-=1;
            if(!retry.isConnected){clearInterval(timer);return;}
            if(remaining<=0){
              clearInterval(timer);
              retry.disabled=false;
              retry.textContent=T[lang].retry;
            }else{
              retry.textContent=T[lang].retry+' · '+remaining+'s';
            }
          },1000);
        }
      }
    }
  }finally{
    clearTimeout(kill);
    // Réponse finie, ratée ou arrêtée : plus rien de son flux ne doit être lu (le délai de la 1re partie, le texte reçu).
    resetVoiceStreamTts();
    inflight=null;
    send.dataset.mode='';
    send.disabled=false;
    sendLabel(T[lang].send);
    if(voiceConversation&&autoVoice&&!voiceSpeaking&&!voiceSTTBusy){
      voiceWaitingForAnswer=false;
      setTimeout(startVoiceCapture,140);
    }else if(!voiceConversation&&!fromVoice)input.focus();  // un arrêt vocal n'ouvre pas le clavier
  }
}
$('langs').onclick=e=>{const b=e.target.closest('button');if(b)setLang(b.dataset.lang);};
$('chips').onclick=e=>{const b=e.target.closest('button');if(b)ask(b.dataset.q);};
$('cards').onclick=e=>{const b=e.target.closest('button');if(b)ask(b.dataset.q);};
// Design v2 : champ de question en haut de l'accueil (téléphone). Il passe la question
// au même circuit que la barre du bas (ask), puis la conversation prend le relais.
$('heroChips')?.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.topic)toggleThemeQs(b);else ask(b.dataset.q);});
$('themeQsList')?.addEventListener('click',e=>{const b=e.target.closest('button');if(b)ask(b.dataset.q);});
$('heroInput')?.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('heroAsk').requestSubmit();}
});
$('heroAsk')?.addEventListener('submit',e=>{
  e.preventDefault();
  const q=$('heroInput').value.trim();
  if(!q&&!piece){$('heroInput').focus();return;}
  // Une réponse est en cours : on garde la question dans le champ plutôt que de la perdre.
  if(inflight||send.disabled)return;
  $('heroInput').value='';
  ask(q);
});
$('heroMic')?.addEventListener('click',()=>mic.click());
$('joindre').onclick=()=>$('pieceInput').click();
$('heroJoindre')?.addEventListener('click',()=>$('pieceInput').click());
$('pieceInput').onchange=async e=>{
  const file=e.target.files&&e.target.files[0];
  e.target.value='';  // le même fichier pourra être choisi de nouveau
  if(!file)return;
  const t=pieceText();
  try{
    piece=await readPiece(file);
    renderPiece();
    $('pieceStatus').textContent=t.added+piece.nom;
  }catch(err){
    piece=null;
    const message=t[err&&err.message]||t.read;
    renderPiece(message);
    $('pieceStatus').textContent=message;
  }
};
// Photos des deux lieux à découvrir (même requête que les fiches), sans bloquer l'affichage. Vignette de 500 px :
// la carte fait 170 px, la vignette de 1 280 px de la fiche pesait jusqu'à 537 Ko.
document.querySelectorAll('.place-tile[data-photo]').forEach(async tile=>{
  try{
    const r=await fetch('/explorer-image?query='+encodeURIComponent(tile.dataset.photo)+'&title='+encodeURIComponent(tile.dataset.title||'')+'&w=500',window.AbortSignal&&AbortSignal.timeout?{signal:AbortSignal.timeout(12000)}:{});
    const d=await r.json();const img=(d.images||[])[0];if(!img)return;
    const box=tile.querySelector('.place-tile-img');if(!box)return;
    // La photo est chargée avant de remplacer le fond : relais du site, puis photo directe (comme les galeries) ;
    // si les deux échouent, la vignette garde sa couleur au lieu d'une case vide.
    const tries=[img.display_url||('/image-proxy?url='+encodeURIComponent(img.url)),img.url].filter((u,i,a)=>u&&a.indexOf(u)===i);
    const show=i=>{
      if(i>=tries.length)return;
      const probe=new Image();
      probe.onload=()=>{box.style.backgroundImage='url("'+tries[i].replace(/["\\]/g,'')+'")';box.style.backgroundSize='cover';box.style.backgroundPosition='center';};
      probe.onerror=()=>show(i+1);
      probe.src=tries[i];
    };
    show(0);
  }catch(_){}
});
send.onclick=()=>{
  if(send.dataset.mode==='stop'&&inflight){inflight.abort();return;}
  // Rien à envoyer : le curseur va dans la zone de saisie, comme le bouton de l'accueil (sinon le bouton semble mort).
  if(!input.value.trim()&&!piece){input.focus();return;}
  ask();
};
$('resetBtn').onclick=reset;
$('shareAppBtn').onclick=shareApp;
$('copyLink').onclick=async()=>{
  try{
    await navigator.clipboard.writeText(location.origin+'/');
    $('copyLink').textContent=T[lang].linkCopied;
    setTimeout(()=>$('copyLink').textContent=T[lang].copyLink,1200);
  }catch(e){shareApp();}
};
$('themeBtn').onclick=()=>{
  // Auto → clair → sombre → auto.
  const order=['auto','light','dark'];
  const current=document.body.dataset.themeMode||'auto';
  const next=order[(order.indexOf(current)+1)%order.length];
  if(window.terangaTheme)window.terangaTheme.saveMode(next);
  else{LS.setItem('teranga-theme',next);applyTheme();}
};
input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();ask();}});
let countRaf=0;
input.addEventListener('input',()=>{
  input.style.height='auto';
  const h=Math.min(input.scrollHeight,130);
  input.style.height=h+'px';
  if(!countRaf)countRaf=requestAnimationFrame(()=>{
    countRaf=0;$('count').textContent=input.value.length+' / 2000';
  });
});
stage.addEventListener('scroll',()=>{stickToBottom=nearBottom();},{passive:true});
if(window.visualViewport){
  const place=()=>{
    document.body.style.setProperty('--vvh',visualViewport.height+'px');
    if(document.body.classList.contains('has-chat'))scrollStage(true);
  };
  visualViewport.addEventListener('resize',place);place();
}
let deferredInstall=null;
window.addEventListener('beforeinstallprompt',e=>{
  e.preventDefault();deferredInstall=e;
  const btn=$('installBtn');if(btn)btn.hidden=false;
});
$('installBtn').onclick=async()=>{
  if(!deferredInstall)return;
  deferredInstall.prompt();
  await deferredInstall.userChoice.catch(()=>{});
  deferredInstall=null;$('installBtn').hidden=true;
};
/* Teranga Voice v13 — hands-free conversation, persistent mic, adaptive VAD and barge-in.
   Goal: speak naturally, pause, get an answer, and continue without touching the screen. */
let voiceStream=null, voiceRecorder=null, voiceAudioContext=null, voiceAnalyser=null, voiceVADTimer=0;
let voiceChunks=[], voiceCaptureBusy=false, voiceSTTBusy=false;
let voiceSpeechStarted=false, voiceSpeechStartedAt=0, voiceLastLoudAt=0, voiceNoiseFloor=.008;
let voiceNoiseSamples=0, voiceMonitorData=null, voiceBargeInStartedAt=0, voiceRestartTimer=0;
let voiceRecorderMime='';
let voiceTurnId=0;

const VOICE_SILENCE_MS=720;
const VOICE_MIN_SPEECH_MS=180;
const VOICE_MAX_MS=30000;
const VOICE_NOISE_CALIBRATION_MS=550;
const VOICE_BARGE_MS=220;
const VOICE_RESTART_MS=90;
// Au-delà, on cesse de rouvrir le micro tout seul : un lieu bruyant ou une panne ne doivent pas
// épuiser les transcriptions (45 par heure et par personne) en boucle.
const VOICE_MAX_MISSES=3;

// ── État de la conversation vocale ─────────────────────────────────────────────
// Une seule source de vérité : voicePhase() lit l'état réel (micro, transcription, réflexion,
// lecture). La barre #voiceBar l'affiche (même sur l'accueil téléphone, où la barre du bas est
// cachée) et #voiceState l'annonce aux lecteurs d'écran. Wolof et pulaar : seuls les mots déjà
// traduits dans l'interface le sont, le reste s'affiche en français (à faire relire).
const VOICE_TEXT={
  fr:{starting:'J’active le micro…',listening:'Je t’écoute…',hearing:'Je t’entends…',transcribing:'Je transcris…',
    thinking:'Je réfléchis…',speaking:'Je parle…',stop:'Arrêter',stopLabel:'Arrêter la conversation vocale',interrupt:'Couper la voix et parler',
    close:'Fermer',retry:'Réessayer',talk:'Parler',unclear:'Je n’ai pas bien entendu. Parle encore.',
    stopped:'Mode vocal arrêté.',micOff:'Microphone indisponible.',failed:'Je n’ai pas bien compris. Réessaie.',
    tooMany:'Trop de demandes vocales. Réessaie dans {n} s.',
    ttsFailed:'Je n’ai pas pu lire toute la réponse à voix haute. Elle reste écrite.',
    gaveUp:'Je n’arrive pas à te comprendre. Touche le micro pour reprendre.'},
  en:{starting:'Starting the microphone…',listening:'I’m listening…',hearing:'I hear you…',transcribing:'Transcribing…',
    thinking:'Thinking…',speaking:'Speaking…',stop:'Stop',stopLabel:'Stop the voice conversation',interrupt:'Interrupt and speak',
    close:'Close',retry:'Retry',talk:'Speak',unclear:'I didn’t catch that. Try again.',
    stopped:'Voice mode stopped.',micOff:'Microphone unavailable.',failed:'I didn’t quite catch that. Try again.',
    tooMany:'Too many voice requests. Try again in {n}s.',
    ttsFailed:'I couldn’t read the whole answer aloud. It’s still on screen.',
    gaveUp:'I can’t make out what you say. Tap the microphone to resume.'},
  wo:{listening:'Maa ngi déglu…',hearing:'Maa ngi déglu…',talk:'Wax'},
  ff:{listening:'Mi heɗii…',hearing:'Mi heɗii…'}
};
function vt(key,n){
  const own=VOICE_TEXT[lang];
  return String((own&&own[key])||VOICE_TEXT.fr[key]||'').replace('{n}',n===undefined?'':n);
}
let voiceNotice=null, voiceNoticeId=0, voiceTicker=0, voiceShown='', voiceSpoke=false, voiceTranscribing=false;
function voicePhase(){
  if(!voiceConversation)return '';
  if(voiceSpeaking){voiceSpoke=true;return 'speaking';}
  // La voix se prépare (appel /tts) : « Je parle » seulement quand le son part, sans clignoter entre deux phrases.
  if(voiceTtsPlaying||voiceTtsQueue.length)return voiceSpoke?'speaking':'thinking';
  voiceSpoke=false;
  if(voiceTranscribing)return 'transcribing';
  if(inflight||voiceSTTBusy)return 'thinking';
  if(voiceCaptureBusy&&!listening)return 'starting';
  return listening&&voiceSpeechStarted?'hearing':'listening';
}
// Message court affiché dans la barre (info : disparaît seul ; sticky : reste jusqu'à une action).
function voiceNote(text,opts){
  const o=opts||{};
  voiceNotice={id:++voiceNoticeId,text,sticky:!!o.sticky,until:Date.now()+(o.ms||3500),retry:o.retry||null};
  ensureVoiceTicker();
}
function clearVoiceNotice(){
  voiceNotice=null;
  renderVoiceState();
}
function renderVoiceState(){
  const bar=$('voiceBar');
  if(!bar)return;
  const phase=voicePhase();
  // Un message d'information cède la place dès qu'un nouveau tour commence (je parle, on me répond).
  if(voiceNotice&&!voiceNotice.sticky&&(Date.now()>voiceNotice.until||phase==='hearing'||phase==='transcribing'||phase==='speaking'))voiceNotice=null;
  const note=voiceNotice;
  const mode=note?(note.sticky?'error':'info'):phase;
  const text=note?note.text:(phase?vt(phase):'');
  const key=[mode,text,!!(note&&note.retry),voiceConversation,lang].join('|');
  if(key!==voiceShown){
    voiceShown=key;
    bar.hidden=!mode;
    bar.dataset.phase=mode;
    $('voiceText').textContent=text;
    $('voiceState').textContent=text;
    const retry=$('voiceRetry');
    retry.hidden=!(note&&note.retry);
    retry.textContent=vt('retry');
    const stop=$('voiceStop');
    stop.textContent=voiceConversation?vt('stop'):vt('close');
    stop.setAttribute('aria-label',voiceConversation?vt('stopLabel'):vt('close'));
  }
  // Le micro (barre du bas) et celui de l'accueil disent ce qu'un appui va faire :
  // pendant la voix il la coupe et écoute ; sinon il arrête la conversation, ou la démarre.
  const label=voiceSpeaking?vt('interrupt'):voiceConversation?vt('stopLabel'):vt('talk');
  [mic,$('heroMic')].forEach(b=>{
    if(b&&!b.disabled&&b.getAttribute('aria-label')!==label){b.setAttribute('aria-label',label);b.title=label;}
  });
  if(!voiceConversation&&!voiceNotice&&voiceTicker){clearInterval(voiceTicker);voiceTicker=0;}
}
function ensureVoiceTicker(){
  if(!voiceTicker)voiceTicker=setInterval(renderVoiceState,250);
  renderVoiceState();
}
function voiceSetMicState(on){
  listening=!!on;
  mic.classList.toggle('listen',!!on);
  renderVoiceState();
}
function clearVoiceRestart(){
  clearTimeout(voiceRestartTimer);
  voiceRestartTimer=0;
}
function scheduleVoiceCapture(delay=VOICE_RESTART_MS){
  clearVoiceRestart();
  if(!voiceConversation||voiceSpeaking||voiceSTTBusy||inflight)return;
  voiceRestartTimer=setTimeout(()=>{voiceRestartTimer=0;startVoiceCapture();},delay);
}
function rmsFromAnalyser(){
  if(!voiceAnalyser)return 0;
  voiceAnalyser.getByteTimeDomainData(voiceMonitorData);
  let sum=0;
  for(let i=0;i<voiceMonitorData.length;i++){
    const x=(voiceMonitorData[i]-128)/128;
    sum+=x*x;
  }
  return Math.sqrt(sum/voiceMonitorData.length);
}
function stopVoiceRecorderOnly(){
  clearInterval(voiceVADTimer);voiceVADTimer=0;
  const recorder=voiceRecorder;
  voiceRecorder=null;
  if(recorder&&recorder.state!=='inactive'){try{recorder.stop();}catch(_){}}
}
function stopVoiceCapture(){
  clearInterval(voiceVADTimer);voiceVADTimer=0;
  clearVoiceRestart();
  if(voiceRecorder&&voiceRecorder.state!=='inactive'){try{voiceRecorder.stop();}catch(_){}}
  voiceRecorder=null;
  if(voiceAudioContext){try{voiceAudioContext.close();}catch(_){}voiceAudioContext=null;}
  voiceAnalyser=null;voiceMonitorData=null;
  if(voiceStream){voiceStream.getTracks().forEach(t=>{try{t.stop();}catch(_){}});voiceStream=null;}
  voiceChunks=[];voiceSpeechStarted=false;voiceSpeechStartedAt=0;voiceLastLoudAt=0;
  voiceNoiseFloor=.008;voiceNoiseSamples=0;voiceCaptureBusy=false;voiceSetMicState(false);
}
async function ensureVoiceStream(){
  if(voiceStream&&voiceStream.active&&voiceAnalyser)return true;
  if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder)return false;
  const stream=await navigator.mediaDevices.getUserMedia({
    audio:{
      echoCancellation:true,
      noiseSuppression:true,
      autoGainControl:true,
      channelCount:1
    }
  });
  if(!voiceConversation){
    stream.getTracks().forEach(t=>t.stop());
    return false;
  }
  voiceStream=stream;
  const AC=window.AudioContext||window.webkitAudioContext;
  if(!AC)throw new Error('audio-context');
  voiceAudioContext=new AC();
  if(voiceAudioContext.state==='suspended')await voiceAudioContext.resume().catch(()=>{});
  const source=voiceAudioContext.createMediaStreamSource(stream);
  voiceAnalyser=voiceAudioContext.createAnalyser();
  voiceAnalyser.fftSize=2048;
  voiceAnalyser.smoothingTimeConstant=.78;
  source.connect(voiceAnalyser);
  voiceMonitorData=new Uint8Array(voiceAnalyser.fftSize);
  stream.getTracks().forEach(track=>{
    track.onended=()=>{
      if(voiceConversation&&!voiceSpeaking&&!voiceSTTBusy&&!inflight){
        voiceStream=null;voiceAnalyser=null;scheduleVoiceCapture(400);
      }
    };
  });
  return true;
}
function startVoiceMonitor(){
  if(!voiceStream||!voiceAnalyser)return;
  // The same microphone stream is used for listening and barge-in.
  // This avoids asking for the microphone twice and improves echo cancellation.
  if(!voiceSpeaking)return;
  const started=Date.now();
  voiceBargeInStartedAt=0;
  const tick=()=>{
    if(!voiceSpeaking||!voiceAnalyser)return;
    const rms=rmsFromAnalyser();
    const threshold=Math.max(.025,voiceNoiseFloor*2.6+.012);
    const now=Date.now();
    if(rms>threshold){
      if(!voiceBargeInStartedAt)voiceBargeInStartedAt=now;
      if(now-voiceBargeInStartedAt>=VOICE_BARGE_MS&&now-started>300){
        voiceBargeInStartedAt=0;
        stopSpeakingForListening();
        scheduleVoiceCapture(40);
        return;
      }
    }else voiceBargeInStartedAt=0;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
function stopVoiceMonitor(){
  voiceBargeInStartedAt=0;
}
// Le nom du fichier doit correspondre au vrai format : iPhone et Safari enregistrent en audio/mp4.
function voiceFileName(type){
  const t=String(type||'').toLowerCase();
  if(t.includes('mp4')||t.includes('aac')||t.includes('m4a'))return 'teranga-voice.m4a';
  if(t.includes('ogg'))return 'teranga-voice.ogg';
  if(t.includes('wav'))return 'teranga-voice.wav';
  return 'teranga-voice.webm';
}
// Transcription en cours : annulable (bouton « Arrêter »), et chaque envoi a son numéro pour qu'un
// envoi abandonné ne remette pas à zéro l'état du suivant.
let voiceSttCtrl=null, voiceSttGen=0, voiceMisses=0;
function abortVoiceStt(){
  const ctrl=voiceSttCtrl;
  voiceSttCtrl=null;
  if(ctrl){try{ctrl.abort();}catch(_){}}
}
async function postVoiceAudio(blob,turnId){
  if(!blob||!blob.size||voiceSTTBusy||!voiceConversation||turnId!==voiceTurnId)return;
  const gen=++voiceSttGen;
  const ctrl=new AbortController();voiceSttCtrl=ctrl;
  // Délai maximum de la transcription (comme la voix, VOICE_TTS_TIMEOUT_MS) : sur un envoi qui traîne, la barre ne
  // reste pas sur « Je transcris… » et le micro se rouvre (29/11/2026).
  // Au-delà du pire cas du serveur (2 essais de 50 s, app.py), sous le délai de Gunicorn (120 s) : pas de nouvel envoi
  // tant que la transcription précédente occupe encore le serveur.
  const sttTimer=setTimeout(()=>ctrl.abort(),110000);
  voiceSTTBusy=true;voiceWaitingForAnswer=true;voiceTranscribing=true;
  // Délai avant de rouvrir le micro si rien d'autre ne le fait (texte vide, erreur, réponse sans voix).
  let resumeIn=200;
  try{
    if(!cookie('teranga_csrf'))await refreshCsrf();
    if(!voiceConversation||turnId!==voiceTurnId)return;
    const form=new FormData();
    form.append('audio',blob,voiceFileName(blob.type));
    form.append('language',lang);
    const recentVoiceContext=history.slice(-8)
      .map(item=>String(item.content||'').trim()).filter(Boolean).join(' ').slice(-2400);
    if(recentVoiceContext)form.append('context',recentVoiceContext);
    let res=await fetch('/stt',{
      method:'POST',
      headers:{'X-CSRF-Token':cookie('teranga_csrf')},
      body:form,credentials:'same-origin',signal:ctrl.signal
    });
    if(res.status===403){
      await refreshCsrf();
      if(!voiceConversation||turnId!==voiceTurnId)return;
      res=await fetch('/stt',{
        method:'POST',
        headers:{'X-CSRF-Token':cookie('teranga_csrf')},
        body:form,credentials:'same-origin',signal:ctrl.signal
      });
    }
    const data=await res.json().catch(()=>({}));
    if(!voiceConversation||turnId!==voiceTurnId)return;
    voiceTranscribing=false;
    if(!res.ok){const error=new Error(data.error||'stt');error.status=res.status;error.retryAfter=res.headers.get('Retry-After')||'';throw error;}
    const text=String(data.text||'').replace(/\s+/g,' ').trim();
    if(/^(stop|arrête|arrete|arrêter|arrete de parler|tais[- ]toi|quitte le mode vocal|sort du mode vocal)[.!?\s]*$/i.test(text)){
      endVoiceMode();
      voiceNote(vt('stopped'));
      return;
    }
    if(!text){
      voiceWaitingForAnswer=false;
      if(++voiceMisses>=VOICE_MAX_MISSES){endVoiceMode();voiceNote(vt('gaveUp'),{sticky:true});return;}
      voiceNote(vt('unclear'));
      resumeIn=280;
      return;
    }
    voiceMisses=0;
    input.value=text;
    input.dispatchEvent(new Event('input',{bubbles:true}));
    await ask(text,true);
  }catch(err){
    voiceWaitingForAnswer=false;
    // Arrêt demandé ou nouveau tour : l'échec d'un envoi abandonné ne dit rien.
    if(voiceConversation&&turnId===voiceTurnId){
      const waitSeconds=err.status===429?Math.min(300,Math.max(1,Number.parseInt(err.retryAfter||'0',10)||5)):0;
      if(!waitSeconds&&++voiceMisses>=VOICE_MAX_MISSES){endVoiceMode();voiceNote(vt('gaveUp'),{sticky:true});return;}
      voiceNote(waitSeconds?vt('tooMany',waitSeconds):vt('failed'),{ms:waitSeconds?waitSeconds*1000:3500});
      resumeIn=waitSeconds?waitSeconds*1000:500;
    }
  }finally{
    clearTimeout(sttTimer);
    if(gen===voiceSttGen){
      voiceSTTBusy=false;voiceTranscribing=false;
      if(voiceSttCtrl===ctrl)voiceSttCtrl=null;
      // Avant, scheduleVoiceCapture() était appelé pendant que voiceSTTBusy était encore vrai : il ne
      // faisait rien, et l'écoute ne reprenait jamais après un texte vide, une erreur de transcription
      // ou du chat. Si une voix est en cours, c'est sa fin qui rouvre le micro.
      if(voiceConversation&&turnId===voiceTurnId&&!inflight&&!voiceSpeaking&&!voiceTtsPlaying&&!voiceTtsQueue.length)scheduleVoiceCapture(resumeIn);
    }
  }
}
function finishVoiceRecording(){
  clearInterval(voiceVADTimer);voiceVADTimer=0;
  const recorder=voiceRecorder;
  voiceRecorder=null;
  if(!recorder)return;
  try{recorder.stop();}catch(_){}
}
async function startVoiceCapture(){
  if(!voiceConversation||voiceSpeaking||inflight||voiceSTTBusy||voiceCaptureBusy)return;
  voiceCaptureBusy=true;
  const turnId=++voiceTurnId;
  try{
    const ok=await ensureVoiceStream();
    if(!voiceConversation||turnId!==voiceTurnId){
      voiceCaptureBusy=false;
      return;
    }
    if(!ok){
      if(rec){try{rec.start();}catch(_){}}
      voiceCaptureBusy=false;
      return;
    }
    voiceChunks=[];voiceSpeechStarted=false;voiceSpeechStartedAt=0;voiceLastLoudAt=0;
    voiceNoiseFloor=.008;voiceNoiseSamples=0;
    voiceSetMicState(true);

    if(MediaRecorder.isTypeSupported('audio/webm;codecs=opus'))voiceRecorderMime='audio/webm;codecs=opus';
    else if(MediaRecorder.isTypeSupported('audio/webm'))voiceRecorderMime='audio/webm';
    else if(MediaRecorder.isTypeSupported('audio/mp4'))voiceRecorderMime='audio/mp4';
    else voiceRecorderMime='';
    voiceRecorder=new MediaRecorder(
      voiceStream,
      voiceRecorderMime?{mimeType:voiceRecorderMime,audioBitsPerSecond:64000}:undefined
    );
    const recorder=voiceRecorder;
    const startedAt=Date.now();
    recorder.ondataavailable=e=>{if(e.data?.size)voiceChunks.push(e.data);};
    recorder.onerror=()=>{if(voiceConversation)scheduleVoiceCapture(350);};
    recorder.onstop=()=>{
      const type=recorder.mimeType||voiceRecorderMime||'audio/webm';
      const blob=new Blob(voiceChunks,{type});
      const hadSpeech=voiceSpeechStarted;
      const speechMs=voiceSpeechStartedAt?Date.now()-voiceSpeechStartedAt:0;
      voiceChunks=[];
      voiceSetMicState(false);
      voiceCaptureBusy=false;
      if(hadSpeech&&speechMs>=VOICE_MIN_SPEECH_MS&&blob.size>900){
        postVoiceAudio(blob,turnId);
      }else if(voiceConversation&&!voiceSpeaking&&!voiceSTTBusy&&!inflight){
        scheduleVoiceCapture(120);
      }
    };
    recorder.start(80);
    const data=voiceMonitorData;
    voiceVADTimer=setInterval(()=>{
      if(!voiceAnalyser||recorder.state==='inactive')return;
      const rms=rmsFromAnalyser();
      const now=Date.now();
      const elapsed=now-startedAt;
      if(!voiceSpeechStarted&&elapsed<VOICE_NOISE_CALIBRATION_MS){
        voiceNoiseSamples++;
        voiceNoiseFloor=voiceNoiseSamples===1?rms:(voiceNoiseFloor*.9+rms*.1);
      }
      const threshold=Math.max(.012,voiceNoiseFloor*2.05+.0055);
      if(rms>threshold){
        if(!voiceSpeechStarted){
          voiceSpeechStarted=true;
          voiceSpeechStartedAt=now;
        }
        voiceLastLoudAt=now;
      }
      // End only after a real speech turn followed by a stable pause.
      if(voiceSpeechStarted&&voiceLastLoudAt&&now-voiceLastLoudAt>VOICE_SILENCE_MS){
        finishVoiceRecording();
      }else if(elapsed>VOICE_MAX_MS){
        finishVoiceRecording();
      }
    },55);
  }catch(_){
    voiceCaptureBusy=false;
    voiceSetMicState(false);
    if(rec){
      try{rec.start();}catch(_){}
    }else{
      endVoiceMode();
      voiceNote(vt('micOff'),{sticky:true});
    }
  }
}
// Bouton « Voix IA auto » : le texte (lu par les lecteurs d'écran, caché derrière l'icône sur téléphone) et aria-pressed.
function setVoiceToggle(on){
  $('voiceToggleText').textContent=on?T[lang].vOn:T[lang].vOff;
  $('voiceToggle').setAttribute('aria-pressed',on?'true':'false');
}
function beginVoiceMode(){
  voiceConversation=true;autoVoice=true;
  LS.setItem('teranga-voice','1');
  document.body.classList.add('voice-active');
  setVoiceToggle(true);
  voiceNotice=null;voiceMisses=0;
  ensureVoiceTicker();
}
function endVoiceMode(){
  clearVoiceSilence();
  voiceConversation=false;voiceWaitingForAnswer=false;
  voiceDraft='';
  voiceTurnId++;
  abortVoiceStt();
  stopVoiceCapture();stopVoiceMonitor();
  if(rec&&listening){try{rec.stop();}catch(_){}}
  document.body.classList.remove('voice-active');
  setVoiceToggle(false);
  renderVoiceState();
}
// Arrêt complet, quelle que soit l'étape : plus d'écoute, plus de voix, plus de réponse en attente.
function stopVoiceConversation(){
  endVoiceMode();
  stopSpeakingForListening();
  if(inflight)inflight.abort();
}
function stopSpeakingForListening(){
  clearVoiceTtsQueue();
  if(audio){
    try{audio.pause();}catch(_){}
    const src=audio.src;
    audio=null;
    if(src)URL.revokeObjectURL(src);
  }
  if('speechSynthesis' in window){
    try{window.speechSynthesis.cancel();}catch(_){}
  }
  voiceSpeaking=false;
  voiceTtsPlaying=false;
  document.body.classList.remove('assistant-speaking');
  // La lecture est coupée : le bouton « Arrêter » redevient « Écouter ».
  if(speakingBtn)resetListenButton(speakingBtn);
}
function finishSpeech(btn){
  voiceSpeaking=false;document.body.classList.remove('assistant-speaking');
  resetListenButton(btn);
  if(voiceConversation&&!inflight&&!voiceSTTBusy){
    voiceWaitingForAnswer=false;
    scheduleVoiceCapture(180);
  }
}
function setupMic(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  // Prefer the same server STT pipeline for all browsers. Browser SpeechRecognition
  // remains a lightweight fallback when MediaRecorder/getUserMedia is unavailable.
  if(SR){
    rec=new SR();rec.continuous=true;rec.interimResults=true;rec.maxAlternatives=1;rec.lang=voiceMap[lang];
    rec.onstart=()=>{voiceSetMicState(true);beginVoiceMode();};
    rec.onresult=e=>{
      if(!voiceConversation)return;
      let finalText='',interimText='';
      for(let i=e.resultIndex;i<e.results.length;i++){
        const part=e.results[i][0]?.transcript||'';
        if(e.results[i].isFinal)finalText+=part+' ';else interimText+=part;
      }
      const preview=(voiceDraft+' '+finalText+' '+interimText).replace(/\s+/g,' ').trim();
      if(preview){input.value=preview;input.dispatchEvent(new Event('input',{bubbles:true}));}
      if(finalText.trim()){
        voiceDraft=(voiceDraft+' '+finalText).replace(/\s+/g,' ').trim();
        clearVoiceSilence();
        voiceSilenceTimer=setTimeout(()=>{
          if(!voiceConversation)return;
          const spoken=voiceDraft.trim();voiceDraft='';
          if(spoken&&!inflight&&!voiceSTTBusy){try{rec.stop();}catch(_){}ask(spoken,true);}
        },850);
      }
    };
    rec.onend=()=>{
      voiceSetMicState(false);
      if(voiceConversation&&!voiceSpeaking&&!voiceWaitingForAnswer&&!inflight&&!voiceCaptureBusy)scheduleVoiceCapture(180);
    };
    rec.onerror=e=>{
      voiceSetMicState(false);
      if(e?.error==='not-allowed'){autoVoice=false;LS.setItem('teranga-voice','0');endVoiceMode();}
      else if(voiceConversation&&!voiceSpeaking&&!inflight)scheduleVoiceCapture(450);
    };
  }
  if(!navigator.mediaDevices?.getUserMedia&&!rec){
    mic.disabled=true;mic.title='Micro non disponible sur ce navigateur';
  }
}
mic.onclick=()=>{
  if(voiceSpeaking){
    stopSpeakingForListening();
    beginVoiceMode();
    startVoiceCapture();
    return;
  }
  if(listening||voiceCaptureBusy){endVoiceMode();return;}
  // Transcription, réflexion ou voix qui se prépare : le micro rouge arrête tout (il restait sans effet).
  if(voiceConversation&&(voiceSTTBusy||inflight||voiceTtsPlaying||voiceTtsQueue.length)){stopVoiceConversation();return;}
  beginVoiceMode();
  startVoiceCapture();
};
$('voiceStop').onclick=()=>{
  if(voiceConversation)stopVoiceConversation();
  else clearVoiceNotice();
  // Le bouton disparaît : le focus clavier revient sur le micro visible au lieu de se perdre.
  const target=[mic,$('heroMic')].find(b=>b&&b.offsetParent);
  if(target)target.focus();
};
$('voiceToggle').onclick=()=>{
  autoVoice=!autoVoice;
  LS.setItem('teranga-voice',autoVoice?'1':'0');
  if(autoVoice){
    beginVoiceMode();
    stopSpeakingForListening();
    startVoiceCapture();
  }else{
    endVoiceMode();
    stopSpeakingForListening();
  }
};
loadFx();
themeInit();restore();setLang(lang);try{const prefill=SS.getItem('teranga-chat-prefill')||'';if(prefill){input.value=prefill;input.focus();SS.removeItem('teranga-chat-prefill');}}catch(_){}
// Teranga Hôtes (/hote/<nom>) : la maison suit la conversation (ses informations vont dans le contexte de l'IA).
const urlHote=(urlParams.get('hote')||'').trim();
if(/^[a-z0-9-]{2,40}$/.test(urlHote)){try{SS.setItem('teranga-hote',urlHote);}catch(_){}}
// ?q=… (fiches lieux, réponses partagées, widget) : question pré-remplie, jamais envoyée sans l'utilisateur.
const urlQuestion=(urlParams.get('q')||'').trim().slice(0,500);
if(urlQuestion&&!input.value){input.value=urlQuestion;input.dispatchEvent(new Event('input'));input.focus();}setupMic();
// Téléphone avant la conversation : la barre du bas est cachée, la question pré-remplie
// (?q=, « revoir mon séjour ») va dans le champ du haut, visible.
(function(){const hi=$('heroInput');if(hi&&input.value&&!input.offsetParent&&hi.offsetParent){hi.value=input.value;input.value='';hi.focus();}})();
// Seule exception : la question écrite ou choisie par le visiteur sur la page d'une maison d'hôtes part tout de
// suite ; l'adresse est nettoyée pour qu'un rechargement ne la renvoie pas.
if(urlQuestion&&/^[a-z0-9-]{2,40}$/.test(urlHote)){input.value='';const hi=$('heroInput');if(hi)hi.value='';try{window.history.replaceState(null,'',location.pathname);}catch(_){}  /* « history » est la conversation */ask(urlQuestion);}

// Accueil Découverte. Le même champ et ses gestionnaires restent disponibles pendant le chat.
(function accueilDecouverte(){
  const cadre = $('escales');
  if (!cadre || document.body.dataset.fete === 'joj') return;
  const couverture = cadre.querySelector('.escale-cover');
  const autres = $('autresEscales');
  const cartes = autres.querySelectorAll('button');
  const lien = $('escaleLien');
  const pause = $('escalePause');
  const dock = document.querySelector('.dock');
  const grand = matchMedia('(min-width:721px) and (min-height:541px) and (forced-colors:none)');
  const reduire = matchMedia('(prefers-reduced-motion: reduce)');
  const destinations = [
    {id:'saint-louis', nom:'Saint-Louis', url:'/lieux/saint-louis'},
    {id:'dakar', nom:'Dakar', url:'/visiter-dakar'},
    {id:'casamance', nom:'Casamance', url:'/regions/ziguinchor'},
    {id:'touba', nom:'Touba', url:'/lieux/touba'},
    {id:'saly', nom:'Saly', url:'/lieux/saly'},
    {id:'thies', nom:'Thiès', url:'/lieux/thies'},
    {id:'ziguinchor', nom:'Ziguinchor', url:'/lieux/ziguinchor'},
    {id:'kedougou', nom:'Kédougou', url:'/lieux/kedougou'},
    {id:'mbour', nom:'Mbour', url:'/lieux/mbour'}
  ];
  const traductions = {
    fr:['Escale du jour','Découvrir la ville','Explorer la région','D’autres escapades','Mettre en pause le défilement','Reprendre le défilement'],
    en:['Today’s destination','Discover the city','Explore the region','More destinations','Pause slideshow','Play slideshow'],
    wo:['Bés bi','Xool dëkk bi','Xool gox bi','Yeneen dëkk','Taxawal','Kontineel']
  };
  let numero = 0, minuteur, arret = false, visible = true, survol = false;
  let depart = null;
  const doigts = new Set();
  const accueilConversation = {
    fr: {
      titre:'Que veux-tu savoir sur le Sénégal ?', plus:'Autres idées de questions',
      idees:[
        ['Créer mon CV','Comment faire mon premier CV ?'],
        ['Écrire ma lettre de motivation','Comment rédiger ma lettre de motivation ?'],
        ['Aller à Gorée','Où prendre la chaloupe pour Gorée ?'],
        ['Préparer mon entretien','Comment préparer mon entretien d’embauche ?'],
        ['Apprendre à compter','Comment compter de un à dix en wolof ?'],
        ['Se déplacer à Dakar','Comment préparer mon trajet à Dakar ?']
      ]
    },
    en: {
      titre:'What would you like to know about Senegal?', plus:'More question ideas',
      idees:[
        ['Create my CV','How do I write my first CV?'],
        ['Write my cover letter','How do I write a cover letter?'],
        ['Visit Gorée','Where can I take the ferry to Gorée?'],
        ['Prepare for an interview','How do I prepare for a job interview?'],
        ['Learn to count','How do I count from one to ten in Wolof?'],
        ['Getting around Dakar','How do I plan my journey in Dakar?']
      ]
    },
    wo: {
      titre:'Lan nga bëgg a xam ci Senegaal ?', plus:'Yeneen laaj',
      idees:[
        ['Def sama CV','Naka laay defe sama CV bu njëkk ?'],
        ['Bataaxalu liggéey','Naka laay binde bataaxalu ñaan liggéey ?'],
        ['Dem Gore','Fan laay jële gaalu Gore ?'],
        ['Waajal sama entretien','Naka laay waajale sama entretien bu liggéey ?'],
        ['Jàng waññ','Naka lañuy waññe benn ba fukk ci wolof ?'],
        ['Doxantu ci Ndakaaru','Naka laay waajale sama tukki ci Ndakaaru ?']
      ]
    }
  };
  const idees = $('idees');
  const raccourcis = idees.querySelectorAll('button');
  const plus = document.querySelectorAll('.plus-idees');
  let debutIdees = 0;
  function afficherIdees(){
    const textes = accueilConversation[lang] || accueilConversation.fr;
    $('questionSenegal').textContent = textes.titre;
    plus.forEach(b => b.setAttribute('aria-label', textes.plus));
    raccourcis.forEach((b,i) => {
      const [nom,question] = textes.idees[debutIdees+i];
      b.querySelector('span').textContent = nom;
      b.dataset.question = question;
    });
  }
  plus.forEach(b => b.addEventListener('click', () => {
    debutIdees = debutIdees ? 0 : raccourcis.length;
    afficherIdees();
  }));
  raccourcis.forEach(b => b.addEventListener('click', () => {
    const champ = grand.matches ? input : $('heroInput');
    const question = b.dataset.question;
    const brouillon = champ.value.trim();
    const texte = brouillon ? brouillon + ' ' + question : question;
    if (!brouillon.endsWith(question) && texte.length <= champ.maxLength){
      champ.value = texte;
      champ.dispatchEvent(new Event('input',{bubbles:true}));
    }
    champ.focus();
  }));
  function libelles(){
    return traductions[document.documentElement.lang] || traductions.fr;
  }
  function afficher(index){
    numero = index;
    const choix = destinations[index];
    const textes = libelles();
    couverture.dataset.escale = choix.id;
    $('escaleRubrique').textContent = textes[0];
    $('escaleNom').textContent = choix.nom;
    lien.href = choix.url;
    lien.querySelector('span').textContent = textes[choix.id === 'casamance' ? 2 : 1];
    $('titreEscales').textContent = textes[3];
    cartes.forEach((carte, i) => {
      const autre = destinations[(index + i + 1) % destinations.length];
      carte.dataset.escale = autre.id;
      carte.querySelector('span').textContent = autre.nom;
    });
  }
  function programmer(){
    clearTimeout(minuteur);
    pause.hidden = reduire.matches;
    pause.classList.toggle('paused', arret);
    pause.setAttribute('aria-label', libelles()[arret ? 5 : 4]);
    const cible = document.activeElement;
    // Un bouton touché peut garder le focus après le geste. Préserver la pause au clavier.
    const carteAuClavier = autres.contains(cible) && cible.matches(':focus-visible');
    if (doigts.size || arret || reduire.matches || !visible || document.hidden || survol ||
        document.body.classList.contains('has-chat') || document.body.classList.contains('voice-active') ||
        cible === lien || carteAuClavier || cible === input || cible === $('heroInput') ||
        input.value.trim() || $('heroInput').value.trim()) return;
    minuteur = setTimeout(() => {
      afficher((numero + 1) % destinations.length);
      programmer();
    }, 8000);
  }
  function placerQuestion(){
    const accueil = !document.body.classList.contains('has-chat');
    if (grand.matches && accueil){
      if (dock.parentNode !== hero) idees.before(dock);
    } else if (dock.parentNode === hero) $('tabbar').before(dock);
    $('heroInput').placeholder = T[lang].ph;
    input.placeholder = T[lang].ph;
    programmer();
  }
  pause.hidden = false;
  pause.addEventListener('click', () => { arret = !arret; programmer(); });
  function choisir(index){
    afficher((index + destinations.length) % destinations.length);
    $('escaleAnnonce').textContent = $('escaleNom').textContent;
    programmer();
  }
  cartes.forEach(carte => carte.addEventListener('click', () => {
    choisir(destinations.findIndex(d => d.id === carte.dataset.escale));
  }));
  function terminerGeste(e){
    for (const doigt of e.changedTouches) doigts.delete(doigt.identifier);
    const debut = depart;
    depart = null;
    if (e.type === 'touchend' && debut && !e.touches.length){
      const fin = e.changedTouches[0];
      const dx = fin.clientX - debut.clientX;
      const dy = fin.clientY - debut.clientY;
      // Laisser le défilement vertical et le zoom au navigateur.
      if (Math.abs(dx) >= 45 && Math.abs(dx) > 1.5 * Math.abs(dy)){
        if (e.cancelable) e.preventDefault();
        choisir(numero + (dx < 0 ? 1 : -1));
        return;
      }
    }
    programmer();
  }
  [couverture, autres].forEach(zone => {
    zone.addEventListener('keydown', e => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      choisir(numero + (e.key === 'ArrowRight' ? 1 : -1));
    });
    zone.addEventListener('touchstart', e => {
      for (const doigt of e.changedTouches) doigts.add(doigt.identifier);
      depart = e.touches.length === 1 ? e.touches[0] : null;
      clearTimeout(minuteur);
    }, {passive:true});
    zone.addEventListener('touchcancel', terminerGeste);
    zone.addEventListener('touchend', terminerGeste);
  });
  [lien, autres].forEach(zone => {
    zone.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { survol = true; programmer(); } });
    zone.addEventListener('pointerleave', () => { survol = false; programmer(); });
  });
  document.addEventListener('visibilitychange', programmer);
  document.addEventListener('focusin', programmer);
  document.addEventListener('focusout', () => queueMicrotask(programmer));
  [input, $('heroInput')].forEach(champ => champ.addEventListener('input', programmer));
  reduire.addEventListener('change', programmer);
  grand.addEventListener('change', placerQuestion);
  new MutationObserver(placerQuestion).observe(document.body,{attributes:true,attributeFilter:['class']});
  new MutationObserver(() => { afficher(numero); afficherIdees(); placerQuestion(); }).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  if ('IntersectionObserver' in window){
    new IntersectionObserver(([entree]) => {
      visible = entree.isIntersecting;
      programmer();
    }).observe(cadre);
  }
  afficher(0);
  afficherIdees();
  placerQuestion();
})();
