# Terén, okolí a vegetace – 155YDPD

Data a skripty pro terén a okolí rotundy na Řípu: terén 1300 × 1300 m, ortofoto, Boumova chata, cesty a 28 025 stromů.

## Výstupy

| Soubor | Obsah |
|---|---|
| `teren_skp.glb` | LOD pro SketchUp: terén 8m mřížka (52 488 tris, ortofoto 2048²), chata, 2 535 zjednodušených stromů |
| `scena_web_teren.glb` | webová scéna bez rotundy: terén 5m mřížka (135 200 tris, ortofoto 4096²), chata, 28 025 stromů jako GPU instance (`EXT_mesh_gpu_instancing`) |

## Data a parametry

- **Souřadnice:** střed = centroid půdorysu rotundy, S-JTSK (EPSG:5514) X = −747 555,3 / Y = −1 008 783,0; WGS-84 50,386457 N / 14,289528 E; výška 460,60 m n. m. Lokální souřadnice glTF: X = východ, Y = výška, Z = −sever. Scéna je čtverec 1300 × 1300 m.
- **Terén:** DMR 5G (© ČÚZK, 1 m/px), mřížky 5 m (web) a 8 m (SketchUp LOD); Ortofoto ČR (© ČÚZK) 4096² a 2048².
- **Vegetace (ZABAGED®):** les 1 strom / 30 m²; okolí rotundy do 34 m a průhledový pruh k Boumově chatě jsou bez stromů, stromy blíž vrcholu jsou nižší (0,80–1,0× výška). Celkem 28 025 stromů (26 149 listnatých, 1 876 jehličnatých). Vyloučené zóny: budovy + 3 m, cesty + 1,8 m, silnice + 3 m. LOD pro SketchUp obsahuje 2 535 stromů.
- **Boumova chata:** ZABAGED®, zjednodušený blok se sedlovou střechou (~105 m JJZ od rotundy); cesty a silnice jsou vidět v ortofotu.

## Skripty (`source/scripts/`)

- `01_download_data.py` – stažení DMR 5G, ortofota a ZABAGED® z ČÚZK
- `02_terrain.py` – výškové mřížky a hillshade
- `03_trees.py` – generování stromů
- `04_build_glb.py` – stavba GLB (terén, chata, stromy, instancing)
- `geo.py`, `glbwrite.py` – pomocné moduly

## Zdroje

- DMR 5G, Ortofoto ČR, ZABAGED® – © ČÚZK (2026).
- Modely stromů `listnac.glb`, `jehlicnan.glb` – cvičení 10 (k155cvut.github.io).
