"""Utilidades compartidas: carga del dataset y métricas."""
import json
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score, confusion_matrix

CLASES = ["Seguro", "Precaución", "Peligroso"]


def cargar():
    d = np.load("data/dataset.npz")
    X, y, s = d["X"].astype(np.float32), d["y"], d["split"]
    return (X[s == 0], y[s == 0]), (X[s == 1], y[s == 1]), (X[s == 2], y[s == 2]), d


# [JUSTIFICA] Métricas del informe: exactitud, F1 macro, precisión/recall por clase
# y matriz de confusión. El recall de «Peligroso» es la métrica clave de seguridad.
def metricas(nombre, y_true, y_pred, extra=None):
    m = {
        "modelo": nombre,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro")),
        "precision": precision_score(y_true, y_pred, average=None).tolist(),
        "recall": recall_score(y_true, y_pred, average=None).tolist(),
        "f1": f1_score(y_true, y_pred, average=None).tolist(),
        "matriz": confusion_matrix(y_true, y_pred).tolist(),
    }
    if extra:
        m.update(extra)
    print(f"\n== {nombre} ==")
    print(f"Exactitud: {m['accuracy']:.3f}   F1 macro: {m['f1_macro']:.3f}")
    for k, c in enumerate(CLASES):
        print(f"  {c:11s} precisión={m['precision'][k]:.3f} recall={m['recall'][k]:.3f} f1={m['f1'][k]:.3f}")
    print("Matriz de confusión (filas = real):\n", np.array(m["matriz"]))
    return m


def guardar(m, ruta):
    json.dump(m, open(ruta, "w"), indent=2, ensure_ascii=False)
