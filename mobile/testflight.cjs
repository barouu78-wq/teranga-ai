// Préparation locale uniquement. Pas de connexion Apple, compilation distante ou envoi.
const fs=require('node:fs');
const path=require('node:path');
const {preparePreview}=require('./essai.cjs');

function configureApple(app,eas,id='fr.terangaai.mobile'){
  const project=app.expo?.extra?.eas?.projectId;
  if(app.expo?.slug!=='teranga-mobile'||!/^([a-f0-9]{8}-)([a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(project||''))
    throw Error('Vérifier le lien EAS de Teranga avec eas project:info avant de continuer.');
  if(!/^[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$/.test(id)||id.toLowerCase()==='fr.terangaai.preview')
    throw Error('Vérifier l’identifiant iOS pour TestFlight.');
  const ios={...app.expo.ios,bundleIdentifier:id};
  const testflight={distribution:'store',environment:'production',env:{APP_VARIANT:'testflight'},ios:{autoIncrement:true,simulator:false}};
  return {
    app:{...app,expo:{...app.expo,ios}},
    eas:{...eas,cli:{...eas.cli,appVersionSource:'remote'},build:{...eas.build,testflight}}
  };
}
function prepareApple(id){
  const {app,eas}=configureApple(require('./app.json'),require('./eas.json'),id);
  require('./preparer.js');
  const dir=preparePreview();
  for(const [name,value] of [['app.json',app],['eas.json',eas]])
    fs.writeFileSync(path.join(dir,name),JSON.stringify(value,null,2)+'\n');
  return dir;
}
if(require.main===module){
  try{console.log(prepareApple(process.argv[2]));}
  catch(error){console.error(error.message);process.exitCode=1;}
}
module.exports={configureApple,prepareApple};
