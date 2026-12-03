"""Programa 1 · Aprendizaje automático: Random Forest.

Cada parche se describe con características diseñadas a mano
(brillo, contraste, bordes y textura) y un bosque aleatorio decide la clase.

[JUSTIFICA] Es la LÍNEA BASE de aprendizaje automático clásico:
  - Una persona decide QUÉ medir de la imagen (función caracteristicas).
  - El modelo solo aprende CÓMO combinar esas medidas (RandomForestClassifier).
  - Es interpretable: feature_importances_ dice qué rasgo pesa más.
Resultado en prueba: 58.4 % de exactitud, F1 macro 0.56.
"""
import time
import joblib
import numpy as np
from scipy import ndimage
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern
from sklearn.ensemble import RandomForestClassifier
from comun import cargar, metricas, guardar

NOMBRES = (
    ["media", "desv", "p10", "p50", "p90", "rango"]
    + [f"hist_{i}" for i in range(8)]
    + ["grad_media", "grad_desv", "grad_p90", "laplaciano_desv", "dif_cuadrantes"]
    + [f"lbp_{i}" for i in range(10)]
    + [f"glcm_{p}_d{d}" for p in ["contraste", "homogeneidad", "energia", "correlacion"] for d in (1, 2)]
)


# [JUSTIFICA] Ingeniería de características: 37 números por imagen.
def caracteristicas(p):
    p = p.astype(np.float32)
    # Brillo: media, variación y percentiles (laderas = zonas muy claras y muy oscuras)
    f = [p.mean(), p.std(), *np.percentile(p, [10, 50, 90]), np.ptp(p)]
    f += list(np.histogram(p, bins=8, range=(0, 255))[0] / p.size)
    # Bordes con el filtro de Sobel: los escarpes producen bordes fuertes
    gx, gy = ndimage.sobel(p, 1), ndimage.sobel(p, 0)
    g = np.hypot(gx, gy)
    f += [g.mean(), g.std(), np.percentile(g, 90), ndimage.laplace(p).std()]
    h = p.shape[0] // 2
    q = [p[:h, :h].mean(), p[:h, h:].mean(), p[h:, :h].mean(), p[h:, h:].mean()]
    f.append(np.ptp(q))                                   # contraste de sombras entre cuadrantes
    # Textura LBP: patrones locales de claro/oscuro
    lbp = local_binary_pattern(p.astype(np.uint8), 8, 1, "uniform")
    f += list(np.histogram(lbp, bins=10, range=(0, 10))[0] / p.size)
    # Textura GLCM: qué tan seguido aparecen pares de tonos vecinos
    q8 = (p // 32).astype(np.uint8)                       # 8 niveles de gris
    glcm = graycomatrix(q8, [1, 2], [0, np.pi / 2], levels=8, symmetric=True, normed=True)
    for prop in ["contrast", "homogeneity", "energy", "correlation"]:
        v = graycoprops(glcm, prop)                       # (distancias, ángulos)
        f += list(np.nan_to_num(v.mean(axis=1)))
    return np.array(f, np.float32)


if __name__ == "__main__":
    (Xtr, ytr), (Xva, yva), (Xte, yte), _ = cargar()
    t0 = time.time()
    Ftr = np.stack([caracteristicas(p) for p in Xtr])
    Fva = np.stack([caracteristicas(p) for p in Xva])
    Fte = np.stack([caracteristicas(p) for p in Xte])
    print(f"Características: {Ftr.shape[1]}  (extracción {time.time()-t0:.1f} s)")

    # [JUSTIFICA] Bosque de 300 árboles de decisión que votan; class_weight="balanced"
    # evita que el modelo favorezca la clase más frecuente (Peligroso).
    rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=2, class_weight="balanced",
                                n_jobs=-1, random_state=7)
    t0 = time.time()
    rf.fit(np.vstack([Ftr, Fva]), np.concatenate([ytr, yva]))   # sin hiperparámetros que ajustar: usa train+val
    t_fit = time.time() - t0
    m = metricas("Random Forest", yte, rf.predict(Fte),
                 {"t_entrenamiento_s": t_fit, "n_caracteristicas": int(Ftr.shape[1]),
                  "importancias": dict(sorted(zip(NOMBRES, rf.feature_importances_.round(4).tolist()),
                                              key=lambda kv: -kv[1])[:10])})
    guardar(m, "data/res_rf.json")
    joblib.dump(rf, "data/rf.joblib")
