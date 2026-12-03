// [JUSTIFICA] Demo Tierra: de ELEVACIÓN a PENDIENTE, el dato que usa el A*.
// Demo Tierra (rama modificacion-luis).
// Calcula la malla de pendiente (misma forma que slope.bin) a partir de los mosaicos
// de elevación "Terrarium" de AWS Terrain Tiles (públicos, con CORS abierto).
// Así la zona de la Tierra no necesita slope.bin: se arma en el navegador al cargar.
//
// Terrarium codifica la elevación en RGB: metros = R·256 + G + B/256 − 32768.
// Fuente: https://registry.opendata.aws/terrain-tiles/ (SRTM, GMTED y otros).
import type { ZoneMeta } from "@/lib/types";

const TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png";
const EARTH_R = 6_371_000;
const RAD = Math.PI / 180;

const lonToX = (lon: number, z: number) => ((lon + 180) / 360) * 2 ** z;
const latToY = (lat: number, z: number) => {
  const r = lat * RAD;
  return ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z;
};

async function decodeTile(z: number, x: number, y: number): Promise<Float32Array> {
  const out = new Float32Array(256 * 256).fill(NaN);
  try {
    const url = TILE_URL.replace("{z}", String(z)).replace("{x}", String(x)).replace("{y}", String(y));
    const blob = await (await fetch(url)).blob();
    const bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const canvas = new OffscreenCanvas(256, 256);
    const ctx = canvas.getContext("2d");
    if (!ctx) return out;
    ctx.drawImage(bmp, 0, 0);
    const d = ctx.getImageData(0, 0, 256, 256).data;
    for (let i = 0; i < 256 * 256; i++) {
      const k = 4 * i;
      const m = d[k] * 256 + d[k + 1] + d[k + 2] / 256 - 32768;
      // Píxeles vacíos o transparentes = sin dato
      if (d[k + 3] > 0 && m > -500 && m < 9000) out[i] = m;
    }
  } catch {
    /* un mosaico que falla queda sin dato y se rellena con vecinos */
  }
  return out;
}

/** Devuelve la pendiente en grados (Uint8, fila 0 = norte) para la malla de meta. */
export async function slopeFromTerrarium(meta: ZoneMeta, z = 14): Promise<Uint8Array> {
  const { west, east, north, south } = meta.bounds;
  const { width: w, height: h } = meta;
  const x0 = Math.floor(lonToX(west, z)), x1 = Math.floor(lonToX(east, z));
  const y0 = Math.floor(latToY(north, z)), y1 = Math.floor(latToY(south, z));
  const W = (x1 - x0 + 1) * 256, H = (y1 - y0 + 1) * 256;

  // 1. Mosaico de elevación
  const elev = new Float32Array(W * H).fill(NaN);
  const jobs: Promise<void>[] = [];
  for (let ty = y0; ty <= y1; ty++) {
    for (let tx = x0; tx <= x1; tx++) {
      jobs.push(decodeTile(z, tx, ty).then((t) => {
        const ox = (tx - x0) * 256, oy = (ty - y0) * 256;
        for (let j = 0; j < 256; j++) elev.set(t.subarray(j * 256, j * 256 + 256), (oy + j) * W + ox);
      }));
    }
  }
  await Promise.all(jobs);

  // 2. Elevación en el centro de cada celda (bilineal, ignorando píxeles sin dato)
  const zc = new Float32Array(w * h);
  const at = (i: number, j: number) => elev[Math.min(H - 1, Math.max(0, j)) * W + Math.min(W - 1, Math.max(0, i))];
  for (let r = 0; r < h; r++) {
    const lat = north - ((r + 0.5) / h) * (north - south);
    const py = (latToY(lat, z) - y0) * 256 - 0.5;
    const j = Math.floor(py), fy = py - j;
    for (let c = 0; c < w; c++) {
      const lon = west + ((c + 0.5) / w) * (east - west);
      const px = (lonToX(lon, z) - x0) * 256 - 0.5;
      const i = Math.floor(px), fx = px - i;
      const vals = [at(i, j), at(i + 1, j), at(i, j + 1), at(i + 1, j + 1)];
      const wts = [(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy];
      let s = 0, sw = 0;
      for (let k = 0; k < 4; k++) if (!Number.isNaN(vals[k])) { s += vals[k] * wts[k]; sw += wts[k]; }
      zc[r * w + c] = sw > 0 ? s / sw : NaN;
    }
  }
  // Rellena celdas sin dato con la celda vecina válida (izquierda o arriba)
  for (let k = 0; k < zc.length; k++) {
    if (Number.isNaN(zc[k])) zc[k] = k % w > 0 ? zc[k - 1] : k >= w ? zc[k - w] : 0;
  }

  // [JUSTIFICA] Pendiente = arctan(|gradiente|): se mide cuánto cambia la altura a
  // izquierda/derecha y arriba/abajo de cada celda (diferencias centrales).
  // 3. Pendiente por diferencias centrales
  const midLat = ((north + south) / 2) * RAD;
  const dx = ((east - west) * RAD * EARTH_R * Math.cos(midLat)) / w;
  const dy = ((north - south) * RAD * EARTH_R) / h;
  const slope = new Uint8Array(w * h);
  for (let r = 0; r < h; r++) {
    for (let c = 0; c < w; c++) {
      const cl = Math.max(c - 1, 0), cr = Math.min(c + 1, w - 1);
      const ru = Math.max(r - 1, 0), rd = Math.min(r + 1, h - 1);
      const gx = (zc[r * w + cr] - zc[r * w + cl]) / ((cr - cl) * dx);
      const gy = (zc[rd * w + c] - zc[ru * w + c]) / ((rd - ru) * dy);
      slope[r * w + c] = Math.min(90, Math.round(Math.atan(Math.hypot(gx, gy)) / RAD));
    }
  }
  return slope;
}
