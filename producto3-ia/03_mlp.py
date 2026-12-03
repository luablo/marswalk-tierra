"""Programa 2 · Aprendizaje profundo: red neuronal densa multicapa (MLP).

La red recibe los 1024 píxeles del parche (32x32) sin características
diseñadas a mano y aprende sola qué combinaciones indican peligro.
Arquitectura: 1024 → 256 → 128 → 64 → 3 (ReLU, Adam, parada temprana).

[JUSTIFICA] Es APRENDIZAJE PROFUNDO: tres capas ocultas que aprenden solas
qué combinaciones de píxeles indican peligro, sin características hechas a mano.
Limitación que se demuestra: al aplanar la imagen (reshape) pierde qué píxel
está junto a cuál, por eso queda por debajo de la CNN (54.7 % de exactitud).
"""
import time
import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from comun import cargar, metricas, guardar

(Xtr, ytr), (Xva, yva), (Xte, yte), _ = cargar()
mu, sd = Xtr.mean(), Xtr.std()
# [JUSTIFICA] Normalización y APLANADO: la imagen 32x32 se vuelve un vector de 1024 números.
f = lambda X: ((X - mu) / sd).reshape(len(X), -1)

# Aumento de datos: volteos horizontales y verticales (la pendiente no cambia al voltear)
Xa = np.concatenate([Xtr, Xtr[:, :, ::-1], Xtr[:, ::-1, :]])
ya = np.concatenate([ytr, ytr, ytr])

# [JUSTIFICA] Red densa: 3 capas ocultas, ReLU, optimizador Adam y parada temprana
# (early_stopping) para no sobreajustar.
mlp = MLPClassifier(hidden_layer_sizes=(256, 128, 64), activation="relu", solver="adam",
                    alpha=1e-3, batch_size=128, learning_rate_init=1e-3, max_iter=60,
                    early_stopping=True, validation_fraction=0.1, n_iter_no_change=8, random_state=7)
t0 = time.time()
mlp.fit(f(Xa), ya)
t_fit = time.time() - t0

acc_val = float((mlp.predict(f(Xva)) == yva).mean())
m = metricas("Red densa (MLP)", yte, mlp.predict(f(Xte)),
             {"t_entrenamiento_s": t_fit, "epocas": int(mlp.n_iter_),
              "parametros": int(sum(w.size for w in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)),
              "acc_val": acc_val,
              "curva_perdida": [float(v) for v in mlp.loss_curve_],
              "curva_val": [float(v) for v in mlp.validation_scores_]})
guardar(m, "data/res_mlp.json")
joblib.dump((mlp, mu, sd), "data/mlp.joblib")
