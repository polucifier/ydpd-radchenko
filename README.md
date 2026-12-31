# Rotunda sv. Jiří a sv. Vojtěcha na Řípu – 3D model a virtuální prohlídka

Semestrální práce **155YDPD – Vizualizace a distribuce prostorových dat** (ČVUT FSv, Katedra geomatiky, 2026).

Webová aplikace: **https://polucifier.github.io/ydpd-radchenko/**

## Obsah repozitáře

| cesta | obsah |
|---|---|
| `index.html` | webová stránka (virtuální prohlídka, popis, historie, podklady, zdroje) |
| `assets/model/scena_web.glb` | webová scéna: terén 1300 × 1300 m (DMR 5G + ortofoto 4096²), Boumova chata, 28 025 instancovaných stromů, rotunda |
| `assets/model/rotunda.glb` | samotná rotunda v čistém glTF (19 tis. trojúhelníků) |
| `assets/img/`, `assets/pano/` | fotografie, plány a mapy na webu; 4 panoramata 360° (4096 × 2048 px) |
| `assets/vendor/` | model-viewer 4.4.0, Photo Sphere Viewer 5.15.1, three.js r185, HDRI obloha (Poly Haven, CC0) |
| `source/skp/rip-rotunda.skp` | model rotundy ve SketchUpu 2026 (2,6 MB, bez terénu) |
| `source/glb/` | původní export ze SketchUpu |
| `source/textures/` | textury rotundy a generátory (procedurální sada, v2 omítka a dveře) |
| `source/scripts/` | Python skripty: data ČÚZK, terén, stromy, GLB scény, bake rotundy |
| `source/data/` | metadata terénu, scény a stromů |
| `source/roof-dae/` | střešní pláště s předpočítanými UV pro SketchUp (kruhové řady šindele) |
| `source/podklady-rip/` | podklady: fotografie, plány, mapy, texty, zdroje a licence |

## Popis

- **Model rotundy** – vlastní model v SketchUpu 2026: loď, apsida a věž jako duté válce, vyžlabené římsy (cavetto), střechy podle historického řezu B. Gruebera (1871) upravené podle řezu 03 (Nováček 2011), okna s šikmými špaletami, kamenný portál s dveřmi, sdružená okna věže (bifora) a zlacený kříž. Díly jsou pojmenované skupiny a komponenty s tagy.
- **Terén a okolí** – DMR 5G (5m mřížka), Ortofoto ČR 4096², ZABAGED (Boumova chata jako blok, les). Les tvoří 28 025 stromů (26 149 listnatých, 1 876 jehličnatých) kreslených instancovaně; okolí rotundy je volnější a k Boumově chatě vede průhledový pruh.
- **Web** – statická stránka: `<model-viewer>` (celá scéna / detail rotundy, přednastavené pohledy, hotspoty), Photo Sphere Viewer s 4 propojenými 360° panoramaty (Před rotundou, Za rotundou, U Boumovy chaty, Nadhled) a sekce Popis, Historie, Podklady, Zdroje. Všechny soubory jsou lokální.

## Data, zdroje a licence

- **Terén, ortofoto, ZABAGED:** © ČÚZK – Český úřad zeměměřický a katastrální, 2026 (DMR 5G, Ortofoto ČR, ZABAGED®).
- **Fotografie:** Wikimedia Commons – autoři a licence jsou uvedeni u každé fotografie na webu a v `source/podklady-rip/README.md`.
- **Plány:** K. Nováček 2011 (in Gojda–Trefný, *Archeologie krajiny pod Řípem*), B. Grueber 1871, L. Mühlstein 1824, F. Vaňek 1865, J. Mánes 1864, E. Poche (ed.), *Umělecké památky Čech* – citováno jako odborná literatura.
- **Texty:** Národní památkový ústav – Památkový katalog; rotundarip.cz.
- **Software:** SketchUp 2026, Python (numpy, Pillow, shapely), Google model-viewer 4.4.0 (Apache-2.0), Photo Sphere Viewer 5.15.1 + Markers plugin (MIT), three.js r185 (MIT).
- **Textury:** vlastní procedurální sada; bílá omítka a dveře z CC0 skenů (ambientCG Plaster007, Poly Haven green_metal_rust); v SKP šindel ze skenu ambientCG WoodSiding012. Webový GLB používá původní procedurální šindel `03-sindel.jpg` mapovaný analyticky po kruzích kolem osy střech (`source/scripts/merge_scene.py`).
- **Panoramata:** vyrenderovaná z webové scény (three.js) a sešitá skriptem; HDRI *Kloofendal 48d Partly Cloudy (Pure Sky)* – Poly Haven (CC0).

## Lokální spuštění

```bash
python3 -m http.server 8000
# http://localhost:8000
```
