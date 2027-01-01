// Couleurs de l’accueil dans templates/home.html.
const common={bubble:'#47341d',gold:'#e8b04b',onGold:'#201c16',sea:'#231f17'};
const day={dark:false,...common,paper:'#fffbf3',card:'#ffffff',ink:'#201c16',accent:'#875402',
  muted:'#6f675b',soft:'#f1ead8',line:'#e8e1d5',primary:'#231f17',onPrimary:'#fffbf3',error:'#963f20'};
const night={dark:true,...common,paper:'#1b1916',card:'#2a2723',ink:'#fff7ea',accent:'#e8b04b',
  muted:'#c7bcac',soft:'#332f29',line:'#443f39',primary:'#e8b04b',onPrimary:'#201c16',error:'#ffa88c'};
// Les anciennes palettes Océan et Latérite gardent leur jour ou leur nuit, aux couleurs de la savane.
const readTheme=value=>/^(?:\w+:)?night$/.test(value);
module.exports={day,night,readTheme};
