"""Integración con MARSWALK: mapa de peligro predicho y ruta A*.

[JUSTIFICA] Une el APRENDIZAJE (la CNN predice el peligro con solo la imagen) con la
BÚSQUEDA (el A* del Producto II usa ese mapa como costo) y mide la ruta contra la
pendiente real. Es el experimento de la sección 4.5 del informe.

Compara tres formas de planear la ruta Base EVA -> Boxwork B-4 en una zona
que el modelo NUNCA vio durante el entrenamiento:
  A) Con modelo de elevación (DTM): lo que hace MARSWALK hoy.
  B) Solo con la imagen + CNN: sin DTM, la red decide qué zonas evitar.
  C) Línea recta: sin ninguna información del terreno.
Cada ruta se evalúa contra la pendiente REAL del DTM.
"""
import heapq
import json
import sys
import numpy as np
import joblib
from cnn_numpy import CNN, F32

MODELO = sys.argv[1] if len(sys.argv) > 1 else "cnn"
d = np.load("data/dataset.npz")
X, y, pos, split = d["X"].astype(np.float32), d["y"], d["pos"], d["split"]
meta = json.load(open("data/meta.json"))
H, W = meta["height"], meta["width"]
slope = np.fromfile("data/slope.bin", np.uint8).reshape(H, W).astype(np.float32)

# ---------- 1. Mapa de peligro para toda la zona ----------
if MODELO == "cnn":
    net = CNN(size=32); pz = net.load("data/cnn_pesos.npz")
    pred = net.predict_proba((((X - float(pz["mu"])) / float(pz["sd"])).astype(F32))[..., None]).argmax(1)
else:
    from importlib import import_module
    rf = joblib.load("data/rf.joblib")
    car = import_module("02_random_forest").caracteristicas
    pred = rf.predict(np.stack([car(p) for p in X]))

PATCH, CORE = 24, 12
off = (PATCH - CORE) // 2
mapa_pred = np.full((H, W), -1, np.int8)
mapa_real = np.full((H, W), -1, np.int8)
for (r0, c0), yp, yr in zip(pos, pred, y):
    mapa_pred[r0 + off:r0 + off + CORE, c0 + off:c0 + off + CORE] = yp
    mapa_real[r0 + off:r0 + off + CORE, c0 + off:c0 + off + CORE] = yr
np.savez_compressed("data/mapas.npz", pred=mapa_pred, real=mapa_real)

# ---------- 2. A* (8 vecinos) sobre la zona de demostración ----------
R0, R1, C0, C1 = 672, 1344, 384, 964
S = slope[R0:R1, C0:C1]
V_PLANO, S_MAX = 3.0 / 3.6, 15.0           # m/s a pie; pendiente máxima del traje


def velocidad_real(s):
    return np.where(s > S_MAX, 0.05, V_PLANO * (1 - 0.6 * np.minimum(s, S_MAX) / S_MAX))


# [JUSTIFICA] A* con 8 vecinos y heurística de distancia en línea recta / velocidad máxima
# (admisible: nunca sobreestima), igual que lib/routing/astar-core.ts de la app.
def astar(bloqueo, vel, ini, fin):
    h, w = bloqueo.shape
    vmax = vel.max()
    heur = lambda r, c: 4.0 * np.hypot(r - fin[0], c - fin[1]) / vmax
    g = np.full((h, w), np.inf); g[ini] = 0
    padre = {}
    abiertos = [(heur(*ini), ini)]
    pasos = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while abiertos:
        _, (r, c) = heapq.heappop(abiertos)
        if (r, c) == fin:
            break
        for dr, dc in pasos:
            rr, cc = r + dr, c + dc
            if 0 <= rr < h and 0 <= cc < w and not bloqueo[rr, cc]:
                dist = 4.0 * (1.4142 if dr and dc else 1.0)
                ng = g[r, c] + dist / vel[rr, cc]
                if ng < g[rr, cc]:
                    g[rr, cc] = ng; padre[(rr, cc)] = (r, c)
                    heapq.heappush(abiertos, (ng + heur(rr, cc), (rr, cc)))
    ruta, n = [fin], fin
    while n != ini:
        n = padre[n]; ruta.append(n)
    return ruta[::-1]


def linea(ini, fin):
    n = int(max(abs(fin[0] - ini[0]), abs(fin[1] - ini[1]))) + 1
    return [(int(round(ini[0] + (fin[0] - ini[0]) * t)), int(round(ini[1] + (fin[1] - ini[1]) * t)))
            for t in np.linspace(0, 1, n)]


def evaluar(nombre, ruta):
    r = np.array(ruta)
    s = S[r[:, 0], r[:, 1]]
    seg = np.hypot(*np.diff(r, axis=0).T) * 4.0
    s_seg = np.maximum(s[1:], s[:-1])
    v = V_PLANO * (1 - 0.6 * np.minimum(s_seg, S_MAX) / S_MAX)
    return {"ruta": nombre, "distancia_m": float(seg.sum()),
            "tiempo_min": float((seg / v).sum() / 60),
            "pend_max": float(s.max()),
            "tramo_peligroso_m": float(seg[s_seg > S_MAX].sum()),
            "pct_peligroso": float(100 * seg[s_seg > S_MAX].sum() / seg.sum()),
            "celdas": [[int(a + R0), int(b + C0)] for a, b in ruta]}


ini, fin = (800 - R0, 509 - C0), (1021 - R0, 823 - C0)
# A) con DTM
bloq_a = S > S_MAX
bloq_a[ini] = bloq_a[fin] = False
ruta_a = astar(bloq_a, velocidad_real(S), ini, fin)
# B) solo imagen + modelo
P = mapa_pred[R0:R1, C0:C1]
# Con un bloqueo duro no queda ningún camino: el modelo marca peligro en toda la franja.
# Se usa penalización: cruzar una celda «Peligroso» cuesta 10 veces más tiempo que una «Segura».
# [JUSTIFICA] Aquí el modelo de IA se convierte en costo para el A*.
vel_b = np.choose(np.clip(P, 0, 2), [V_PLANO, V_PLANO * 0.6, V_PLANO * 0.1]).astype(float)
bloq_b = np.zeros_like(P, bool)
sin_ruta_bloqueo = True
ruta_b = astar(bloq_b, vel_b, ini, fin)
# C) línea recta
ruta_c = linea(ini, fin)

res = [evaluar("A) Con modelo de elevación (DTM)", ruta_a),
       evaluar(f"B) Solo imagen + {MODELO.upper()}", ruta_b),
       evaluar("C) Línea recta (sin información)", ruta_c)]
zona_real = mapa_real[R0:R1, C0:C1]
acuerdo = float((P[zona_real >= 0] == zona_real[zona_real >= 0]).mean())
json.dump({"modelo": MODELO, "zona": [R0, R1, C0, C1], "acuerdo_mapa": acuerdo, "rutas": res},
          open("data/res_integracion.json", "w"), indent=1, ensure_ascii=False)
print(f"Acuerdo del mapa predicho con el real en la zona: {acuerdo:.3f}")
for r in res:
    print(f"{r['ruta']:38s} {r['distancia_m']:7.0f} m  {r['tiempo_min']:5.1f} min  "
          f"pend.máx {r['pend_max']:4.0f}°  tramo >15°: {r['tramo_peligroso_m']:5.0f} m ({r['pct_peligroso']:.1f} %)")
