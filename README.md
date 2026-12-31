# Rotunda sv. Jiří a sv. Vojtěcha na Řípu – 3D model a virtuální prohlídka

Semestrální práce **155YDPD – Vizualizace a distribuce prostorových dat** (ČVUT FSv, Katedra geomatiky, 2026).

Webová aplikace: **https://polucifier.github.io/ydpd-radchenko/**

## Obsah repozitáře

| cesta | obsah |
|---|---|
| `index.html` | webová stránka (virtuální prohlídka, popis, historie, podklady, zdroje) |
| `assets/model/scena_web.glb` | webová scéna: terén 1300 × 1300 m (5m mřížka DMR 5G + ortofoto 4096²), Boumova chata, 28 978 instancovaných stromů, rotunda |
| `assets/model/rotunda.glb` | čistý glTF model samotné rotundy (počátek ve středu lodi, apsida +X, 19 tis. trojúhelníků) |
| `assets/img/` | fotografie, plány, mapy a referenční snímky použité na webu (zmenšené) |
| `assets/vendor/` | model-viewer 4.4.0, HDRI obloha (Poly Haven, CC0) |
| `source/skp/rip-rotunda.skp` | model ve SketchUpu 2026 (včetně terénu a okolí) |
| `source/glb/` | původní export ze SketchUpu |
| `source/textures/` | procedurální textury (omítka, šindel, kov, kámen, sklo, okenice, zlacení, dřevo) + generátor |
| `source/scripts/` | Python skripty: stažení a zpracování dat ČÚZK, terén, stromy, stavba GLB, sloučení scény |
| `source/data/` | metadata terénu, scény a stromů |
| `source/podklady-rip/` | kompletní balíček podkladů (fotografie, plány, mapy, texty, index se zdroji a licencemi) |

## Jak to funguje

- **Model rotundy** – vlastní model v SketchUpu 2026: tři duté válce (loď, apsida, věž), vyžlabené římsy (cavetto), střechy podle historického řezu B. Gruebera (1871) upravené na výšky dle řezu 03 (Nováček 2011), okna s šikmými špaletami, třívrstvý kamenný portál s dveřmi, sdružená okna věže (bifora) a zlacený kříž. Díly jsou pojmenované skupiny a komponenty s tagy, s vlastními texturami.
- **Terén a okolí** – DMR 5G (1 m → 5m mřížka), ortofoto ČR 4096², ZABAGED (Boumova chata jako blok, cesty v ortofotu, les). Stromy: 27 132 listnatých + 1 846 jehličnatých (1 strom / 30 m², akcenty), v GLB pomocí `EXT_mesh_gpu_instancing` (4 draw cally).
- **Web** – statická stránka s `<model-viewer>` (dva režimy: celá scéna / detail rotundy, přednastavené pohledy, hotspoty s popisky), **virtuální prohlídkou v Photo Sphere Viewer 5.15** (4 propojená 360° panoramata vyrenderovaná z 3D scény: Před rotundou, U věže, U apsidy, Nadhled; interaktivní markery s popisem, dobovými fotografiemi a odkazy mezi panoramaty) a sekcemi Popis, Historie, Podklady, Zdroje. Lokální soubory, žádné externí CDN.

## Data, zdroje a licence

- **Terén, ortofoto, ZABAGED**: © ČÚZK – Český úřad zeměměřický a katastrální, 2026 (DMR 5G, Ortofoto ČR, ZABAGED®).
- **Fotografie**: Wikimedia Commons – autoři a licence (CC BY-SA 3.0/4.0, CC BY 4.0, public domain) jsou uvedeni u každé fotografie na webu a v `source/podklady-rip/README.md`.
- **Plány**: K. Nováček 2011 (in Gojda–Trefný, *Archeologie krajiny pod Řípem*), B. Grueber 1871, L. Mühlstein 1824, F. Vaňek 1865, J. Mánes 1864, E. Poche (ed.), *Umělecké památky Čech* – citováno jako odborná literatura.
- **Texty**: Národní památkový ústav – Památkový katalog; rotundarip.cz.
- **Referenční 3D snímky**: 3DČesko.cz (archiv Internet Archive) – pouze vizuální kontrola.
- **Software**: SketchUp 2026, Python (numpy, Pillow, shapely), Google model-viewer 4.4.0 (Apache-2.0), Photo Sphere Viewer 5.15.1 + Markers plugin (MIT) s three.js r185, HDRI *Kloofendal 48d Partly Cloudy (Pure Sky)* – Poly Haven (CC0), textury *WoodSiding012* a *Plaster007* – ambientCG (CC0), *green_metal_rust* – Poly Haven (CC0).
- **Textury rotundy**: `source/textures/` – v2 sada (02 hladká bílá omítka `omitka-bila-v2` z ambientCG Plaster007, 04 dveře `dvere-v2` z Poly Haven green_metal_rust – CC0) a původní procedurální sada; generátory jsou tamtéž. Skica používá na střechách sken `sindel-v2`; **webový GLB** používá původní procedurální šindel `03-sindel.jpg` (6 řad na dlaždici 0,96 × 0,96 m), mapovaný analyticky (`source/scripts/merge_scene.py`, funkce `roof_uv`) – kruhové řady kolem osy každé střechy (U = azimut s celočíselným počtem opakování, V = délka po poledníku), takže se textura na kuželových střechách netrhá.
- **Oprava normál věže**: export ze SketchUpu měl na stěnách věže okolo oken nakloněné normály (na rozhraní fasád vznikaly tmavé svislé „stínové“ pruhy). `merge_scene.py` normály vnějšího válce věže přepočítá na radiální (funkce v cyklu bake) – stěna věže je pak osvětlená plynule.
- **Panoramata**: `assets/pano/` – 4 ekvikrektangulární panoramata 4096×2048 px vyrenderovaná z webové scény (three.js) a sešitá skriptem.
- **Kruhové řady šindele v SKP**: SketchUp sám neumí na kuželové střeše mapovat texturu po kruzích (`Projected` je jen plošná projekce a láme se). Připravený import `source/roof-dae/strechy-sindel-kruhy.dae` (+ `03-sindel.jpg`) obsahuje tři střešní pláště se stejnou geometrií a předpočítanými UV souřadnicemi (kruhy kolem osy, dlaždice 0,96 m) – po importu do SKP sedí přes původní střechy, stačí smazat staré plochy s materiálem `Sindel`.

## Lokální spuštění

Stačí otevřít `index.html` přes libovolný statický server (kvůli načítání GLB/HDR):

```bash
python3 -m http.server 8000
# http://localhost:8000
```
