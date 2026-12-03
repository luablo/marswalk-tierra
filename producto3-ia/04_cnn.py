"""Programa 3 · Red neuronal convolucional (CNN) entrenada desde cero con NumPy.

[JUSTIFICA] Ciclo de ENTRENAMIENTO de la CNN: lotes de 64 imágenes, aumento de datos,
retropropagación, Adam y parada temprana con el conjunto de validación.
"""
import json
import time
import numpy as np
from cnn_numpy import CNN, F32
from comun import cargar, metricas, guardar

(Xtr, ytr), (Xva, yva), (Xte, yte), _ = cargar()
mu, sd = float(Xtr.mean()), float(Xtr.std())
norm = lambda X: ((X - mu) / sd).astype(F32)[..., None]
Xtr, Xva, Xte = norm(Xtr), norm(Xva), norm(Xte)

EPOCAS, BS, LR = 40, 64, 1e-3
net = CNN(size=32)
rng = np.random.default_rng(7)
hist = {"loss": [], "acc_train": [], "acc_val": []}
mejor, mejor_ep, paciencia = -1, 0, 0
t0 = time.time()
for ep in range(1, EPOCAS + 1):
    lr = LR * (0.5 if ep > 15 else 1.0) * (0.4 if ep > 28 else 1.0)
    idx = rng.permutation(len(Xtr))
    perdidas, aciertos = [], 0
    for i in range(0, len(idx), BS):
        b = idx[i:i + BS]
        xb, yb = Xtr[b].copy(), ytr[b]
        # Aumento de datos: volteos aleatorios (la pendiente no cambia)
        f1 = rng.random(len(b)) < 0.5; xb[f1] = xb[f1, :, ::-1]
        f2 = rng.random(len(b)) < 0.5; xb[f2] = xb[f2, ::-1, :]
        # [JUSTIFICA] Un paso de aprendizaje: predecir -> medir el error -> corregir los pesos
        logits, cache = net.forward(xb, train=True)
        aciertos += int((logits.argmax(1) == yb).sum())
        loss, g = net.backward(logits, yb, cache)
        net.adam(g, lr)
        perdidas.append(loss)
    acc_val = float((net.predict_proba(Xva).argmax(1) == yva).mean())
    hist["loss"].append(float(np.mean(perdidas)))
    hist["acc_train"].append(aciertos / len(idx))
    hist["acc_val"].append(acc_val)
    print(f"época {ep:2d}  pérdida={hist['loss'][-1]:.4f}  acc_train={hist['acc_train'][-1]:.3f}  "
          f"acc_val={acc_val:.3f}  ({time.time()-t0:.0f} s)", flush=True)
    # [JUSTIFICA] PARADA TEMPRANA: se guardan solo los pesos de la mejor época en validación
    # (época 20) para evitar el sobreajuste que se ve en la figura 4 del informe.
    if acc_val > mejor:
        mejor, mejor_ep, paciencia = acc_val, ep, 0
        net.save("data/cnn_pesos.npz", mu=mu, sd=sd)
    else:
        paciencia += 1
        if paciencia >= 10:
            print("Parada temprana"); break
t_fit = time.time() - t0

net.load("data/cnn_pesos.npz")
m = metricas("CNN (NumPy)", yte, net.predict_proba(Xte).argmax(1),
             {"t_entrenamiento_s": t_fit, "mejor_epoca": mejor_ep, "acc_val": mejor,
              "parametros": net.n_parametros(), "historial": hist})
guardar(m, "data/res_cnn.json")
