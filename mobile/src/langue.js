// Textes de l’interface. La clé est le texte français ; sans traduction, le français s’affiche.
// Le wolof n’a pas de dictionnaire tant qu’un locuteur ne l’a pas relu : les menus restent alors en français.
const english=require('./english');
let current='fr';
function setLanguage(code){current=code;}
function tr(text){
  return current==='en'&&Object.hasOwn(english,text)?english[text]:text;
}
module.exports={setLanguage,tr};
