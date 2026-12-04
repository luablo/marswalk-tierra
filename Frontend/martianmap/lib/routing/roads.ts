// Demo Tierra (rama modificacion-luis): ruteo de vehículos POR CALLES.
// [JUSTIFICA] Mismo algoritmo A* del Producto II, pero sobre un GRAFO de calles de
// OpenStreetMap en lugar de la malla de terreno: los nodos son cruces/puntos de la
// calle y las aristas son tramos con su longitud. El deslave bloquea los tramos que
// toca. Si el deslave corta el único camino, el vehículo llega hasta el punto más
// cercano posible y la app avisa que el resto es a pie.
import { computeMetrics } from "@/lib/metrics";
import { MODES } from "@/lib/modes";
import type { LonLat, ModeId, NoGo, RoadGraph, RouteResult, ZoneData } from "@/lib/types";

const RAD = Math.PI / 180;
const EARTH_R = 6_371_000;
const TRACK = 7; // clase "track" (terracería): la ambulancia no la usa

function distM(a: LonLat, b: LonLat): number {
  const dx = (b[0] - a[0]) * RAD * EARTH_R * Math.cos(((a[1] + b[1]) / 2) * RAD);
  const dy = (b[1] - a[1]) * RAD * EARTH_R;
  return Math.hypot(dx, dy);
}

function inRing(x: number, y: number, ring: number[][]): boolean {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}

function insideNoGo(nogo: NoGo | null, x: number, y: number): boolean {
  for (const f of nogo?.features ?? []) {
    const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const p of polys) {
      if (inRing(x, y, p[0] as number[][]) && !p.slice(1).some((h) => inRing(x, y, h as number[][]))) return true;
    }
  }
  return false;
}

/** [JUSTIFICA] Tramos de calle bloqueados: un extremo o el punto medio cae en el deslave. */
function blockedEdges(g: RoadGraph, nogo: NoGo | null): Uint8Array {
  const out = new Uint8Array(g.to.length);
  if (!nogo?.features.length) return out;
  const n = g.lon.length;
  const inNode = new Uint8Array(n);
  for (let i = 0; i < n; i++) inNode[i] = insideNoGo(nogo, g.lon[i], g.lat[i]) ? 1 : 0;
  for (let a = 0; a < n; a++) {
    for (let k = g.off[a]; k < g.off[a + 1]; k++) {
      const b = g.to[k];
      if (inNode[a] || inNode[b] || insideNoGo(nogo, (g.lon[a] + g.lon[b]) / 2, (g.lat[a] + g.lat[b]) / 2)) out[k] = 1;
    }
  }
  return out;
}

function nearestNode(g: RoadGraph, p: LonLat): number {
  let best = -1, bd = Infinity;
  for (let i = 0; i < g.lon.length; i++) {
    const d = distM(p, [g.lon[i], g.lat[i]]);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}

class Heap {
  k: number[] = []; v: number[] = [];
  get size() { return this.k.length; }
  push(key: number, val: number) {
    const { k, v } = this; let i = k.length; k.push(key); v.push(val);
    while (i > 0) { const p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; }
    k[i] = key; v[i] = val;
  }
  pop(): number {
    const { k, v } = this; const top = v[0]; const lk = k.pop()!, lv = v.pop()!; const n = k.length;
    if (n > 0) {
      let i = 0;
      for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && k[c + 1] < k[c]) c++; if (k[c] >= lk) break; k[i] = k[c]; v[i] = v[c]; i = c; }
      k[i] = lk; v[i] = lv;
    }
    return top;
  }
}

const blockedCache = new WeakMap<RoadGraph, Uint8Array>();

/** Devuelve null si no hay red de calles; el llamador usa entonces el A* de terreno. */
export function roadRoute(zone: ZoneData, from: LonLat, to: LonLat, mode: ModeId): RouteResult | null {
  const g = zone.roads;
  if (!g) return null;
  const m = MODES[mode];
  let blocked = blockedCache.get(g);
  if (!blocked) { blocked = blockedEdges(g, zone.nogo); blockedCache.set(g, blocked); }

  const s = nearestNode(g, from), t = nearestNode(g, to);
  if (s < 0 || t < 0) return null;
  const mPerMin = (m.speedKmh * 1000) / 60;
  const goal: LonLat = [g.lon[t], g.lat[t]];

  // [JUSTIFICA] A*: f = g (minutos por calle) + h (línea recta a la meta / velocidad máxima).
  const n = g.lon.length;
  const cost = new Float64Array(n).fill(Infinity);
  const prev = new Int32Array(n).fill(-1);
  const closed = new Uint8Array(n);
  const heap = new Heap();
  cost[s] = 0; heap.push(distM(from, goal) / mPerMin, s);
  while (heap.size) {
    const u = heap.pop();
    if (closed[u]) continue;
    closed[u] = 1;
    if (u === t) break;
    for (let k = g.off[u]; k < g.off[u + 1]; k++) {
      if (blocked[k]) continue;
      if (mode === "pressurized_rover" && g.cls[k] === TRACK) continue;
      const v = g.to[k];
      const nc = cost[u] + g.len[k] / (mPerMin * g.factor[g.cls[k]]);
      if (nc < cost[v]) { cost[v] = nc; prev[v] = u; heap.push(nc + distM([g.lon[v], g.lat[v]], goal) / mPerMin, v); }
    }
  }

  // Si el deslave dejó la meta incomunicada: ir al punto alcanzado más cercano a ella.
  let end = t;
  const reached = closed[t] === 1;
  if (!reached) {
    let bd = Infinity;
    for (let i = 0; i < n; i++) if (closed[i]) { const d = distM([g.lon[i], g.lat[i]], to); if (d < bd) { bd = d; end = i; } }
  }

  const nodes: number[] = [];
  for (let c = end; c !== -1; c = prev[c]) nodes.push(c);
  nodes.reverse();
  const path: LonLat[] = [from, ...nodes.map((i) => [g.lon[i], g.lat[i]] as LonLat)];
  if (reached) path.push(to);

  let distanceM = 0;
  for (let i = 1; i < path.length; i++) distanceM += distM(path[i - 1], path[i]);
  const timeMin = cost[end] + (distM(from, path[1] ?? from) + (reached ? distM(goal, to) : 0)) / (mPerMin * 0.3);

  // En calles no se reporta pendiente: el relieve de 30 m mezcla la ladera junto a la
  // calle con la calle misma y daría valores engañosos (la tarjeta muestra «—»).
  const metrics = computeMetrics(distanceM, m, null, timeMin);

  const warning = reached
    ? undefined
    : `El deslave corta el camino: ${m.label.toLowerCase()} llega hasta ${(distM(path[path.length - 1], to) / 1000).toFixed(1)} km de la meta; el resto, brigada a pie.`;
  return { ...metrics, ...(warning ? { risk: "ALTO" as const, warning } : {}), path, straightLine: false };
}
