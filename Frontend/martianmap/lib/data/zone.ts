// Dueño: P1 (Datos). Lee lo que hay en public/data/gale/ y lo deja listo en memoria.
import type { NoGo, Poi, Weather, ZoneData, ZoneMeta } from "@/lib/types";
import { slopeFromTerrarium } from "./terrarium";
import { loadRoads } from "./roads";

/** Zona activa. Rama modificacion-luis: "tierra" (Huauchinango, Puebla) por defecto; NEXT_PUBLIC_ZONE=gale vuelve a Marte. */
export const ZONE = process.env.NEXT_PUBLIC_ZONE ?? "tierra";
export const IS_EARTH = ZONE !== "gale";
export const ZONE_URL = `/data/${ZONE}`;

async function json<T>(url: string): Promise<T | null> {
  try {
    const r = await fetch(url);
    return r.ok ? ((await r.json()) as T) : null;
  } catch {
    return null;
  }
}

async function bytes(url: string): Promise<Uint8Array | null> {
  try {
    const r = await fetch(url);
    return r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  } catch {
    return null;
  }
}

/** meta.json es obligatorio; el resto es opcional y vale null/[] si falta. */
export async function loadZone(base = ZONE_URL): Promise<ZoneData> {
  const meta = await json<ZoneMeta>(`${base}/meta.json`);
  if (!meta) throw new Error(`No se pudo leer ${base}/meta.json`);

  const [slopeFile, nogo, pois, weather, roads] = await Promise.all([
    bytes(`${base}/slope.bin`),
    json<NoGo>(`${base}/nogo.geojson`),
    json<{ features: { properties: Omit<Poi, "lon" | "lat">; geometry: { coordinates: [number, number] } }[] }>(
      `${base}/pois.geojson`,
    ),
    json<Weather>(`${base}/weather.json`),
    IS_EARTH ? loadRoads(base) : Promise.resolve(null),
  ]);

  // Demo Tierra: sin slope.bin, la pendiente se calcula con mosaicos Terrarium (AWS).
  const slope = slopeFile ?? (meta.terrain === "terrarium" ? await slopeFromTerrarium(meta) : null);

  // Demo Tierra: ?deslave=0 muestra la situación ANTES del deslave (sin ese polígono).
  if (nogo && typeof window !== "undefined" && new URLSearchParams(window.location.search).get("deslave") === "0") {
    nogo.features = nogo.features.filter((f) => f.properties?.evento !== "deslave");
  }

  if (slope && slope.length !== meta.width * meta.height) {
    console.warn(
      `slope.bin mide ${slope.length} bytes; meta.json dice ${meta.width}×${meta.height}`,
    );
  }

  return {
    meta,
    slope,
    nogo,
    pois:
      pois?.features.map((f) => ({
        ...f.properties,
        lon: f.geometry.coordinates[0],
        lat: f.geometry.coordinates[1],
      })) ?? [],
    weather,
    roads,
  };
}
