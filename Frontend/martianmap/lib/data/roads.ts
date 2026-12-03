// Demo Tierra (rama modificacion-luis): red de calles para vehículos (4x4 y ambulancia).
// Lee public/data/<zona>/roads.json (extracto de OpenStreetMap) y lo convierte en un
// grafo compacto (formato CSR) que el Web Worker puede recibir sin copiar objetos grandes.
import type { RoadGraph } from "@/lib/types";

/** Formato de roads.json: nodos [lon, lat, lon, lat, …] y aristas [a, b, clase, …]. */
interface RoadsFile {
  nodes: number[];
  edges: number[];
}

/** Factor de velocidad por clase de calle (1 = velocidad del modo). */
const FACTOR = [1, 1, 0.9, 0.8, 0.6, 0.6, 0.4, 0.3];
const RAD = Math.PI / 180;
const EARTH_R = 6_371_000;

export async function loadRoads(base: string): Promise<RoadGraph | null> {
  try {
    const r = await fetch(`${base}/roads.json`);
    if (!r.ok) return null;
    const d = (await r.json()) as RoadsFile;
    const n = d.nodes.length / 2;
    const lon = new Float64Array(n), lat = new Float64Array(n);
    for (let i = 0; i < n; i++) { lon[i] = d.nodes[2 * i]; lat[i] = d.nodes[2 * i + 1]; }

    // Cada calle es de doble sentido: grado de cada nodo -> desplazamientos (CSR)
    const m = d.edges.length / 3;
    const deg = new Int32Array(n + 1);
    for (let e = 0; e < m; e++) { deg[d.edges[3 * e] + 1]++; deg[d.edges[3 * e + 1] + 1]++; }
    for (let i = 0; i < n; i++) deg[i + 1] += deg[i];
    const off = deg.slice();
    const to = new Int32Array(2 * m), len = new Float32Array(2 * m), cls = new Uint8Array(2 * m);
    const fill = off.slice();
    for (let e = 0; e < m; e++) {
      const a = d.edges[3 * e], b = d.edges[3 * e + 1], c = d.edges[3 * e + 2];
      const dx = (lon[b] - lon[a]) * RAD * EARTH_R * Math.cos(((lat[a] + lat[b]) / 2) * RAD);
      const dy = (lat[b] - lat[a]) * RAD * EARTH_R;
      const L = Math.hypot(dx, dy);
      let k = fill[a]++; to[k] = b; len[k] = L; cls[k] = c;
      k = fill[b]++; to[k] = a; len[k] = L; cls[k] = c;
    }
    return { lon, lat, off, to, len, cls, factor: Float32Array.from(FACTOR) };
  } catch {
    return null;
  }
}
