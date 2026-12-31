# Říp – terén, okolí a vegetace pro semestrální práci 155YDPD

Tato složka obsahuje data a skripty, které jsem připravil k modelu rotundy:
**terén celého Řípu 1300 × 1300 m, ortofoto texturu, chatu, cesty (jako vylučovací zóny)
a les 1/30 m² + zahuštěný okruh 100 m (1/15 m²) – celkem 28 978 stromů.**

Stav: 26. 12. 2026. Model rotundy (`rotunda.glb`) od tebe zatím není – po jeho dodání
ho vložím do webové scény (`scena_web.glb`).

---

## 1. Hlavní výstupy (`output/`)

| Soubor | Velikost | Co to je |
|---|---|---|
| `teren_skp.glb` | 2,9 MB | **LOD pro SketchUp (desktop):** terén 8 m mřížka (52 488 tris, textura 2048²), chata, **2 904 zjednodušených stromů** (LOD proxy ~30 tris/strom). Celkem ~140 tis. tris. |
| `scena_web_teren.glb` | 9,3 MB | **Webová scéna (bez rotundy):** terén 5 m mřížka (135 200 tris, ortofoto 4096²), chata, **28 978 stromů** jako GPU instance (`EXT_mesh_gpu_instancing`) – 3,08 M tris, ale jen 4 instancované draw cally. Ověřeno v three.js i v `model-viewer` 4.4. |

Náhledy: `preview/web_nahled_modelviewer.png` (model-viewer), `preview/web_nahled_side.png`
(three.js), `preview/lod_nahled_skp.png` (LOD pro SketchUp), `preview/kontrola_stromy.jpg`
(body stromů nad ortofotem – kontrola rozmístění), `preview/hillshade_rip.png`.

---

## 2. Jak naimportovat terén do SketchUpu (desktop 26.2)

1. **Nový model**, šablona v metrech (Window → Model Info → Units: Meters).
2. **File → Import → `output/teren_skp.glb`** (formát glTF Binary), v Options nech
   **Preserve Drawing Origin** zapnuté. Import může pár desítek sekund trvat.
3. **Kontrola:**
   - Tape Measure: terén má **1300 m** od okraje k okraji.
   - Sever je směr **+zelené osy (Y)** – chata (Boumova chata) leží **jižně** od rotundy,
     tj. v záporném směru zelené osy, cca 105 m od středu.
   - Terén je v **absolutní výšce**: modrá osa (Z) od cca 257 m (okraje) do 461 m (vrchol)
     – odpovídá to postupu z cvičení 10.
4. **Rotunda:** až budeš mít `rotunda.glb` (jen rotunda, počátek v patě uprostřed, apse k +X):
   File → Import → `rotunda.glb`, Preserve Drawing Origin. Přistane na (0, 0, 0).
   Nástrojem Move ji posuň **svisle (modrý směr) o +460,60 m** – to je výška DMR 5G v ose
   rotundy (střed scény). Apsida musí mířit k **+X (východ, červená osa)**, věž k −X.
   (DMR je holý terén; pokud by model seděl o pár cm jinak, srovnej podle sebe.)
5. **Tagy:** `Podklady` (půdorys, zamknout), `Teren`, `Budovy`, `Stromy`, `Rotunda`.
   Po importu GLB jsou v modelu skupiny/uzly *Teren*, *Budovy* (chata) a *Stromy*;
   při modelování rotundy si `Teren` a `Stromy` skryj (Eye icon), ať je viewport svižný.
6. Ulož `rip_rotunda.skp`. Pro web **exportuj jen rotundu** (ideálně v samostatném souboru
   s rotundou): File → Export → 3D Model → `.glb` → `rotunda.glb`. Pošli mi ho a já ho
   vložím do instancované webové scény (`scena_web.glb`).

**Proč 2 904 stromů a ne 28 978?** 28 978 stromů × 82–108 tris ≈ 3,1 M tris – SketchUp Web
(ani desktop) to jako samostatné komponenty nerozchodí a GLB export z SketchUpu by měl
stovky MB. Proto je v `.skp` LOD s ~2 900 zjednodušenými stromy a plný les je
v instancované webové verzi. Je to standardní optimalizace (LOD) a patří to do popisu práce.

**Pozn. k orientaci:** glTF je Y-up, zatímco SketchUp je Z-up. SketchUp importer převede
`glTF (x, y, z) → SketchUp (x, −z, y)`, takže `X = východ`, `Y (zelená) = sever`,
`Z (modrá) = výška`. Kdyby model po importu ležel na boku, otoč celý model o 90° kolem červené osy
(nemělo by nastat).

---

## 3. Data a parametry

### Souřadnice scény
- Střed = **centroid půdorysu rotundy** (ZABAGED, budova „Svatý Jiří“):
  S-JTSK (EPSG:5514) **X = −747 555,3 / Y = −1 008 783,0**;
  WGS-84 **50,386457 N / 14,289528 E**.
- Lokální souřadnice: **E** = východ (+x, red), **N** = sever (+y, green);
  v glTF je `X = E`, `Y = výška (m n. m.)`, `Z = −N`.
- Scéna: čtverec **1300 × 1300 m** (E, N ∈ [−650, 650]).
- **Výška paty rotundy / středu scény: 460,60 m n. m.** (DMR 5G v ose rotundy).
- Terén: min 256,7 m, max 460,7 m (vrchol je ~5 m severně od středu).

### Terén
- Zdroj: **DMR 5G** (ČÚZK, ArcGIS ImageServer), 1 m/px, S-JTSK, ořez ±665 m.
- Web: mřížka **5 m** (261 × 261 vzorků, 135 200 tris), ortofoto **4096 × 4096**.
- SketchUp LOD: mřížka **8 m** (163 × 163, 52 488 tris), ortofoto **2048 × 2048**.
- Textura: **Ortofoto ČR** (WMS ČÚZK), bbox EPSG:4326, lineární v lon/lat, ořez ±665 m
  (`data/ortho_meta.json`); obrázek je čtvercový (jen jiné rozlišení, mapování z bboxu).

### Vegetace (ZABAGED, vrstvy 144/140/135)
| Vrstva | Plocha | Hustota | Počet | Výška |
|---|---|---|---|---|
| Les (144) mimo okruh 100 m | ~76,4 ha | 1 / 30 m² | 24 900 | dle `vyska_p` (2,5–25 m) |
| Les v okruhu **100 m** (hero ring) | ~2,7 ha | 1 / 15 m² | 1 867 | dle `vyska_p` |
| Křoviny (140) | 6,5 ha | 1 / 30 m² | 2 144 | 3–5,5 m |
| Sady / zahrady (135) | 0,7 ha | 1 / 100 m² | 67 | 5–8 m |
| **Celkem** | | | **28 978** | |

- Typ: `typ = 1` listnatý (`listnac.glb`), `typ = 2` jehličnatý (`jehlicnan.glb`).
  Mapování dle `druh_p`: *listnaté* → listnatý, *smíšené* → 45 % jehličnatý,
  *jehličnaté* → jehličnatý, křoviny → 12 % jehličnatý. Výsledek: **27 132 listnatých
  (93,6 %) + 1 846 jehličnatých (6,4 %)** – odpovídá skutečnému složení lesa na Řípu.
- Mřížka: šestimístná (hex) mřížka s náhodným posunem a jitterem ±0,24 rozestupu;
  rozestup 5,89 m pro 1/30 m², 4,16 m pro 1/15 m².
- Výška stromu = `vyska` (scale Y), šířka = `vyska × wx`, `wx` ∈ 0,86–1,14, náhodné
  otočení kolem svislé osy. Výška paty = bilineárně z 5m terénní mřížky − 0,2 m.
- Vyloučené zóny: okruh **14 m** okolo rotundy, budovy **+ 3 m**, cesty **+ 1,8 m**,
  silnice **+ 3 m**.
- LOD 2 904 stromů: hero ring si nechává 34 % (635), les mimo 8,5 % (2 117),
  křoviny 6 %, sady 6 %. LOD stromy jsou jednoduché proxy: listnatý = pětiboký kmen +
  ikosahedr (30 tris), jehličnan = kmen + 3 jehlany (28 tris).

### Okolí
- **Boumova chata**: ZABAGED budova, cca E −36,3 / N −98,5 (105 m JJZ od rotundy),
  půdorys 14,6 × 9,6 m (min. opsaný obdélník), zjednodušený blok se sedlovou střechou
  (římsa ≈ 457 m, hřeben ≈ 460 m n. m.). `base_z` je mírně pod nejnižším rohem.
- Cesty (29 prvků) a silnice (1 prvek) jsou použity jen jako vylučovací zóny pro stromy –
  v terénu jsou vidět v ortofotu. Samostatné 3D pásy jsem nedělal (zbytečné).

---

## 4. Struktura složky

```
projekt-rip/
├── README.md                 tento soubor
├── output/
│   ├── teren_skp.glb         LOD pro SketchUp (import)
│   └── scena_web_teren.glb   web (instancovaný les; bez rotundy)
├── data/
│   ├── scene_meta.json, ortho_meta.json, terrain_meta.json, trees_summary.json
│   ├── dmr5g_10m.tif         DMR 5G 1 m/px, S-JTSK (✓ ověřeno v GDAL)
│   ├── ortofoto_4096.jpg, ortofoto_2048.jpg
│   ├── zabaged_*.geojson     budovy(99), cesty(83), silnice(79), les(142,144),
│   │                         křoviny(140), sady(135), vzrostlý strom(14)
│   ├── terrain_5m.npz, terrain_8m.npz   mřížky výšek (e, n, H)
│   ├── trees_full.npz / stromy_full.csv  28 978 stromů (E, N, alt, typ, vyska, rot, wx, zone)
│   ├── trees_lod.npz          2 904 stromů pro SketchUp LOD
│   └── listnac.glb, jehlicnan.glb  (kopie dodaných modelů)
├── scripts/
│   ├── 01_download_data.py   stažení DMR, ortofota a ZABAGED z ČÚZK
│   ├── 02_terrain.py         výškové mřížky 5 m a 8 m + hillshade
│   ├── 03_trees.py           generování stromů + kontrola
│   ├── geo.py, glbwrite.py   pomocné moduly (transformace, zápis glTF)
│   └── 04_build_glb.py       stavba obou GLB (terén, chata, stromy, instancing)
└── preview/                  náhledy a testovací HTML
```

Skripty jdou pustit znovu: `python3 scripts/01_...py` → `02` → `03` → `04`
(vyžaduje Python 3 s numpy, shapely, pyproj, PIL a osgeo/gdal).

---

## 5. Zdroje a atribuce

- **DMR 5G, Ortofoto ČR, katastrální mapa**: © ČÚZK (Český úřad zeměměřický a katastrální),
  WMS/ArcGIS služby, data stažena 26. 12. 2026.
- **ZABAGED® – polohopis**: © ČÚZK, ArcGIS REST (`ags.cuzk.cz/arcgis/rest/services/ZABAGED_POLOHOPIS`).
- **Modely stromů** `listnac.glb` a `jehlicnan.glb`: dodané v rámci cvičení 10 (k155cvut.github.io).
- **Ortofoto**: WMS ČÚZK `ags.cuzk.gov.cz/arcgis1/services/ORTOFOTO/MapServer/WMSServer`.
- Na webu nezapomeň uvést: „Data © ČÚZK (DMR 5G, Ortofoto ČR, ZABAGED)“.

---

## 6. Kontrola / testy, které už proběhly

- Khronos glTF Validator: oba GLB **0 errors, 0 warnings** (`scena_web_teren.glb` jen
  info o neznámé extenzi `EXT_mesh_gpu_instancing` – validátor ji nezná, three.js ano).
- three.js r185 (GLTFLoader): načteno, 57 956 instancí (2 primitive × 2 typy), render
  i v softwarovém SwiftShaderu ~0,2 s/snímek; na GPU bez problémů.
- model-viewer 4.4: načteno a vykresleno (viz `preview/web_nahled_modelviewer.png`);
  v konzoli 4× „Mesh is missing primitive index association“ – neškodné (týká se
  instancovaných primitiv; na zobrazení nemá vliv).
- Rozmístění stromů zkontrolováno nad ortofotem (`preview/kontrola_stromy.jpg`):
  průměrná barva pod stromy RGB (48, 62, 56) vs. náhodné body (78, 91, 76) → sedí na les.
- Chata: ZABAGED budova v okolí 400 m od rotundy kromě kaple = Boumova chata
  (101,6 m², E −36,3 / N −98,5); uložena jako jednoduchý blok se sedlovou střechou.

## 7. Co ještě přijde

1. **`rotunda.glb` od tebe** → vložení do webové scény, kontrola měřítka a orientace
   (apse +X), export `output/scena_web.glb` (instancovaný les + rotunda + chata).
2. Webová aplikace (model-viewer/three.js + popis, historie, podklady se zdroji, galerie
   fotek, virtuální prohlídka z panoramat vyrenderovaných nástrojem „Panorama z 3D modelu“).
3. Optimalizace pro web (případně snížit JPEG texturu z q=88 na ~80, cílem ~7 MB).

---

## 8. Časté otázky

**Proč jsou v terénu vidět „střechy“ a cesty i mimo les?** Ortofoto je aktuální ortofoto ČR;
les je překrytý 3D stromy, okolní pole jsou jen textura na terénu (žádné 3D plodiny).

**Můžu změnit hustotu nebo okruh?** Ano – v `scripts/03_trees.py` (`hero`, `HERO_R`, `cell`)
a pak `04_build_glb.py`.

**Je potřeba QGIS?** Ne – skripty nahrazují celý blok cvičení 10 (ArcGIS Pro/QGIS/Qgis2threejs).
Data z QGISu se dají načíst (GeoTIFF a GeoJSON jsou v S-JTSK).
