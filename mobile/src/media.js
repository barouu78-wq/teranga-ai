const {transport}=require('./chat');
const docx='application/vnd.openxmlformats-officedocument.wordprocessingml.document';
const limit=2*1024*1024;
function piece(name,type,data){
  if(!['application/pdf',docx,'image/jpeg'].includes(type))throw Error('Choisis un PDF, un fichier Word .docx ou une photo.');
  if(!data||data.length>4*Math.ceil(limit/3)||data.length*3/4-(data.endsWith('==')?2:data.endsWith('=')?1:0)>limit)
    throw Error('Choisis un fichier non vide de 2 Mo maximum.');
  return {nom:name.slice(-80),type,donnees:data};
}
function photoURL(item){
  if(!item.photo||!item.title)return null;
  return 'https://teranga-ai.fr/explorer-image?query='+encodeURIComponent(item.photo)+'&title='+encodeURIComponent(item.title)+'&w=800';
}
function dictation(audio,language){
  return transport({audio,language},true);
}
function pickerCopy(root,uri){
  if(!root?.startsWith('file:///')||typeof uri!=='string')return false;
  const prefix=root.replace(/\/+$/,'')+'/DocumentPicker/';
  return uri.startsWith(prefix)&&/^[a-f0-9-]+\.(pdf|docx)$/i.test(uri.slice(prefix.length));
}
function cacheFile(root,uri){
  if(!root?.startsWith('file:///')||typeof uri!=='string'||!uri.startsWith('file:///'))return false;
  const prefix=root.replace(/\/+$/,'')+'/';
  if(!uri.startsWith(prefix))return false;
  let path;
  try{path=decodeURIComponent(uri.slice(prefix.length));}catch{return false;}
  return !!path&&!path.split('/').includes('..')&&!/[?#]/.test(path);
}
function expiredExport(name,now=Date.now()){
  const match=/^(?:CV|Lettre)-(\d{13})\.pdf$/.exec(name);
  return !!match&&now-Number(match[1])>=86400000;
}
module.exports={pickerCopy,cacheFile,expiredExport,piece,docx,limit,photoURL,dictation};
