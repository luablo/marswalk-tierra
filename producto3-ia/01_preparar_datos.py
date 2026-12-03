"""Programa 0 · Preparación de datos.

[JUSTIFICA] Convierte el problema en APRENDIZAJE SUPERVISADO: cada ejemplo es una
imagen (X) y su etiqueta (y) sale de la pendiente REAL del modelo de elevación,
no de un dibujo a mano. Así los tres programas aprenden de datos verificables.

Construye un dataset de parches de imagen HiRISE (cráter Gale) etiquetados
con la transitabilidad a pie derivada del modelo de elevación (DTM).

Entrada  : ortofoto HiRISE (ortho.webp) y pendiente en grados a 4 m/celda (slope.bin)
Salida   : data/dataset.npz con X (parches 32x32 px), y (clase), split (train/val/test)
Clases   : 0 = Seguro, 1 = Precaución, 2 = Peligroso (umbral del traje: 15°)
"""
import json
import numpy as np
from PIL import Image

PATCH, CORE, STRIDE, BLOCK = 24, 12, 12, 96   # celdas de 4 m
SEED = 7

meta = json.load(open("data/meta.json"))
H, W = meta["height"], meta["width"]
slope = np.fromfile("data/slope.bin", np.uint8).reshape(H, W).astype(np.float32)
# Ortofoto a resolución nativa (~2.97 m/px). Cada parche de 24x24 celdas de pendiente (96 m)
# se recorta de la ortofoto y se lleva a 32x32 px.
ortho = Image.open("data/ortho.webp").convert("L")
OW, OH = ortho.size
sx, sy = OW / W, OH / H
IMG = 32


# [JUSTIFICA] Mismo semáforo del Producto II para caminar (máx. 15°).
# Se usa el percentil 90 de la pendiente: basta con que una parte del recorte
# sea empinada para considerarlo riesgoso.
def etiqueta(p90):
    """Semáforo de MARSWALK para el modo a pie (pendiente máxima 15°)."""
    if p90 < 9:      # < 60 % del máximo
        return 0
    if p90 < 15:
        return 1
    return 2


rng = np.random.default_rng(SEED)
nby, nbx = H // BLOCK + 1, W // BLOCK + 1
r = rng.random((nby, nbx))
# [JUSTIFICA] División por BLOQUES de 384 m y no al azar por recorte: si se mezclaran
# recortes vecinos en entrenamiento y prueba, el modelo "haría trampa" porque se parecen.
block_split = np.where(r < 0.75, 0, np.where(r < 0.90, 1, 2))  # 0 train, 1 val, 2 test (por bloques: evita fuga espacial)
# Zona de demostración (ruta Base EVA -> Boxwork B-4/B-2): siempre en prueba, el modelo nunca la ve
ZONA = (672, 1344, 384, 964)   # filas, columnas en celdas de 4 m
block_split[ZONA[0] // BLOCK:ZONA[1] // BLOCK, ZONA[2] // BLOCK:] = 2

X, y, split, pos, p90s = [], [], [], [], []
off = (PATCH - CORE) // 2
for r0 in range(0, H - PATCH + 1, STRIDE):
    for c0 in range(0, W - PATCH + 1, STRIDE):
        core = slope[r0 + off:r0 + off + CORE, c0 + off:c0 + off + CORE]
        p90 = float(np.percentile(core, 90))
        cy, cx = r0 + PATCH // 2, c0 + PATCH // 2
        caja = (c0 * sx, r0 * sy, (c0 + PATCH) * sx, (r0 + PATCH) * sy)
        X.append(np.array(ortho.resize((IMG, IMG), Image.BILINEAR, box=caja), np.uint8))
        y.append(etiqueta(p90))
        split.append(block_split[cy // BLOCK, cx // BLOCK])
        pos.append((r0, c0))
        p90s.append(p90)

X, y, split, pos = np.array(X), np.array(y), np.array(split), np.array(pos)
np.savez_compressed("data/dataset.npz", X=X, y=y, split=split, pos=pos, p90=np.array(p90s))

nombres = ["Seguro", "Precaución", "Peligroso"]
print(f"Parches: {len(y)}  (tamaño {PATCH}x{PATCH} celdas = {PATCH*4} m)")
for s, n in enumerate(["train", "val", "test"]):
    m = split == s
    cuenta = [int((y[m] == k).sum()) for k in range(3)]
    print(f"{n:5s}: {m.sum():6d}  " + "  ".join(f"{nombres[k]}={cuenta[k]}" for k in range(3)))
