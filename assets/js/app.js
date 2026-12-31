// ydpd-rip web app
(function(){
  'use strict';

  // ---------- viewer toggle ----------
  const segBtns = document.querySelectorAll('.seg-btn');
  const wraps = {scene: document.getElementById('wrap-scene'), detail: document.getElementById('wrap-detail'), pano: document.getElementById('wrap-pano')};
  const mvs = {scene: document.getElementById('mv-scene'), detail: document.getElementById('mv-detail')};
  let current = 'scene';

  function showModel(key){
    current = key;
    segBtns.forEach(b=>b.classList.toggle('active', b.dataset.model===key));
    Object.keys(wraps).forEach(k=>wraps[k].classList.toggle('hidden', k!==key));
    window.dispatchEvent(new CustomEvent('viewer-changed', {detail: key}));
    const mv = mvs[key];
    if(mv && mv.loaded===false){ try{ mv.dismissPoster && mv.dismissPoster(); }catch(e){} }
  }
  segBtns.forEach(b=>b.addEventListener('click', ()=>showModel(b.dataset.model)));

  // ---------- camera presets ----------
  document.querySelectorAll('.cam-btns').forEach(bar=>{
    const key = bar.id === 'cams-scene' ? 'scene' : 'detail';
    const mv = mvs[key];
    bar.querySelectorAll('button').forEach(btn=>{
      btn.addEventListener('click', ()=>{
        bar.querySelectorAll('button').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
        mv.cameraTarget = btn.dataset.target;
        mv.cameraOrbit = btn.dataset.orbit;
        mv.fieldOfView = btn.dataset.fov;
        mv.jumpCameraToGoal();
      });
    });
  });

  // ---------- auto-rotate ----------
  const ar = document.getElementById('autorotate');
  ar.addEventListener('change', ()=>{
    Object.values(mvs).forEach(mv=>{
      if(ar.checked){ mv.setAttribute('auto-rotate',''); mv.setAttribute('rotation-per-second','12deg'); }
      else mv.removeAttribute('auto-rotate');
    });
  });

  // ---------- progress bars / errors ----------
  Object.values(mvs).forEach(mv=>{
    const bar = mv.querySelector('.bar div');
    mv.addEventListener('progress', e=>{
      if(bar) bar.style.width = Math.round((e.detail.totalProgress||0)*100)+'%';
    });
    mv.addEventListener('error', ()=>{
      const wrap = mv.parentElement;
      if(!wrap.querySelector('.mv-error')){
        const d=document.createElement('div'); d.className='mv-error';
        d.style.cssText='position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(255,253,248,.92);padding:24px;text-align:center;font-size:.95rem';
        d.innerHTML='3D model se nepodařilo načíst. Zkontrolujte prosím připojení k internetu a obnovte stránku, případně si model stáhněte v sekci <a href="#zdroje">Zdroje</a>.';
        wrap.appendChild(d);
      }
    });
  });

  // ---------- hotspots ----------
  let popup = null;
  function closePopup(){ if(popup){ popup.remove(); popup=null; } }
  document.querySelectorAll('.hotspot').forEach(hs=>{
    hs.addEventListener('click', (ev)=>{
      ev.stopPropagation();
      const wrap = hs.closest('.viewer-wrap');
      closePopup();
      popup = document.createElement('div');
      popup.className='hs-card';
      const r = hs.getBoundingClientRect();
      const wr = wrap.getBoundingClientRect();
      let left = Math.min(Math.max(12, r.left - wr.left - 20), wr.width - 312);
      let top = Math.min(Math.max(12, r.top - wr.top + 34), wr.height - 150);
      popup.style.left = left+'px'; popup.style.top = top+'px';
      popup.innerHTML = '<button class="x" aria-label="Zavřít">×</button><h5></h5><p></p>';
      popup.querySelector('h5').textContent = hs.dataset.title || '';
      popup.querySelector('p').textContent = hs.dataset.text || '';
      popup.querySelector('.x').addEventListener('click', closePopup);
      wrap.appendChild(popup);
    });
  });
  document.addEventListener('click', closePopup);
  window.addEventListener('keydown', e=>{ if(e.key==='Escape'){ closePopup(); closeLb(); } });

  // ---------- lightbox ----------
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lb-img');
  const lbCap = document.getElementById('lb-cap');
  function closeLb(){ lb.classList.remove('open'); document.body.style.overflow=''; }
  document.querySelectorAll('a.zoom').forEach(a=>{
    a.addEventListener('click', e=>{
      e.preventDefault();
      lbImg.src = a.getAttribute('href');
      lbImg.alt = a.dataset.cap || '';
      lbCap.textContent = a.dataset.cap || '';
      lb.classList.add('open'); document.body.style.overflow='hidden';
    });
  });
  lb.addEventListener('click', e=>{ if(e.target===lb || e.target.classList.contains('lb-close')) closeLb(); });

  // ---------- nav active on scroll ----------
  const links = Array.from(document.querySelectorAll('#nav a'));
  const secs = links.map(a=>document.querySelector(a.getAttribute('href'))).filter(Boolean);
  function onScroll(){
    const y = window.scrollY + 90;
    let idx = 0;
    secs.forEach((s,i)=>{ if(s.offsetTop <= y) idx = i; });
    links.forEach((a,i)=>a.classList.toggle('active', i===idx));
  }
  window.addEventListener('scroll', onScroll, {passive:true});
  onScroll();
})();
