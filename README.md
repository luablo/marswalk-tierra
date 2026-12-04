<p align="center">
  <img alt="Next.js 16" src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white">
  <img alt="MapLibre GL" src="https://img.shields.io/badge/MapLibre-GL-396CB2">
  <img alt="OpenStreetMap" src="https://img.shields.io/badge/OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white">
  <img alt="Vercel" src="https://img.shields.io/badge/Vercel-000000?logo=vercel&logoColor=white">
</p>

# MARSWALK Tierra

**Rutas seguras para brigadas y ambulancias cuando un deslave corta el camino.** Es la versión terrestre de MARSWALK, un planificador de rutas que hicimos para caminar en Marte. Aquí funciona en **Huauchinango, Sierra Norte de Puebla**, uno de los municipios afectados por las lluvias de octubre de 2025. Se marca un destino y se elige cómo moverse (a pie, en 4x4 o en ambulancia). La app calcula la ruta más segura con datos reales de elevación y de calles. Si se reporta un deslave, recalcula la ruta y avisa hasta dónde puede llegar un vehículo.

| | |
|---|---|
| **App en línea** | **https://marswalk-tierra.vercel.app** |
| **Repositorio** | https://github.com/luablo/marswalk-tierra |
| **Proyecto original (Marte)** | https://github.com/luablo/martianmap · https://martianmap-rosy.vercel.app |

> Proyecto escolar: Producto III, Unidad III, Universidad Tecnológica de Puebla (UTP), grupo 7C. Se basa en el Producto II, el planificador A* de MARSWALK para Marte.

---

## El problema

Después de un deslave, la brigada necesita saber cuanto antes por dónde subir y hasta dónde llega una ambulancia. El relieve cambió, los caminos están cortados y los mapas ya no sirven. MARSWALK Tierra reúne en una sola pantalla el relieve, las calles y las zonas bloqueadas, y calcula la ruta en segundos desde un celular o una tablet.

## La demostración

> Una brigada sale del **albergue** en el centro de Huauchinango hacia una **comunidad del norte** que quedó incomunicada. Un deslave de unos 800 × 150 m bloquea la ladera por la que se sube normalmente.

| Modo | Sin deslave (`/?deslave=0`) | Con deslave (`/`) |
|---|---|---|
| **A pie** (por el terreno) | 3.9 km · 1 h 28 min · cruza la ladera | 4.5 km · 1 h 35 min · rodea el deslave |
| **Ambulancia** (por calles) | 9.3 km · 22 min · riesgo bajo | 6.2 km · 16 min · riesgo **alto**: llega hasta 0.9 km de la meta |

Con el deslave, la app avisa: *«El deslave corta el camino: ambulancia llega hasta 0.9 km de la meta; el resto, brigada a pie.»*

<p align="center">
  <img src="presentacion/capturas-tierra/antes-despues-deslave.png" alt="Ruta a pie antes y después del deslave en Huauchinango" width="90%">
  <br><em>a) Antes del deslave la ruta sube directo por la ladera. b) Con el deslave reportado (zona «NO PISAR»), el A* lo rodea por el oeste.</em>
</p>

**Aviso:** el deslave, el albergue y las comunidades son **simulados** para la demostración. No son datos oficiales de Protección Civil.

## Qué hace

- **Ruta a pie por el terreno:** A* de 8 vecinos sobre una malla de 10 m (731 × 723 celdas, unos 7.3 × 7.2 km). Busca el menor tiempo y nunca entra en pendientes mayores a las del modo ni en zonas bloqueadas.
- **Vehículos por calles:** el 4x4 y la ambulancia usan A* sobre la red vial de OpenStreetMap (10 136 nodos y 10 840 tramos). Las calles que toca el deslave quedan cortadas. La ambulancia no usa brechas ni caminos de terracería.
- **Llegada parcial:** si el destino ya no se alcanza por calle, la ruta termina en el punto más cercano y la app indica cuántos km faltan a pie.
- **Antes y después:** `?deslave=0` muestra el escenario sin el deslave para compararlos.
- **Capas:** pendiente con semáforo, imagen satelital, relieve sombreado y calles.
- **Métricas:** distancia, tiempo, riesgo y combustible restante. En las rutas por calle, la pendiente máxima aparece como «—» porque la pendiente del terreno no es la de la calle.
- **Pensada para campo:** botones grandes, modo HUD y una interfaz que funciona en celular, tablet y pantalla grande.

## Modos de traslado

Son supuestos de la demostración, no datos oficiales. Están en [`lib/modes.ts`](Frontend/martianmap/lib/modes.ts).

| | A pie | Vehículo 4x4 | Ambulancia |
|---|---|---|---|
| Por dónde va | Terreno (malla de pendiente) | Calles OSM | Calles OSM, sin terracería |
| Pendiente máxima | 25° | 20° | 12° |
| Velocidad en plano | 4 km/h | 20 km/h | 30 km/h |

## Datos

| Capa | Fuente |
|---|---|
| Elevación y pendiente | **AWS Terrain Tiles** (Terrarium, nivel 14). La pendiente se calcula en el navegador al abrir la app. |
| Calles | **OpenStreetMap** © colaboradores de OpenStreetMap, licencia ODbL. Están en `public/data/tierra/roads.json`. |
| Imagen satelital | **Esri World Imagery** |
| Relieve sombreado | **Esri World Hillshade** |
| Albergue, comunidades y deslave | Simulados. Están en `public/data/tierra/pois.geojson` y `nogo.geojson`. |

## Inteligencia artificial: detectar laderas peligrosas (Producto III)

La carpeta [`producto3-ia/`](producto3-ia) tiene los programas que clasifican parches de imagen satelital en **Seguro, Precaución o Peligroso** según su pendiente. El objetivo es que, más adelante, el modelo marque solo las zonas de riesgo después de un desastre.

| Programa | Técnica |
|---|---|
| `02_random_forest.py` | Aprendizaje automático: Random Forest con 37 características de textura (Sobel, LBP y GLCM) |
| `03_mlp.py` | Aprendizaje profundo: red neuronal densa de 3 capas ocultas (256-128-64) |
| `04_cnn.py` + `cnn_numpy.py` | Red neuronal convolucional programada desde cero en NumPy, con retropropagación verificada |
| `05_integracion.py` | Usa el mapa de peligro del modelo como costo en el A* |

La CNN obtuvo el mejor resultado. Los modelos se entrenaron con datos HiRISE del cráter Gale (Marte, Producto II); para usarlos en la Tierra hay que reentrenarlos con imágenes terrestres. Las instrucciones están en [`LEEME.txt`](producto3-ia/LEEME.txt) y la parte del código que justifica cada algoritmo está en [`GUIA_JUSTIFICACION.md`](producto3-ia/GUIA_JUSTIFICACION.md).

## Cómo funciona la ruta

```
A pie:      costo(celda) = distancia / velocidad_real(pendiente, modo)
Vehículos:  costo(tramo) = longitud / (velocidad × factor_de_tipo_de_calle)
```

El A* corre en un **Web Worker** para que la interfaz no se congele. Las distancias usan el radio de la Tierra (6 371 km). Los archivos clave están marcados con comentarios `[JUSTIFICA]`:

| Archivo | Qué hace |
|---|---|
| [`lib/routing/astar-core.ts`](Frontend/martianmap/lib/routing/astar-core.ts) | A* sobre la malla de pendiente, con heurística octil |
| [`lib/routing/roads.ts`](Frontend/martianmap/lib/routing/roads.ts) | A* sobre la red de calles; cortes por deslave y llegada parcial |
| [`lib/routing/astar.ts`](Frontend/martianmap/lib/routing/astar.ts) | Elige terreno o calles según el modo y bloquea las zonas «NO PISAR» |
| [`lib/data/terrarium.ts`](Frontend/martianmap/lib/data/terrarium.ts) | Calcula la pendiente a partir de los mosaicos de elevación |
| [`lib/data/roads.ts`](Frontend/martianmap/lib/data/roads.ts) | Carga las calles en un grafo compacto (CSR) |

```
.
├─ Frontend/martianmap/          # App Next.js 16 + MapLibre
│  ├─ lib/routing/               # A* (terreno y calles)
│  ├─ lib/data/                  # Zona, pendiente (Terrarium) y calles
│  ├─ public/data/tierra/        # Datos de Huauchinango
│  ├─ public/data/gale/          # Datos de Marte (proyecto original)
│  └─ DEMO_TIERRA.md             # Guion de la demostración
├─ producto3-ia/                 # Programas de aprendizaje automático, profundo y CNN
├─ data-pipeline/                # Python: recorte y pendiente (versión Marte)
└─ presentacion/                 # Capturas
```

## Correrla

Necesitas **Node.js 20.9 o más nuevo** e internet (los mosaicos de elevación y los mapas base se descargan al usarla).

```bash
git clone https://github.com/luablo/marswalk-tierra.git
cd marswalk-tierra/Frontend/martianmap
npm install
npm run dev
```

Abre <http://localhost:3000> (con deslave) o <http://localhost:3000/?deslave=0> (antes del deslave). El guion de 2 minutos está en [`DEMO_TIERRA.md`](Frontend/martianmap/DEMO_TIERRA.md).

**Volver a la versión de Marte** sin cambiar código:

```bash
NEXT_PUBLIC_ZONE=gale npm run dev
# PowerShell: $env:NEXT_PUBLIC_ZONE="gale"; npm run dev
```

**Notas de campo (opcional).** Las notas compartidas usan Supabase. Sin claves en `.env.local`, la app funciona igual y las notas se guardan solo en el navegador.

**Producción.** `npm run build` revisa primero los archivos de datos (`npm run check-data`). En Vercel, el proyecto usa `Frontend/martianmap` como Root Directory y cada push a `main` se publica solo.

## Limitaciones

- El deslave, el albergue y las comunidades son simulados; la zona bloqueada se marca a mano.
- La pendiente de los mosaicos tiene la resolución de los modelos de elevación públicos y no refleja cambios recientes del terreno.
- Las calles son una foto de OpenStreetMap; no se actualizan solas.
- Los modelos de IA se entrenaron con datos de Marte y todavía no están conectados a la app.

## Uso de inteligencia artificial

La adaptación a la Tierra, la red de calles, los programas de IA y este README se hicieron con ayuda de **Claude** (Anthropic). Las decisiones, las pruebas y el resultado final son responsabilidad del autor.

## Créditos

**Producto III (versión Tierra):** Luis Angel Carcamo Huerta.

**MARSWALK original (Marte):** Julieta Rodriguez Cid, Fernanda De Jesus Gonzalez, Julio Cesar Trinidad Garcia y Luis Angel Carcamo Huerta.

Elevación: AWS Terrain Tiles (Mapzen/Tilezen, derivados de SRTM y otras fuentes públicas). Calles © colaboradores de OpenStreetMap (ODbL). Imagen y relieve: Esri, Maxar, Earthstar Geographics y la comunidad de usuarios de GIS. Datos de Marte: NASA/JPL-Caltech y University of Arizona (HiRISE). Este proyecto no está afiliado a NASA ni a Protección Civil.
