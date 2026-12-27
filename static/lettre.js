// Lettre de motivation (/lettre-de-motivation, 4 décembre 2026) : envoie le parcours (et l'offre) à /api/lettre, puis
// compose la lettre : en-tête avec les coordonnées, lieu et date, objet, « Madame, Monsieur », le corps écrit par l'IA,
// la formule de politesse et le nom. Les coordonnées ne quittent jamais ce navigateur. Tout le texte venu de l'IA passe
// par textContent, jamais par innerHTML. Rien n'est gardé dans le navigateur, ni la lettre ni les coordonnées : sur un
// téléphone partagé ou au cybercafé, la personne suivante ne les retrouve pas (alerte CodeQL de #738). On copie la
// lettre ou on la télécharge en PDF. Seul le CV déjà fait sur /cv est relu, s'il existe.
(function(){
  'use strict';
  const $=id=>document.getElementById(id);
  const CLE_CV='teranga-cv';
  const ERREUR='La lettre n’a pas pu être écrite. Réessaie dans un moment.';
  const AIDE_PARCOURS='Écris ton parcours en quelques phrases : tes études, puis un travail, un stage ou un petit job.';
  const POLITESSE='Je vous prie d’agréer, Madame, Monsieur, l’expression de mes salutations distinguées.';

  function erreur(t){$('lmErreur').textContent=t||'';}
  function lire(cle){try{return JSON.parse(localStorage.getItem(cle)||'null');}catch(_){return null;}}
  // Étapes comptées par le serveur chaque mois, sans rien de ce que la personne écrit (routes/monetization.py).
  const signales=new Set();
  function etape(nom){
    if(signales.has(nom))return;
    signales.add(nom);
    try{fetch('/cv/etape/'+nom,{cache:'no-store',keepalive:true,credentials:'omit'}).catch(()=>{});}catch(_){}
  }
  function type(){return document.querySelector('input[name="type"]:checked').value;}
  function afficherType(){
    const offre=type()==='offre';
    $('lmBlocOffre').hidden=!offre;$('lmBlocEntreprise').hidden=offre;
    $('lmPosteAide').hidden=!offre;erreur('');
  }

  // --- CV déjà fait sur ce téléphone (/cv) : résumé en texte pour le parcours, coordonnées pour l'en-tête ---
  function cvGarde(){const d=lire(CLE_CV);return d&&d.cv&&typeof d.cv==='object'&&!Array.isArray(d.cv)?d.cv:null;}
  function texte(v){return typeof v==='string'?v.trim():'';}
  function liste(v){return Array.isArray(v)?v.map(texte).filter(Boolean):[];}
  function resumeCv(cv){
    const l=[];
    if(texte(cv.titre))l.push('Métier : '+texte(cv.titre));
    if(texte(cv.profil))l.push('Profil : '+texte(cv.profil));
    (Array.isArray(cv.experiences)?cv.experiences:[]).forEach(x=>{
      if(!x||typeof x!=='object')return;
      const tete=[texte(x.poste),texte(x.employeur)].filter(Boolean).join(' · ');
      const quand=[texte(x.lieu),texte(x.dates)].filter(Boolean).join(', ');
      const taches=liste(x.taches).join(' ; ');
      if(tete||taches)l.push('Expérience : '+tete+(quand?' ('+quand+')':'')+(taches?' : '+taches:''));
    });
    (Array.isArray(cv.formations)?cv.formations:[]).forEach(f=>{
      if(!f||typeof f!=='object')return;
      const t=[texte(f.diplome),texte(f.etablissement)].filter(Boolean).join(' · ');
      if(t)l.push('Formation : '+t+(texte(f.dates)?' ('+texte(f.dates)+')':''));
    });
    if(liste(cv.competences).length)l.push('Compétences : '+liste(cv.competences).join(', '));
    if(liste(cv.langues).length)l.push('Langues : '+liste(cv.langues).join(', '));
    return l.join('\n').slice(0,5800);
  }
  function utiliserCv(){
    const cv=cvGarde();if(!cv)return;
    $('lmParcours').value=resumeCv(cv);
    [['lmNom','nom'],['lmVille','ville'],['lmTelephone','telephone'],['lmEmail','email']].forEach(([id,cle])=>{
      if(!$(id).value.trim()&&texte(cv[cle]))$(id).value=texte(cv[cle]);
    });
    if(!$('lmPoste').value.trim()&&texte(cv.titre))$('lmPoste').value=texte(cv.titre);
    erreur('');etape('lettre-cv');$('lmParcours').focus();
  }

  // --- Composition : tout ce qui entoure le corps est posé ici, avec les coordonnées restées sur le téléphone ---
  function dateDuJour(){
    try{return new Date().toLocaleDateString('fr-FR',{day:'numeric',month:'long',year:'numeric'});}catch(_){return '';}
  }
  function composer(l,demande,coord){
    const blocs=[];
    const exp=[coord.nom,coord.ville,coord.telephone,coord.email].filter(Boolean).join('\n');
    if(exp)blocs.push(exp);
    const dest=texte(l.employeur)||demande.entreprise;
    if(dest)blocs.push(dest);
    const jour=dateDuJour();
    if(jour)blocs.push((coord.ville?coord.ville+', le ':'Le ')+jour);
    // Dans l'objet, le poste suit les règles du français : minuscule (sauf sigle) et « d’ » devant une voyelle
    // (« au poste d’assistante comptable », pas « de Assistante comptable »).
    let poste=demande.poste;
    if(/^\p{Lu}\p{Ll}/u.test(poste))poste=poste.charAt(0).toLowerCase()+poste.slice(1);
    const de=/^[aeiouyhàâäéèêëîïôöùûü]/i.test(poste)?'d’':'de ';
    blocs.push(demande.type==='offre'?'Objet : candidature'+(poste?' au poste '+de+poste:' à votre offre d’emploi')
                                    :'Objet : demande d’emploi'+(poste?' – '+poste:''));
    blocs.push('Madame, Monsieur,');
    blocs.push(texte(l.corps));
    blocs.push(POLITESSE);
    if(coord.nom)blocs.push(coord.nom);
    return blocs.join('\n\n');
  }
  function coordonnees(){
    return {nom:$('lmNom').value.trim(),ville:$('lmVille').value.trim(),telephone:$('lmTelephone').value.trim(),email:$('lmEmail').value.trim()};
  }
  function liste_(id,items){
    const bloc=$(id),ul=bloc.querySelector('ul');ul.replaceChildren();
    (items||[]).forEach(t=>{const li=document.createElement('li');li.textContent=t;ul.appendChild(li);});
    bloc.hidden=!(items&&items.length);
  }
  function afficher(garde,defiler){
    $('lmTexte').textContent=garde.texte;
    liste_('lmVerifier',garde.a_verifier);
    $('lmAlerte').textContent=garde.alerte||'';$('lmAlerte').hidden=!garde.alerte;
    $('lmForm').hidden=true;$('lmResultat').hidden=false;$('lmCopie').textContent='';
    if(defiler)$('lmResultatTitre').scrollIntoView({block:'start'});
  }

  // --- Envoi ---
  function delai(ms){
    try{if(window.AbortSignal&&AbortSignal.timeout)return AbortSignal.timeout(ms);}catch(_){}
    const c=new AbortController();setTimeout(()=>c.abort(),ms);return c.signal;
  }
  async function jeton(){
    try{const r=await fetch('/csrf',{credentials:'same-origin',cache:'no-store',signal:delai(10000)});const d=await r.json();return d.token||'';}
    catch(_){return '';}
  }
  async function ecrireLettre(e){
    e.preventDefault();erreur('');
    const demande={type:type(),poste:$('lmPoste').value.trim(),parcours:$('lmParcours').value.trim()};
    if(demande.type==='offre'){
      demande.offre=$('lmOffre').value.trim();
      if(!demande.offre){etape('lettre-refus');erreur('Colle le texte de l’offre, ou choisis « Demande d’emploi ».');$('lmOffre').focus();return;}
    }else{
      demande.entreprise=$('lmEntreprise').value.trim();
      if(!demande.poste){etape('lettre-refus');erreur('Écris le poste que tu demandes.');$('lmPoste').focus();return;}
    }
    // Les débuts de phrase des boutons ne comptent pas (même règle que services/cv.py, sans_amorces).
    let ecrit=demande.parcours;
    document.querySelectorAll('.cv-amorce').forEach(b=>{const a=(b.dataset.amorce||'').trim();if(a)ecrit=ecrit.split(a).join('');});
    if(ecrit.trim().length<20){etape('lettre-refus');erreur(AIDE_PARCOURS);$('lmParcours').focus();return;}
    const coord=coordonnees();
    etape('lettre-envoi');
    const bouton=$('lmEcrire');
    bouton.disabled=true;bouton.textContent='Écriture de ta lettre…';bouton.setAttribute('aria-busy','true');
    try{
      const signal=delai(90000);
      const envoyer=async()=>fetch('/api/lettre',{method:'POST',credentials:'same-origin',signal,
        headers:{'Content-Type':'application/json','X-CSRF-Token':await jeton()},body:JSON.stringify(demande)});
      let r=await envoyer();
      let d=await r.json().catch(()=>({}));
      // Jeton refusé : un nouveau jeton et un seul nouvel essai, comme Mon CV. Le mot « csrf » n'est jamais affiché.
      if(r.status===403&&d.error==='csrf'){r=await envoyer();d=await r.json().catch(()=>({}));}
      if(!r.ok||!d.lettre){erreur(d.error&&d.error!=='csrf'?d.error:ERREUR);return;}
      const garde={texte:composer(d.lettre,demande,coord),a_verifier:d.lettre.a_verifier||[],alerte:d.lettre.alerte||''};
      afficher(garde,true);
      // Conversion « lettre » de Google Ads : envoyée seulement après « Accepter », une fois par session (google-ads-consent.js).
      if(window.terangaAdsConversion)window.terangaAdsConversion('lettre');
    }catch(_){erreur(ERREUR);}
    finally{bouton.disabled=false;bouton.textContent='Écrire ma lettre';bouton.removeAttribute('aria-busy');}
  }

  // --- Branchements ---
  document.querySelectorAll('input[name="type"]').forEach(r=>r.addEventListener('change',afficherType));
  $('lmForm').addEventListener('submit',ecrireLettre);
  ['click','change','input'].forEach(t=>$('lmForm').addEventListener(t,ev=>{
    if(ev.target&&ev.target.matches&&ev.target.matches('input,textarea'))etape('lettre-debut');
  }));
  document.querySelectorAll('.cv-amorce').forEach(b=>b.addEventListener('click',()=>{
    const champ=$('lmParcours'),debut=b.dataset.amorce||'';
    champ.value=(champ.value.trim()?champ.value.replace(/\s+$/,'')+'\n':'')+debut;
    champ.focus();champ.setSelectionRange(champ.value.length,champ.value.length);erreur('');
  }));
  $('lmUtiliserCv').addEventListener('click',utiliserCv);
  // Coller sans mise en forme ni lignes doublées. Les anciens navigateurs gardent le mode éditable.
  try{$('lmTexte').contentEditable='plaintext-only';}catch(_){}
  const styles=$('lmModeles').querySelectorAll('button');
  function presenter(modele){
    $('cvLettre').dataset.style=modele;
    styles.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.modele===modele)));
  }
  styles.forEach(b=>b.addEventListener('click',()=>presenter(b.dataset.modele)));
  const styleCv=lire(CLE_CV)?.modele;
  presenter(Array.from(styles).some(b=>b.dataset.modele===styleCv)?styleCv:'sobre');
  $('lmCopier').addEventListener('click',async()=>{
    try{await navigator.clipboard.writeText($('lmTexte').innerText);$('lmCopie').textContent='Lettre copiée : colle-la dans ton e-mail ou ton message.';etape('lettre-copie');}
    catch(_){$('lmCopie').textContent='Copie impossible ici : sélectionne le texte de la lettre et copie-le.';}
  });
  $('lmPdf').addEventListener('click',()=>{
    if(document.body.classList.contains('imprime-lettre'))return;
    etape('lettre-pdf');
    const impression=window.matchMedia('print');
    document.body.classList.add('imprime-lettre');
    const fin=()=>{
      document.body.classList.remove('imprime-lettre');
      window.removeEventListener('afterprint',fin);
      impression.removeEventListener?.('change',retour);
      document.removeEventListener('pointerdown',retour,true);
      document.removeEventListener('keydown',retour,true);
    };
    // Sur mobile, print() peut rendre la main avant l’ouverture de l’aperçu.
    // Sans afterprint, attendre la sortie du mode impression ou le retour à la page.
    const retour=()=>{if(!impression.matches)fin();};
    window.addEventListener('afterprint',fin);
    impression.addEventListener?.('change',retour);
    document.addEventListener('pointerdown',retour,true);
    document.addEventListener('keydown',retour,true);
    try{window.print();}catch(err){fin();throw err;}
  });
  $('lmRecommencer').addEventListener('click',()=>{
    $('lmResultat').hidden=true;$('lmForm').hidden=false;$('lmEcrire').focus();
  });

  // ?poste=… (pages des offres d'emploi ou du CV) : le poste est prérempli, la personne peut le changer.
  try{const p=(new URLSearchParams(location.search).get('poste')||'').trim().slice(0,120);if(p)$('lmPoste').value=p;}catch(_){}
  $('lmBlocCv').hidden=!cvGarde();
  afficherType();
  // Retour arrière (agent testeur-parcours, 5 décembre 2026) : le navigateur remet le choix coché après ce script, sans
  // événement « change » ; sans ceci, « Demande d'emploi » coché montrait l'offre et l'offre collée n'était pas envoyée.
  // Une seconde fois au tour suivant : la remise des champs peut aussi venir après « pageshow » (relecture Codex de #741).
  window.addEventListener('pageshow',()=>{afficherType();setTimeout(afficherType,0);});
})();
