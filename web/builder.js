/* Progressive enhancement; native selects remain the submitted source of truth. */
document.addEventListener('DOMContentLoaded', () => {
  'use strict';
  const root = document.querySelector('#character-builder');
  if (!root) return;
  const form = root.closest('form'), $ = id => document.getElementById(id);
  const data = JSON.parse($('cb-data').textContent);
  const {catalogue, labels, trees, races, descriptions} = data;
  const fields = name => form.elements.namedItem(name);
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const button = (text, fn, cls) => {
    const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click',fn); return b;
  };
  const read = (name, fallback) => {
    try { return JSON.parse(fields(name).value); } catch { return fallback; }
  };
  let ranks = read('talent_ranks', {}), actions = read('racial_actions', []);
  if (!ranks || typeof ranks !== 'object' || Array.isArray(ranks)) ranks = {};
  if (!Array.isArray(actions)) actions = [];
  const allTalents = trees.flatMap(t => t.talents);
  // Icônes Blizzard référencées par wowforever.one (même disposition que v1.0.39).
  const talentIcons = {"improvedGouge":"ability_gouge","remorselessAttacks":"ability_fiegndead","malice":"ability_racial_bloodrage","ruthlessness":"ability_druid_disembowel","improvedExposeArmor":"ability_warrior_riposte","improvedSliceAndDice":"ability_rogue_slicedice","vigor":"spell_nature_earthbindtotem","bloodSplatter":"ability_rogue_rupture","lethality":"ability_criticalstrike","vilePoisons":"ability_rogue_feigndeath","coldBlood":"spell_ice_lament","improvedPoisons":"ability_poisons","relentlessStrikes":"ability_warrior_decisivestrike","venom":"inv_sword_31","improvedKidneyShot":"ability_rogue_kidneyshot","sealFate":"spell_shadow_chilltouch","mutilate":"ability_rogue_deadlybrew","coupDeGrace":"ability_rogue_eviscerate","efficientStrikes":"spell_shadow_ritualofsacrifice","lightningReflexes":"spell_nature_invisibilty","puncturingWounds":"ability_backstab","deflection":"ability_parry","precision":"ability_marksmanship","improvedSprint":"ability_rogue_sprint","endurance":"spell_shadow_shadowward","riposte":"ability_warrior_challange","composure":"ability_rogue_fleetfooted","improvedKick":"ability_kick","flawlessExecution":"inv_sword_35","weaponExpertise":"spell_holy_blessingofstrength","aggression":"ability_racial_avatar","dualWieldSpecialization":"ability_dualwield","bladeFlurry":"ability_warrior_punishingblow","hackAndSlash":"inv_sword_27","flashOfSteel":"ability_rogue_restlessblades","adrenalineRush":"spell_shadow_shadowworddominate","setup":"spell_nature_mirrorimage","masterOfDeception":"spell_shadow_charm","opportunity":"ability_warrior_warcry","dirtyDeeds":"spell_shadow_summonsuccubus","camouflage":"ability_stealth","improvedAmbush":"ability_rogue_ambush","dirtyTricks":"ability_sap","initiative":"spell_shadow_fumble","premeditation":"spell_shadow_possession","serratedBlades":"inv_sword_17","elusiveness":"spell_magic_lesserinvisibilty","ghostlyStrike":"spell_shadow_curse","quickGetaway":"ability_rogue_blackjack","heightenedSenses":"ability_ambush","preparation":"spell_shadow_antishadow","hemorrhage":"spell_shadow_lifedrain","bootKnife":"inv_sword_32","deathMark":"ability_creature_cursed_02"};
  const sum = (list, map = ranks) => list.reduce((s,t)=>s+(map[t.fieldName] || 0),0);
  const prereq = (tree,t) => t.prereqLocation && tree.talents.find(p =>
    p.location.rowIdx === t.prereqLocation.rowIdx && p.location.colIdx === t.prereqLocation.colIdx);
  function legal(map) {
    if (Object.keys(map).some(k => !allTalents.some(t => t.fieldName===k && Number.isInteger(map[k]) && map[k]>=0 && map[k]<=t.maxPoints)) || sum(allTalents,map)>51) return false;
    return trees.every(tree => tree.talents.every(t => {
      if (!map[t.fieldName]) return true;
      const p=prereq(tree,t);
      return sum(tree.talents.filter(x => x.location.rowIdx<t.location.rowIdx),map)>=5*t.location.rowIdx &&
        (!p || map[p.fieldName]===p.maxPoints);
    }));
  }
  if (!legal(ranks)) ranks={};
  const notify = msg => { $('cb-status').textContent=msg; };
  function renderRace() {
    const race = races[fields('race').value];
    if (!race) return;
    actions = actions.filter(x=>race[2].some(r=>r[0]===x && r[1]==='actif'));
    fields('racial_actions').value=JSON.stringify(actions);
    const wrap=$('cb-racials'); wrap.replaceChildren();
    race[2].forEach(([name,type,desc])=>{
      const c=el('div','cb-racial');
      c.append(el('strong','',name),el('small','',type+' · '+desc));
      if(type==='actif'){
        const l=el('label','cb-check'), input=el('input'); input.type='checkbox'; input.checked=actions.includes(name);
        input.addEventListener('change',()=>{
          actions=input.checked?[...new Set([...actions,name])]:actions.filter(x=>x!==name);
          fields('racial_actions').value=JSON.stringify(actions);
        });
        l.append(input,document.createTextNode(' Ajouter à la future rotation')); c.append(l);
      }
      wrap.append(c);
    });
  }
  fields('race').addEventListener('change',()=>{actions=[];renderRace();});
  const native=$('cb-native');
  const selected=k=>Array.from(fields(k).selectedOptions,o=>Number(o.value));
  const selectItems=(k,ids)=>{Array.from(fields(k).options).forEach(o=>{o.selected=ids.includes(Number(o.value));});};
  const quality=o=>o.quality===4?'epic':'rare';
  const itemName=(o)=>el('span',quality(o),o.name);
  const icon=(o, fallback='◇')=>{
    const wrap=el('span','cb-icon',fallback);
    // Images non indispensables au fonctionnement, hébergées par Wowhead.
    if(o && /^[a-z0-9_]+$/i.test(o.icon)){
      const img=el('img');img.alt='';img.loading='lazy';img.referrerPolicy='no-referrer';
      img.addEventListener('error',()=>img.remove());img.src='https://wow.zamimg.com/images/wow/icons/medium/'+o.icon+'.jpg';
      wrap.append(img);
    }
    return wrap;
  };
  const statNames={0:'Force',1:'Agilité',2:'Endurance',14:'AP',17:'Toucher',18:'Critique',19:'Hâte',20:'Pénétration armure',21:'Expertise'};
  const pseudoNames={12:'Toucher mêlée %',13:'Toucher sorts %',14:'Critique %',20:'Hâte %',27:'Expertise %'};
  function itemDetails(o) {
    if(!o) return 'Emplacement vide';
    const stats=Object.entries(o.stats).filter(([k,v])=>v).map(([k,v])=>'+'+v+' '+(statNames[k]||'stat #'+k));
    const pseudo=Object.entries(o.pseudo).filter(([k,v])=>v).map(([k,v])=>'+'+v+' '+(pseudoNames[k]||'pseudo-stat #'+k));
    return ['ilvl '+o.ilvl,'Phase '+o.phase,o.speed?o.damage.join('–')+' dégâts · '+o.speed+' s · '+Number(o.dps||0).toFixed(1)+' DPS arme':'',...stats,...pseudo,o.set?'Set '+o.set:'',o.unique?'Unique':'',o.notes.length?'Effets incomplets : '+o.notes.join(', '):''].filter(Boolean).join('\n');
  }
  const left=['tete','cou','epaules','cape','torse','poignets'];
  const right=['mains','taille','jambes','pieds','bague1','bague2','bijou1','bijou2'];
  let slot='mh';
  function slotCard(k){
    const ids=selected(k), found=catalogue[k].filter(o=>ids.includes(o.id));
    const first=catalogue[k].find(o=>o.id===ids[0]);
    const b=button('',()=>openSlot(k),'cb-slot');
    b.append(icon(first),el('span','cb-slot-label',labels[k]));
    const details=el('span','cb-slot-name');
    if(first) details.append(itemName(first)); else details.append(el('span','',ids.length?'Vide':'Choisir'));
    if(ids.length>1)details.append(el('small','', '+'+(ids.length-1)+' candidat(s)'));
    b.append(details);b.title=found.map(o=>o.name+'\n'+itemDetails(o)).join('\n\n')||labels[k];return b;
  }
  function renderGear(){
    const view=$('cb-gear-view');view.replaceChildren();
    const paper=el('div','cb-paper');
    const column=ks=>{const c=el('div','cb-slot-col');ks.forEach(k=>c.append(slotCard(k)));return c;};
    const center=el('div','cb-character');
    center.append(el('span','cb-class-symbol','⚔'),el('strong','',races[fields('race').value]?.[0]||'Voleur'),el('small','','ROGUE · DAGUES'));
    const combos=Object.keys(catalogue).reduce((n,k)=>n*BigInt(Math.max(1,selected(k).length)),1n);
    center.append(el('div','cb-counter',combos.toLocaleString('fr-FR')),el('small','','Combinaisons équipement seulement'));
    const single=Object.keys(catalogue).every(k=>selected(k).length===1);
    if(single){
      const totals={},sets={};
      Object.keys(catalogue).forEach(k=>{
        const o=catalogue[k].find(o=>o.id===selected(k)[0]); if(!o)return;
        Object.entries(o.stats).forEach(([id,v])=>totals[id]=(totals[id]||0)+v);
        if(o.set)sets[o.set]=(sets[o.set]||0)+1;
      });
      const stat=el('div','cb-summary');stat.append(el('strong','','Stats équipement brutes'));
      Object.entries(statNames).forEach(([k,n])=>{if(totals[k])stat.append(el('span','',n+' : '+totals[k]));});
      Object.entries(sets).forEach(([k,n])=>stat.append(el('span','', 'Set '+k+' : '+n+' pièce(s)')));
      center.append(stat);
    }else center.append(el('small','','Choisir un objet par slot pour afficher ses stats cumulées.'));
    paper.append(column(left),center,column(right));view.append(paper,column(['mh','oh','distance']));
    view.append(el('p','muted','Clique sur un emplacement. Les options rares/épiques, phases, restrictions de main et avertissements proviennent du catalogue existant.'));
    const phase=Number(fields('phase').value);
    const bad=Object.keys(catalogue).filter(k=>catalogue[k].some(o=>selected(k).includes(o.id)&&o.phase>phase));
    if(bad.length)view.append(el('p','error','Candidats hors phase : '+bad.map(k=>labels[k]).join(', ')+'. Ils seront rejetés par le moteur.'));
  }
  function openSlot(k){
    slot=k;$('cb-dialog-title').textContent=labels[k];$('cb-search').value='';$('cb-quality').value='';
    $('cb-multi').checked=selected(k).length>1;
    renderItems();$('cb-dialog').showModal();$('cb-search').focus();
  }
  function renderItems(){
    const phase=Number(fields('phase').value), query=$('cb-search').value.toLowerCase().trim(), q=$('cb-quality').value, sort=$('cb-sort').value;
    const ids=selected(slot), list=$('cb-items');list.replaceChildren();
    const items=catalogue[slot].filter(o=>o.phase<=phase && (!q||String(o.quality)===q) && (!query||o.name.toLowerCase().includes(query)||String(o.id).includes(query)));
    items.sort((a,b)=>sort==='name'?a.name.localeCompare(b.name):(b[sort]||0)-(a[sort]||0)||a.name.localeCompare(b.name));
    $('cb-count').textContent=items.length+' objets · '+ids.length+' candidat(s) retenu(s)';
    function choice(o){
      const id=o?o.id:0, row=el('div','cb-item-row'), text=el('div','cb-item-text');
      const choose=button(ids.includes(id)?'Retenu':'Choisir',()=>{
        let next;
        if($('cb-multi').checked){
          next=ids.includes(id)?ids.filter(x=>x!==id):[...ids,id];
          if(!next.length){notify('Conserver au moins un candidat.');return;}
        }else next=[id];
        selectItems(slot,next);renderItems();renderGear();
        if(!$('cb-multi').checked)$('cb-dialog').close();
      },ids.includes(id)?'cb-chosen':'cb-secondary');
      text.append(o?itemName(o):el('strong','','Vide'),el('small','',itemDetails(o)));
      row.append(icon(o),text,choose);
      if(o){const link=el('a','','Fiche');link.href='https://www.wowhead.com/forever/item='+o.id;link.target='_blank';link.rel='noopener noreferrer';row.append(link);}
      list.append(row);
    }
    if(!['mh','oh'].includes(slot)&&!query&&!q)choice(null);
    items.forEach(choice);
  }
  $('cb-close').addEventListener('click',()=>$('cb-dialog').close());
  ['cb-search','cb-quality','cb-sort'].forEach(id=>$(id).addEventListener(id==='cb-search'?'input':'change',renderItems));
  fields('phase').addEventListener('change',renderGear);
  fields('race').addEventListener('change',renderGear);

  function changeTalent(t,delta){
    const next={...ranks,[t.fieldName]:(ranks[t.fieldName]||0)+delta};
    if(!legal(next)){notify('Palier, prérequis, rang ou limite de points non respecté.');return;}
    ranks=next;renderTalents(t.fieldName);notify('');
  }
  function renderTalents(focus){
    fields('talent_ranks').value=JSON.stringify(ranks);
    const wrap=$('cb-talent-view');wrap.replaceChildren();
    const total=sum(allTalents), top=el('div','cb-toolbar');
    top.append(el('strong','cb-points', (51-total)+' points restants / 51'),
      el('span','',trees.map(t=>sum(t.talents)).join(' / ')),
      button('Tout réinitialiser',()=>{ranks={};renderTalents();},'cb-secondary'));
    wrap.append(top,el('p','muted','Clic : +1 · clic droit ou Maj+clic : −1. Les boutons − sont accessibles au clavier. Chaque rangée exige 5 points supplémentaires dans la branche.'));
    const detail=el('p','cb-talent-detail','Survole un talent ou utilise Tab pour lire son effet au rang maximum.');wrap.append(detail);
    const grid=el('div','cb-trees');
    trees.forEach(tree=>{
      const panel=el('div','cb-tree '+tree.name.toLowerCase()), heading=el('div','cb-tree-heading');
      heading.append(el('strong','',tree.name+' · '+sum(tree.talents)),button('Reset',()=>{
        tree.talents.forEach(t=>delete ranks[t.fieldName]);renderTalents();
      },'cb-secondary'));panel.append(heading);
      const board=el('div','cb-tree-grid');
      const arrows=document.createElementNS('http://www.w3.org/2000/svg','svg');
      arrows.setAttribute('viewBox','0 0 400 700');arrows.setAttribute('preserveAspectRatio','none');arrows.classList.add('cb-arrows');
      tree.talents.forEach(t=>{
        const p=prereq(tree,t);if(!p)return;
        const line=document.createElementNS('http://www.w3.org/2000/svg','path');
        const x=p.location.colIdx*100+50,y=p.location.rowIdx*100+75,xx=t.location.colIdx*100+50,yy=t.location.rowIdx*100+25;
        line.setAttribute('d','M '+x+' '+y+' L '+x+' '+(yy-10)+' L '+xx+' '+(yy-10)+' L '+xx+' '+yy);
        line.setAttribute('class',ranks[p.fieldName]===p.maxPoints?'unlocked':'');arrows.append(line);
      });
      board.append(arrows);
      tree.talents.forEach(t=>{
        const n=ranks[t.fieldName]||0,p=prereq(tree,t), add=legal({...ranks,[t.fieldName]:n+1});
        const cell=el('div','cb-talent '+(n?'active ':'')+(!n&&!add?'locked':''));
        cell.style.gridRow=String(t.location.rowIdx+1);cell.style.gridColumn=String(t.location.colIdx+1);
        const b=button('',e=>changeTalent(t,e.shiftKey?-1:1),'cb-talent-add');
        b.dataset.talent=t.fieldName;b.setAttribute('aria-label',t.fancyName+' '+n+' sur '+t.maxPoints);
        b.title=t.fancyName+' · '+n+'/'+t.maxPoints+'\nPalier : '+5*t.location.rowIdx+' points'+(p?'\nPrérequis : '+p.fancyName+' '+p.maxPoints+'/'+p.maxPoints:'')+'\nRang maximum : '+(descriptions[t.fieldName]||'Voir la fiche')+'\nEffet détaillé : ouvrir la fiche.';
        const glyph=el('span','cb-talent-glyph',tree.name==='Combat'?'⚔':tree.name==='Assassination'?'✦':'◈');
        const image=el('img');image.alt='';image.loading='lazy';image.referrerPolicy='no-referrer';
        image.addEventListener('error',()=>image.remove());image.src='https://wow.zamimg.com/images/wow/icons/medium/'+talentIcons[t.fieldName]+'.jpg';glyph.append(image);
        b.append(glyph,el('strong','',t.fancyName),el('small','',n+'/'+t.maxPoints));
        const showDetail=()=>{detail.textContent=t.fancyName+' · '+n+'/'+t.maxPoints+' · Rang max : '+(descriptions[t.fieldName]||'Voir la fiche');};
        b.addEventListener('mouseenter',showDetail);b.addEventListener('focus',showDetail);
        b.addEventListener('contextmenu',e=>{e.preventDefault();changeTalent(t,-1);});
        const minus=button('−',()=>changeTalent(t,-1),'cb-minus');minus.disabled=!n;minus.setAttribute('aria-label','Retirer '+t.fancyName);
        const link=el('a','cb-spell','↗');link.href='https://www.wowhead.com/forever/spell='+t.spellId;link.target='_blank';link.rel='noopener noreferrer';link.setAttribute('aria-label','Fiche '+t.fancyName);
        cell.append(b,minus,link);board.append(cell);
      });
      panel.append(board);grid.append(panel);
    });
    wrap.append(grid,el('p','muted','Arbre WoWSims Forever v1.0.39 · seuls Malice, Precision et Dual Wield (modèle existant) influencent le moteur à ce stade.'));
    if(focus)wrap.querySelector('[data-talent="'+focus+'"]')?.focus({preventScroll:true});
  }
  // Enregistrer toutes les valeurs du formulaire, y compris les axes multisélectionnés.
  $('cb-save').addEventListener('click',()=>{
    try{
      const payload={};for(const [k,v] of new FormData(form))(payload[k]??=[]).push(v);
      localStorage.setItem('ejr-character-v1',JSON.stringify(payload));notify('Configuration enregistrée dans ce navigateur.');
    }catch{notify('Impossible d’enregistrer dans ce navigateur.');}
  });
  $('cb-load').addEventListener('click',()=>{
    try{
      const p=JSON.parse(localStorage.getItem('ejr-character-v1')||'null');if(!p)throw Error();
      for(const field of form.elements){
        if(!field.name||field.name==='builder')continue;
        const values=p[field.name]||[];
        if(field.multiple)Array.from(field.options).forEach(o=>{o.selected=values.includes(o.value);});
        else if(field.type==='checkbox')field.checked=values.includes(field.value);
        else if(values.length)field.value=values[0];
      }
      ranks=read('talent_ranks',{});if(!ranks||!legal(ranks))ranks={};
      actions=read('racial_actions',[]);if(!Array.isArray(actions))actions=[];
      renderRace();renderGear();renderTalents();notify('Configuration chargée.');
    }catch{notify('Aucune configuration valide enregistrée.');}
  });
  form.addEventListener('submit',e=>{
    if(Object.keys(catalogue).some(k=>!selected(k).length)||!legal(ranks)){
      e.preventDefault();notify('Vérifier les candidats et les talents.');root.scrollIntoView();
    }
  });
  renderRace();renderGear();renderTalents();
  native.hidden=true;fields('builder').disabled=false;
  const legacy=fields('oh_talent');if(legacy)legacy.closest('label').hidden=true;
});
