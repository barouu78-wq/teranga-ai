import Storage from '@react-native-async-storage/async-storage';
import {Alert} from 'react-native';
import * as Secure from 'expo-secure-store';
import {AESEncryptionKey,AESKeySize,AESSealedData,aesEncryptAsync,aesDecryptAsync} from 'expo-crypto';
const {tr}=require('./langue');

const secret='teranga.coffre.v1';
const prefix='teranga:gcm:1:';
const names=['teranga.candidature.v1','teranga.document.v1.cv','teranga.document.v1.lettre','teranga.carnet.v1','teranga.voyage.v1'];
const personal=name=>names.includes(name)||name.startsWith('teranga.archive.v1.');
const keys=async()=>(await Storage.getAllKeys()).filter(personal);
const bytes=text=>new TextEncoder().encode(text);

// Une file commune empêche deux créations de clé ou une migration après effacement.
let queue=Promise.resolve();
function run(action){
  const task=queue.then(action);
  queue=task.catch(()=>{});
  return task;
}
async function key(create){
  let encoded=await Secure.getItemAsync(secret);
  if(encoded===null){
    if(!create)throw Error('Clé indisponible');
    for(const name of await keys()){
      if((await Storage.getItem(name))?.startsWith(prefix))throw Error('Clé indisponible');
    }
    const generated=await AESEncryptionKey.generate(AESKeySize.AES256);
    encoded=await generated.encoded('base64');
    await Secure.setItemAsync(secret,encoded,{keychainAccessible:Secure.WHEN_UNLOCKED_THIS_DEVICE_ONLY});
    if(await Secure.getItemAsync(secret)!==encoded)throw Error('Clé non enregistrée');
  }
  return AESEncryptionKey.import(encoded,'base64');
}
async function open(name,value,k){
  const sealed=AESSealedData.fromCombined(value.slice(prefix.length));
  return new TextDecoder().decode(await aesDecryptAsync(sealed,k,{additionalData:bytes(name)}));
}
async function write(name,text){
  const k=await key(true);
  const sealed=await aesEncryptAsync(bytes(text),k,{additionalData:bytes(name)});
  const value=prefix+await sealed.combined('base64');
  if(await open(name,value,k)!==text)throw Error('Vérification impossible');
  await Storage.setItem(name,value);
}
async function read(name){
  const raw=await Storage.getItem(name);
  if(raw===null)return null;
  if(raw.startsWith(prefix))return open(name,raw,await key(false));
  // Ne jamais réécrire une ancienne valeur illisible.
  try{JSON.parse(raw);}catch{return raw;}
  await write(name,raw);
  return raw;
}
export const getItem=name=>run(()=>read(name));
export const setItem=(name,text)=>run(()=>write(name,text));
export const removeItem=name=>run(()=>Storage.removeItem(name));
export const multiGet=names=>run(async()=>{
  const rows=[];
  for(const name of names)rows.push([name,await read(name)]);
  return rows;
});
export const migrate=()=>run(async()=>{
  for(const name of await keys()){
    const raw=await Storage.getItem(name);
    if(raw!==null&&!raw.startsWith(prefix))await read(name);
  }
});
const erase=()=>run(async()=>{
  const selected=await keys();
  if(selected.length)await Storage.multiRemove(selected);
  if((await keys()).length)throw Error(tr('Effacement incomplet'));
  await Secure.deleteItemAsync(secret);
});

export function confirmErase(done){
  Alert.alert(tr('Effacer mes données personnelles ?'),
    tr('Sur ce téléphone, les brouillons, CV, lettres, discussions de tous les profils, favoris, itinéraire et PDF temporaires seront supprimés. Les fichiers déjà exportés et les réglages resteront intacts.'),[
      {text:tr('Annuler'),style:'cancel'},
      {text:tr('Effacer'),style:'destructive',onPress:async()=>{
        try{
          await erase();
          done();
          Alert.alert(tr('Données personnelles effacées'));
        }catch{Alert.alert(tr('Effacement incomplet'),tr('Réessaie pour supprimer les données restantes.'));}
      }}
    ]);
}
