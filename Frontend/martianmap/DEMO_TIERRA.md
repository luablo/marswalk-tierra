# Demo Tierra: rutas seguras ante un deslave (rama `modificacion-luis`)

Demostración rápida de cómo MARSWALK (Producto II) se usa en la Tierra.
Zona: **Huauchinango, Sierra Norte de Puebla** (≈ 7.3 × 7.2 km, malla de 10 m).

## Cómo correrla

```bash
cd Frontend/martianmap
npm run dev
```

| URL | Qué muestra |
|---|---|
| http://localhost:3000/?deslave=0 | **Antes** del deslave: la ruta normal |
| http://localhost:3000/ | **Después**: el deslave bloquea el paso y la ruta se recalcula |

Para volver a la versión de Marte sin cambiar código:
`NEXT_PUBLIC_ZONE=gale npm run dev` (en PowerShell: `$env:NEXT_PUBLIC_ZONE="gale"; npm run dev`).

## Guion sugerido (2 minutos)

1. Abrir `/?deslave=0`. Modo **A pie**. Buscar **Comunidad incomunicada** → ruta de unos 3.9 km que pasa por la ladera del norte.
2. Explicar: la pendiente se calcula al momento con datos de elevación reales (AWS Terrain Tiles); el semáforo y el A* son los mismos del Producto II.
3. Abrir `/` (con deslave). Buscar el mismo destino → la ruta **rodea la zona roja** (unos 4.5 km). En Marte esa zona era «NO PISAR»; aquí es un deslave reportado.
4. Cambiar a **Ambulancia**: los vehículos circulan **por calles** (red vial de OpenStreetMap, `public/data/tierra/roads.json`). En `/?deslave=0` llega por calles (≈ 9.3 km, 22 min). En `/` el deslave corta el único camino: la ambulancia llega hasta ≈ 0.9 km de la comunidad y la app avisa «el resto, brigada a pie».
5. Cerrar: el modelo de IA del Producto III serviría para marcar estas zonas automáticamente desde una imagen satelital.

Resultado verificado con un A* equivalente sobre los mismos datos (a pie, pendiente máx. 25°):
antes ≈ 3.90 km / 87 min (cruza el deslave) · después ≈ 4.48 km / 95 min (lo rodea). La app puede dar cifras un poco distintas porque su costo por pendiente es el del Producto II.
Ver `public/data/tierra/vista_previa_demo.jpg`.

## Qué se cambió

| Archivo | Cambio |
|---|---|
| `lib/data/terrarium.ts` (nuevo) | Calcula la pendiente desde mosaicos de elevación Terrarium de AWS |
| `lib/data/zone.ts` | Zona activa `tierra` por defecto; usa Terrarium si no hay `slope.bin`; `?deslave=0` |
| `lib/geo.ts` | Radio de la Tierra (6 371 km) en lugar del de Marte |
| `lib/data/roads.ts` · `lib/routing/roads.ts` (nuevos) | Red de calles OSM y A* por calles para 4x4 y ambulancia; el deslave bloquea los tramos que toca |
| `lib/modes.ts` | Modos A pie / Vehículo 4x4 / Ambulancia (supuestos de la demo) |
| `lib/types.ts` | Campos opcionales `terrain` y `evento` |
| `components/map/layers/basemap.ts` | Mapas base: Satélite (Esri), Relieve (Esri) y Calles (OSM) |
| `components/panels/TopBar.tsx` | Etiquetas «HUAUCHINANGO, PUE.» y «DEMO DESLAVE» |
| `public/data/tierra/` (nuevo) | `meta.json`, `pois.geojson`, `nogo.geojson` (deslave), `roads.json` (calles © OpenStreetMap, ODbL) |

**Importante:** el deslave, el albergue y las comunidades son **simulados** para la demostración; no son datos oficiales.
La demo necesita internet (mosaicos de elevación y mapas base).
