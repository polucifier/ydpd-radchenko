// ydpd-rip virtual tour — Photo Sphere Viewer (360° panoramas rendered from the 3D scene)
import { Viewer } from '@photo-sphere-viewer/core';
import { MarkersPlugin } from '../vendor/psv/markers/index.module.js';

const BASE = document.baseURI;
const abs = (p) => new URL(p, BASE).href;

// camera positions of the panoramas in scene coordinates [X east, Y altitude, Z south]
const PANOS = {
  'pred-rotundou': { label: 'Před rotundou', file: 'assets/pano/pred-rotundou.jpg', pos: [0.0, 464.332, 10.5], zoom: 35 },
  'u-veze':        { label: 'U věže',        file: 'assets/pano/u-veze.jpg',        pos: [-8.5, 464.223, 8.5], zoom: 35 },
  'u-apsidy':      { label: 'U apsidy',      file: 'assets/pano/u-apsidy.jpg',      pos: [7.8, 464.744, 4.5], zoom: 35 },
  'nadhled':       { label: 'Nadhled',       file: 'assets/pano/nadhled.jpg',       pos: [0.8, 471.722, 15.5], zoom: 35 },
};

// world points of interest [X, Y, Z] + HTML info panel content
const POI = {
  portal: {
    pt: [0.0, 461.95, 4.3], label: 'Portál',
    html: `<h4>Jižní portál</h4>
      <p>Půlkruhově zaklenutý portál s hladkým ostěním. Světlost <strong>1,14 m</strong>, výška po překlad <strong>2,10 m</strong>, ostění 1,66 m, vrchol 3,31 m. Dvoukřídlé kovové dveře (tmavě zelený patinovaný plech) jsou vsazené 0,37 m do tloušťky zdi; nad překladem je půlkruhová luneta. Vnější ostění je o 2 cm zapuštěné, další stupeň o 5 cm.</p>
      <figure><img loading="lazy" src="assets/img/foto/08-portal-vstupu.jpg" alt="Portál rotundy"><figcaption>Portál v roce 2017 – Pohled 111 (Jiří Zelenka), CC BY-SA 4.0, Wikimedia Commons</figcaption></figure>`,
  },
  okna: {
    pt: [0.0, 465.4, 4.25], label: 'Okna lodi',
    html: `<h4>Okna lodi</h4>
      <p>Dvě úzká okna s šikmými špaletami na jižní straně lodi: vnější otvor <strong>0,62 × 1,46 m</strong>, špalety hluboké 0,5 m se sbíhají k úzké tmavé zasklené štěrbině (0,10 × 0,98 m). Okna nejsou symetrická vůči portálu – západní leží ~30°, východní ~13° od osy.</p>
      <figure><img loading="lazy" src="assets/img/foto/01-celkovy-pohled-2017.jpg" alt="Rotunda od jihu"><figcaption>Rotunda od jihu, 2017 – Ben Skála (Benfoto), CC BY-SA 4.0, Wikimedia Commons</figcaption></figure>`,
  },
  vez: {
    pt: [-5.51, 469.5, 1.6], label: 'Věž',
    html: `<h4>Věž a sdružené okno</h4>
      <p>Válcová věž (v. Ø <strong>5,15 m</strong>, po římsu 13,32 m) je prolomena dvěma <strong>sdruženými půlkruhově zaklenutými okny</strong> na jihu a severu (bifora): světlost 1,46 × 1,63 m, dva oblouky o poloměru 0,295 m, uprostřed válcový sloupek s krychlovou hlavicí, v hlubokém portálu tmavé lamelové okenice. Na vrcholu je zlacený kříž (do 16,26 m).</p>
      <figure><img loading="lazy" src="assets/img/foto/14-historicka-fotografie-1960.jpg" alt="Historická fotografie rotundy"><figcaption>Dobová fotografie, 60. léta 20. stol. – Jana Zemanová, CC BY-SA 4.0, Wikimedia Commons</figcaption></figure>`,
  },
  apsida: {
    pt: [6.2, 462.6, 0.8], label: 'Apsida',
    html: `<h4>Apsida</h4>
      <p>Půlkruhová apsida na východě (v. Ø <strong>5,38 m</strong>, po římsu 5,11 m, vrchol 6,93 m) se třemi malými půlkruhově zaklenutými okny (0°, ±70° od východu). Střecha je odvozená z historického řezu B. Gruebera (1871) a upravená na výšky podle řezu 03 (Nováček 2011).</p>
      <figure><img loading="lazy" src="assets/img/foto/07-detail-rotundy-Sedlacek.jpg" alt="Detail rotundy od jihovýchodu"><figcaption>Rotunda od jihovýchodu – Jiří Sedláček, CC BY-SA 3.0, Wikimedia Commons</figcaption></figure>`,
  },
  strechy: {
    pt: [0.0, 468.3, 0.0], label: 'Střechy',
    html: `<h4>Střechy a krytina</h4>
      <p>Úzké, mírně vypuklé střechy – šindelová krytina v pravidelných řadách. Křivky střech byly převzaty z historického řezu B. Gruebera (1871), výšky (stoupání apsida 1,83 m, loď 3,12 m, věž 1,32 m) z řezu 03. Šindel je na všech třech střechách mapován po soustředných kruzích kolem osy (řady rovnoběžné s římsou, dlaždice 0,96 m), takže se textura na kuželové střeše netrhá.</p>
      <figure><img loading="lazy" src="assets/img/foto/15-malba-Liebscher-19stol.jpg" alt="Malba rotundy K. Liebschera"><figcaption>Karel Liebscher – malba rotundy, 19. století (public domain), Wikimedia Commons</figcaption></figure>`,
  },
  chata: {
    pt: [-36.0, 460.4, 98.0], label: 'Boumova chata',
    html: `<h4>Boumova chata</h4>
      <p>Turistická chata jižně pod vrcholem (v modelu zjednodušený blok podle dat ZABAGED). Z terénu a ortofota ČÚZK je převzata i přístupová cesta a okolní les.</p>
      <figure><img loading="lazy" src="assets/img/foto/06-prehledovy-pohled-Sedlacek.jpg" alt="Přehledový pohled na rotundu"><figcaption>Přehledový pohled s okolím – Jiří Sedláček, CC BY-SA 3.0, Wikimedia Commons</figcaption></figure>`,
  },
  les: {
    pt: [34.0, 456.0, 32.0], label: 'Les',
    html: `<h4>Les a terén</h4>
      <p>Terén 1300 × 1300 m vychází z DMR 5G (5m mřížka) a ortofota ČR (4096²), © ČÚZK. Les tvoří <strong>28 978 stromů</strong> (27 132 listnatých, 1 846 jehličnatých) rozmístěných podle dat ZABAGED; v GLB jsou kresleny instancovaně.</p>
      <figure><img loading="lazy" src="assets/img/foto/11-hora-Rip-z-dalky.jpg" alt="Hora Říp z dálky"><figcaption>Hora Říp z dálky – Digiart1, CC BY-SA 4.0, Wikimedia Commons</figcaption></figure>`,
  },
  krajina: {
    pt: [140.0, 430.0, 160.0], label: 'Krajina',
    html: `<h4>Krajina pod Řípem</h4>
      <p>Vrch Říp (cca 460 m n. m.) je výraznou dominantou rovinaté krajiny Polabí – na modelu je proto terén okolí zjednodušen a ortofoto kolem dokola uzavírá scénu.</p>
      <figure><img loading="lazy" src="assets/img/foto/18-sever-dalkovy-pohled-sirsi-2017.jpg" alt="Dálkový pohled na Říp"><figcaption>Dálkový pohled ze severu – Ajemmirek, CC BY-SA 4.0, Wikimedia Commons</figcaption></figure>`,
  },
};

const POI_BY_PANO = {
  'pred-rotundou': ['portal', 'okna', 'vez', 'strechy', 'apsida'],
  'u-veze':        ['vez', 'portal', 'okna', 'strechy'],
  'u-apsidy':      ['apsida', 'okna', 'portal', 'strechy'],
  'nadhled':       ['portal', 'strechy', 'apsida', 'chata', 'les', 'krajina'],
};

function lookAt(cam, pt) {
  const dx = pt[0] - cam[0], dy = pt[1] - cam[1], dz = pt[2] - cam[2];
  const len = Math.hypot(dx, dy, dz) || 1;
  return { yaw: Math.atan2(dz, dx), pitch: Math.asin(dy / len) };
}

function markersFor(id) {
  const p = PANOS[id];
  const out = [];
  (POI_BY_PANO[id] || []).forEach((key) => {
    const poi = POI[key];
    if (!poi) return;
    const pos = lookAt(p.pos, poi.pt);
    out.push({
      id: 'info-' + key, position: pos,
      html: `<span class="pin pin-info">ⓘ ${poi.label}</span>`,
      tooltip: poi.label,
      style: { cursor: 'pointer' },
      content: poi.html,
    });
  });
  // linked panoramas: markers leading to the other viewpoints
  Object.keys(PANOS).forEach((other) => {
    if (other === id) return;
    const q = PANOS[other];
    const pos = lookAt(p.pos, [q.pos[0], q.pos[1] + 2.2, q.pos[2]]);
    out.push({
      id: 'go-' + other, position: pos,
      html: `<span class="pin pin-go">➜ ${q.label}</span>`,
      tooltip: 'Přejít na panorama: ' + q.label,
      data: { goto: other },
      style: { cursor: 'pointer' },
    });
  });
  return out;
}

const CZ = {
  zoom: 'Přiblížení', zoomIn: 'Přiblížit', zoomOut: 'Oddálit', fullscreen: 'Celá obrazovka',
  exitFullscreen: 'Ukončit celou obrazovku', menu: 'Nabídka', close: 'Zavřít', loading: 'Načítání…',
  twoFingers: 'K otáčení použijte dva prsty', download: 'Stáhnout',
};

let viewer = null;
let markersPlugin = null;
let currentId = null;

function setActiveBtn(id) {
  document.querySelectorAll('#pano-btns button').forEach((b) => b.classList.toggle('active', b.dataset.pano === id));
}

function showPano(id, opts = {}) {
  if (!viewer) return;
  const p = PANOS[id];
  if (!p) return;
  const target = opts.target || (id === 'nadhled' ? [0.0, 465.5, 0.0] : [0.0, 465.2, 1.0]);
  let pos;
  if (typeof opts.yaw === 'number') pos = { yaw: opts.yaw, pitch: opts.pitch || 0 };
  else pos = lookAt(p.pos, target);
  currentId = id;
  setActiveBtn(id);
  viewer.panel.hide();
  if (viewer.getPanorama && viewer.getPanorama() && currentId === id && viewer.__cur === id) {
    viewer.animate({ yaw: pos.yaw, pitch: pos.pitch, zoom: p.zoom, speed: '700ms' });
    return;
  }
  viewer.setPanorama(abs(p.file), {
    position: pos, zoom: p.zoom,
    transition: { speed: 900, rotation: false, effect: 'fade' },
    showLoader: true,
  }).then(() => {
    try { markersPlugin.setMarkers(markersFor(id), true); viewer.__cur = id; } catch (e) {}
  });
}

function initPano() {
  if (viewer) return;
  const p0 = 'pred-rotundou';
  const start = lookAt(PANOS[p0].pos, [0.0, 465.2, 1.0]);
  viewer = new Viewer({
    container: document.getElementById('psv'),
    panorama: abs(PANOS[p0].file),
    caption: 'Panorama 360° – Před rotundou (jihozápadně od portálu)',
    defaultYaw: start.yaw, defaultPitch: start.pitch, defaultZoomLvl: PANOS[p0].zoom,
    minFov: 25, maxFov: 95,
    navbar: ['zoom', 'fullscreen'],
    loadingTxt: 'Načítání panoramatu…',
    lang: CZ,
    plugins: [[MarkersPlugin, { markers: [] }]],
  });
  markersPlugin = viewer.getPlugin(MarkersPlugin);
  window.__psv = viewer; window.__psvMarkers = markersPlugin;
  currentId = p0; viewer.__cur = p0; setActiveBtn(p0);
  markersPlugin.setMarkers(markersFor(p0), true);

  viewer.addEventListener('panorama-loaded', () => {
    const capt = document.querySelector('#wrap-pano .pano-caption');
    if (capt) capt.textContent = 'Panorama 360° – ' + PANOS[currentId].label + ' (vyrenderováno z 3D scény)';
    try { markersPlugin.setMarkers(markersFor(currentId), true); viewer.__cur = currentId; } catch (e) {}
  });
  viewer.addEventListener('ready', () => {
    try { markersPlugin.setMarkers(markersFor(currentId), true); } catch (e) {}
  });

  markersPlugin.addEventListener('select-marker', (e) => {
    const m = e.marker || (e.detail && e.detail.marker);
    const goto = m && m.config && m.config.data && m.config.data.goto;
    if (goto) {
      showPano(goto);
    }
  });

  document.querySelectorAll('#pano-btns button').forEach((b) => {
    b.addEventListener('click', () => showPano(b.dataset.pano));
  });
}

// lazy init + resize when the panorama tab becomes visible
window.addEventListener('viewer-changed', (e) => {
  if (e.detail === 'pano') {
    initPano();
    if (viewer) setTimeout(() => { try { viewer.resize(); } catch (err) {} }, 60);
  }
});
document.addEventListener('click', (e) => {
  const b = e.target.closest && e.target.closest('.seg-btn[data-model="pano"]');
  if (b) { initPano(); if (viewer) setTimeout(() => { try { viewer.resize(); } catch (err) {} }, 60); }
});
