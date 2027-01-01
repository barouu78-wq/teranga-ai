// Crée un projet autonome dans un nouveau dossier temporaire, sans envoi à Expo.
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {isDeepStrictEqual}=require('node:util');
const pkg=require('./package.json');

const sources=[
  'App.jsx','DeviceTools.jsx','DirectoryScreen.jsx','Discussion.jsx','Documents.jsx',
  'Gallery.jsx','ChatPhotos.jsx','PhotoViewer.jsx','MediaTools.jsx','Online.jsx','PracticalScreen.jsx','Recovery.jsx','Session.jsx','TripScreen.jsx',
  'archive.js','brouillon.js','coffre.js','calendar.js','chat.js','device.js','directory.js','documentModel.js','cvModeles.js','policesCv.js','policesCv-LICENCE.txt','explorer.js',
  'guide.js','langue.js','english.js','media.js','navigation.js','palette.js','photoCache.js','photosLieux.json','practical.js','reading.js',
  'theme.js','trip.js','services.json','catalogue.json','baobab.png','cv-corniche.png','cv-kedougou.png','cv-saloum.png','cv-manjak.png','cv-goree.png','cv-plateau.png','icone.png','icone-android.png',
  'savane-mobile.webp','savane-mobile-nuit.webp'
];
function verifyLock(lock){
  if(!isDeepStrictEqual(lock?.packages?.['']?.dependencies,pkg.dependencies)){
    throw Error('Verrou absent ou obsolète. Exécuter npm install dans mobile.');
  }
  for(const entry of Object.values(lock.packages)){
    if(entry.link || (entry.resolved && !/^https:\/\/registry\.npmjs\.org\/[^?#]+$/.test(entry.resolved))){
      throw Error('Dépendance hors du registre public npm. Vérifier le verrou avant de continuer.');
    }
  }
}

function preparePreview(parent=os.tmpdir(),lock){
  if(lock===undefined) {
    const file=path.join(__dirname,'package-lock.json');
    if(fs.existsSync(file))lock=JSON.parse(fs.readFileSync(file,'utf8'));
  }
  verifyLock(lock);
  const files=['app.json','app.config.js','eas.json','index.js',...sources.map(name=>'src/'+name)];
  if(!fs.lstatSync(path.join(__dirname,'src')).isDirectory())throw Error('Dossier src incorrect.');
  for(const file of files){
    if(!fs.lstatSync(path.join(__dirname,file)).isFile())throw Error('Fichier standard attendu pour '+file);
  }
  const dir=fs.mkdtempSync(path.join(parent,'TerangaTest-'));
  fs.mkdirSync(path.join(dir,'src'));
  for(const file of files)fs.copyFileSync(path.join(__dirname,file),path.join(dir,file));
  const scripts={start:'expo start --go','export:android':pkg.scripts['export:android'],'export:ios':pkg.scripts['export:ios']};
  fs.writeFileSync(path.join(dir,'package.json'),JSON.stringify({...pkg,scripts},null,2));
  fs.writeFileSync(path.join(dir,'package-lock.json'),JSON.stringify(lock,null,2));
  fs.writeFileSync(path.join(dir,'.easignore'),['node_modules/','dist/','.expo/','.env*','.git/','*.jks','*.keystore','*.p8','*.p12','*.mobileprovision','credentials.json',''].join('\n'));
  return dir;
}

if(require.main===module){
  require('./preparer.js');
  const dir=preparePreview();
  console.log('Dossier de test local créé sans envoi ni signature.');
  console.log(dir);
}
module.exports={preparePreview,verifyLock};
