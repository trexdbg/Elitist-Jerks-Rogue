/* Suivi local de la simulation. La soumission HTML fonctionne sans JS. */
(() => {
  const form=document.getElementById('build-form');
  const panel=document.getElementById('job-panel');
  if(!form || !panel) return;
  const bar=document.getElementById('job-bar');
  const status=document.getElementById('job-status');
  const stop=document.getElementById('job-stop');
  const submit=form.querySelector('button[type=submit]');
  const original='Rechercher les meilleurs builds';
  let ident=null, busy=false;
  async function json(url, options) {
    const response=await fetch(url,options);
    const data=await response.json();
    if(!response.ok) throw Error(data.erreur || 'Erreur HTTP '+response.status);
    return data;
  }
  function finish(msg) {
    status.textContent=msg; busy=false; ident=null;
    submit.disabled=false; submit.textContent=original; stop.disabled=true;
  }
  async function poll() {
    if(!ident) return;
    try {
      const d=await json('/optimiseur/statut?id='+encodeURIComponent(ident));
      const title=['Préparation des builds','Exploration','Présélection','Finalistes','Poids des statistiques'][d.etape] || 'Calcul';
      bar.max=Math.max(1,d.total);bar.value=d.fait;
      status.textContent=title+' — '+d.fait+' / '+d.total+' · '+d.combats+' combats par série · '+d.secondes+' s';
      if(d.etat==='done') {
        status.textContent='Calcul terminé, ouverture du classement…';
        window.location.assign('/optimiseur/resultat?id='+encodeURIComponent(ident));return;
      }
      if(d.etat==='cancelled') {finish('Recherche annulée. Les réglages sont conservés.');return;}
      if(d.etat==='error') {finish(d.erreur);return;}
      if(d.etat==='stopping') status.textContent='Arrêt demandé. Fin des séries déjà en cours…';
      setTimeout(poll,700);
    } catch(e) {finish('Suivi interrompu : '+e.message);}
  }
  form.addEventListener('submit',async e=>{
    if(e.defaultPrevented) return;
    e.preventDefault();
    if(busy) return;
    const body=new URLSearchParams(new FormData(form));
    busy=true; submit.disabled=true; stop.disabled=true;
    panel.hidden=false;bar.value=0;status.textContent='Préparation de la recherche…';
    panel.scrollIntoView({block:'nearest'});
    try {
      const d=await json('/optimiseur/demarrer',{method:'POST',body});
      ident=d.id;stop.disabled=false;poll();
    } catch(e){finish(e.message);}
  });
  stop.addEventListener('click',async ()=>{
    if(!ident) return;
    stop.disabled=true;
    try {
      await json('/optimiseur/arreter',{method:'POST',body:new URLSearchParams({id:ident})});
      status.textContent='Arrêt demandé…';
    } catch(e){status.textContent=e.message;stop.disabled=false;}
  });
})();
