// Couleurs de l’accueil dans templates/home.html.
const common={bubble:'#47341d',gold:'#e8b04b',onGold:'#201c16',sea:'#231f17'};
const day={dark:false,...common,paper:'#fffbf3',card:'#ffffff',ink:'#201c16',accent:'#875402',
  muted:'#6f675b',soft:'#f1ead8',line:'#e8e1d5',primary:'#231f17',onPrimary:'#fffbf3',error:'#963f20'};
const night={dark:true,...common,paper:'#1b1916',card:'#2a2723',ink:'#fff7ea',accent:'#e8b04b',
  muted:'#c7bcac',soft:'#332f29',line:'#443f39',primary:'#e8b04b',onPrimary:'#201c16',error:'#ffa88c'};
const ocean={sea:'#073842',bubble:'#10505c',gold:'#64ddcc',onGold:'#072e36'};
const laterite={sea:'#492537',bubble:'#693345',gold:'#ffae78',onGold:'#381723'};
const families={
  savane:{label:'Savane',day,night},
  ocean:{label:'Océan',day:{...day,...ocean,paper:'#f1faf9',card:'#ffffff',ink:'#092f38',accent:'#006961',
    muted:'#3d6066',soft:'#d8efec',line:'#badbd8',primary:'#09595c',onPrimary:'#ffffff'},
    night:{...night,...ocean,paper:'#081e29',card:'#112e3a',ink:'#edfffb',accent:'#79e4d3',
      muted:'#accdd2',soft:'#1b414c',line:'#305460',primary:'#64ddcc',onPrimary:'#072e36'}},
  laterite:{label:'Latérite',day:{...day,...laterite,paper:'#fff7f0',card:'#ffffff',ink:'#391d2b',accent:'#993816',
    muted:'#70505a',soft:'#f9e3d6',line:'#ebccbd',primary:'#8e321d',onPrimary:'#ffffff'},
    night:{...night,...laterite,paper:'#241320',card:'#36202e',ink:'#fff5ed',accent:'#ffb783',
      muted:'#e4bbc5',soft:'#502d3d',line:'#704454',primary:'#ffae78',onPrimary:'#381723'}}
};
function themeValue(family,isNight){
  return (family==='savane'?'':family+':')+(isNight?'night':'day');
}
function readTheme(value){
  for(const family of Object.keys(families))for(const isNight of [false,true]){
    if(themeValue(family,isNight)===value)return {family,isNight};
  }
  return {family:'savane',isNight:false};
}
module.exports={day,night,families,readTheme,themeValue};
