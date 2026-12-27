const {spawnSync}=require('node:child_process');
const steps=['install --no-audit','test','run compatibilite','audit --audit-level=high','run export:android','run export:ios','run tunnel'];
function run(execute){
  for(const step of steps){
    const status=execute(step);
    if(status!==0)return status||1;
  }
  return 0;
}
if(require.main===module){
  const here={cwd:__dirname,encoding:'utf8'};
  const branch=spawnSync('git',['branch','--show-current'],here);
  if(branch.status!==0||branch.stdout.trim()!=='mobile-expo'){
    console.error('Arrêt. Ouvre le dossier TerangaMobile de la branche mobile-expo.');
    process.exitCode=1;
  }else{
    process.exitCode=run(step=>{
      console.log('\nTeranga · npm '+step);
      const win=process.platform==='win32';
      const command=win?'cmd.exe':'npm';
      const args=win?['/d','/c','npm.cmd '+step]:step.split(' ');
      const result=spawnSync(command,args,{...here,stdio:'inherit'});
      if(result.status!==0)console.error('Arrêt pendant npm '+step+'. Vérifie le message ci-dessus.');
      return result.status;
    });
  }
}
module.exports={run};
