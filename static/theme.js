// Thème du site, partagé par l'accueil et toutes les pages.
// Mode « auto » (par défaut) : jour = « Vert Sénégal », nuit (18 h–6 h,
// heure du visiteur) = « Nuit verte ». Un choix manuel vaut jusqu'à la prochaine bascule.
// Les grandes fêtes ajoutent une touche (data-fete) sans changer la base.
(function(){
  var KEY='teranga-theme';
  // Dates des fêtes religieuses : estimations (calendrier lunaire), à ajuster
  // selon l'annonce officielle. Format : [mois, jour] de début, durée en jours.
  var FETES={
    // joj : JOJ Dakar 2026, du 31 octobre au 13 novembre inclus (14 jours).
    2026:{korite:[3,20,2],tabaski:[5,27,2],magal:[8,2,2],joj:[10,31,14]},
    2027:{korite:[3,10,2],tabaski:[5,17,2],magal:[7,23,2]}
  };
  // Les anciennes versions enregistraient « light » ou « dark » au moindre
  // clic, ce qui bloquait le mode automatique. On remet tout le monde en
  // « auto » une seule fois ; les choix faits ensuite sont respectés.
  var VERSION_KEY='teranga-theme-v',VERSION='2';
  try{
    if(localStorage.getItem(VERSION_KEY)!==VERSION){
      localStorage.removeItem(KEY);
      localStorage.setItem(VERSION_KEY,VERSION);
    }
  }catch(e){}
  var UNTIL=KEY+'-until';
  function nextSwitch(now){
    var next=new Date(now.getTime()), hour=now.getHours();
    next.setHours(hour<6 ? 6 : hour<18 ? 18 : 30,0,0,0);
    return next.getTime();
  }
  function readMode(){
    try{
      var v=localStorage.getItem(KEY);
      if(v==='light'||v==='dark'){
        var until=Number(localStorage.getItem(UNTIL));
        // Les choix enregistrés avant cette version n'avaient pas de date de fin.
        if(!until){localStorage.setItem(UNTIL,String(nextSwitch(new Date())));return v;}
        if(Date.now()<until)return v;
        localStorage.removeItem(KEY);
        localStorage.removeItem(UNTIL);
      }
    }catch(e){}
    return 'auto';
  }
  function saveMode(mode){
    try{
      if(mode==='auto')localStorage.removeItem(UNTIL);
      else localStorage.setItem(UNTIL,String(nextSwitch(new Date())));
      localStorage.setItem(KEY,mode);
    }catch(e){}
    refresh();
  }
  function isNight(date){var h=(date||new Date()).getHours();return h>=18||h<6;}
  function resolve(mode,date){return mode==='dark'||(mode==='auto'&&isNight(date))?'dark':'light';}
  // Fête mal saisie (nombre manquant ou faux) : jamais affichée, plutôt qu'une fête qui ne finit pas.
  function valid(f){
    return !!f&&f.length===3&&f[0]>=1&&f[0]<=12&&f[1]>=1&&f[1]<=31&&f[2]>=1&&f[2]<=31;
  }
  // Fin exclue : le jour qui suit le dernier jour, à minuit, heure du visiteur.
  function within(date,month,day,days){
    var start=new Date(date.getFullYear(),month-1,day);
    var end=new Date(date.getFullYear(),month-1,day+days);
    return date>=start&&date<end;
  }
  // Dates d'une fête pour une année ({start:[année,mois,jour],days}), ou null : une seule copie des dates (home.js).
  function range(name,year){
    var f=(FETES[year]||{})[name];
    return valid(f)?{start:[year,f[0],f[1]],days:f[2]}:null;
  }
  function fete(date){
    date=date||new Date();
    try{var forced=new URLSearchParams(location.search).get('fete');if(forced)return forced;}catch(e){}
    var m=date.getMonth()+1,d=date.getDate();
    if(m===4&&d>=3&&d<=5)return 'independance';
    if((m===12&&d===31)||(m===1&&d===1))return 'nouvel-an';
    var year=FETES[date.getFullYear()]||{};
    for(var name in year){var f=year[name];if(valid(f)&&within(date,f[0],f[1],f[2]))return name;}
    return '';
  }
  function apply(target){
    var mode=readMode(),theme=resolve(mode);
    (target||document.documentElement).dataset.theme=theme;
    return {mode:mode,theme:theme};
  }
  window.terangaTheme={readMode:readMode,saveMode:saveMode,resolve:resolve,isNight:isNight,fete:fete,range:range,apply:apply};
  var timer;
  function refresh(){
    clearTimeout(timer);
    var state=apply();
    window.dispatchEvent(new CustomEvent('teranga-theme-change',{detail:state}));
    var now=new Date();
    timer=setTimeout(refresh,nextSwitch(now)-now.getTime());
  }
  refresh();
  window.addEventListener('pageshow',refresh);
  document.addEventListener('visibilitychange',function(){if(!document.hidden)refresh();});
  window.addEventListener('storage',function(e){
    if(e.key===KEY||e.key===UNTIL||e.key===null)refresh();
  });
})();
