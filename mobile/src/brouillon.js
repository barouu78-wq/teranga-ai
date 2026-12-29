// Candidature en cours gardée sur le téléphone, sans la photo ni le fichier joint.
const {templates,tones}=require('./documentModel');
const draftKey='teranga.candidature.v1';
const modes=['cv','lettre'];
const fields=['nom','contact','poste','entreprise','offre','parcours','corps','guide','motivation','exemple',
  'disponibilite','precision','formation','competences','langues'];
const keep=(source,names)=>Object.fromEntries(names.filter(name=>['string','boolean'].includes(typeof source?.[name]))
  .map(name=>[name,source[name]]));
const both=read=>Object.fromEntries(modes.map(mode=>[mode,read(mode)]));

function packDraft({form,drafts,styles,colors}){
  const kept=keep(form,fields);
  if(!drafts.cv&&!drafts.lettre&&!Object.values(kept).some(v=>typeof v==='string'&&v.trim()))return null;
  return JSON.stringify({form:kept,drafts,styles,colors});
}
function readDraft(raw){
  try{
    const value=JSON.parse(raw);
    const form=keep(value.form,fields);
    const drafts=both(mode=>{
      const draft=keep(value.drafts?.[mode],['text','original','origin','context','notes','letter']);
      return typeof draft.text==='string'&&modes.includes(draft.origin)?draft:null;
    });
    if(!Object.keys(form).length&&!drafts.cv&&!drafts.lettre)return null;
    return {form,drafts,
      styles:both(mode=>Object.hasOwn(templates,value.styles?.[mode])?value.styles[mode]:'teranga'),
      colors:both(mode=>Object.hasOwn(tones,value.colors?.[mode])?value.colors[mode]:'')};
  }catch{return null;}
}
module.exports={draftKey,packDraft,readDraft};
