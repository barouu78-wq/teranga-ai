const {spawnSync}=require('node:child_process');
const steps=['install --no-audit','test','run compatibilite','exec --yes -- expo-doctor','audit --audit-level=high','run export:android','run export:ios','run tunnel'];
function localEnv(env){
  const copy={...env};
  for(const key of Object.keys(copy)){
    if(['APP_VARIANT','EAS_NO_VCS','EAS_PROJECT_ROOT'].includes(key.toUpperCase()))delete copy[key];
  }
  return copy;
}
function run(execute,{installed=false,checkOnly=false,quick=false}={}){
  const plan=steps.slice(installed?1:0,checkOnly?-1:undefined)
    .filter(step=>!(quick&&installed&&!checkOnly&&step.startsWith('run export:')));
  for(const [index,step] of plan.entries()){
    const status=execute(step,index+1,plan.length);
    if(status!==0)return status||1;
  }
  return 0;
}
if(require.main===module){
  const here={cwd:__dirname,encoding:'utf8',env:localEnv(process.env)};
  const checkOnly=process.argv.includes('--controle');
  const quick=!checkOnly&&process.argv.includes('--rapide');
  const win=process.platform==='win32';
  function npm(step,stdio){
    const command=win?'cmd.exe':'npm';
    const args=win?['/d','/c','npm.cmd '+step]:step.split(' ');
    return spawnSync(command,args,{...here,stdio}).status;
  }
  const branch=spawnSync('git',['branch','--show-current'],here);
  if(branch.status!==0||branch.stdout.trim()!=='mobile-expo'){
    console.error('Arrêt. Ouvre le dossier TerangaMobile de la branche mobile-expo.');
    process.exitCode=1;
  }else{
    const resume=quick||checkOnly||process.argv.includes('--reprise');
    const installed=resume&&npm('ls --depth=0','ignore')===0;
    if(installed)console.log('Dépendances présentes. Installation ignorée.');
    if(quick)console.log(installed?'Expo Go · démarrage rapide sans exports Android et iOS.':'Dépendances à vérifier · retour à la procédure complète.');
    if(checkOnly&&!installed){
      console.error('Dépendances manquantes ou incompatibles. Relance avec --reprise.');
      process.exitCode=1;
    }else process.exitCode=run((step,number,total)=>{
      console.log('\nTeranga · '+number+'/'+total+' · npm '+step);
      const status=npm(step,'inherit');
      if(status!==0)console.error('Arrêt pendant npm '+step+'. Vérifie le message ci-dessus.');
      return status;
    },{installed,checkOnly,quick});
  }
}
module.exports={run,localEnv};
