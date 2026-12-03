"""Genera las figuras del informe a partir de los resultados guardados."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from PIL import Image

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": "#333333",
                     "xtick.color": "#555555", "ytick.color": "#555555", "axes.titleweight": "bold",
                     "axes.titlesize": 11, "figure.dpi": 100})
TXT = "#333333"
MODELOS = [("res_rf.json", "Random Forest", "#257de0"),
           ("res_mlp.json", "Red densa (MLP)", "#f47230"),
           ("res_cnn.json", "CNN", "#00b894")]
CLASES = ["Seguro", "Precaución", "Peligroso"]
ESTADO = ["#0aac23", "#fbb315", "#dc3c3d"]          # paleta de estado (siempre con etiqueta)
cmap_estado = ListedColormap(ESTADO)
res = {n: json.load(open(f"data/{f}")) for f, n, _ in MODELOS}
meta = json.load(open("data/meta.json"))
H, W = meta["height"], meta["width"]
slope = np.fromfile("data/slope.bin", np.uint8).reshape(H, W)
ortho = Image.open("data/ortho.webp").convert("L").resize((W, H), Image.BILINEAR)
integ = json.load(open("data/res_integracion.json"))
R0, R1, C0, C1 = integ["zona"]
leyenda_estado = [Patch(color=ESTADO[k], label=CLASES[k]) for k in range(3)]


def guardar(fig, nombre):
    fig.savefig(f"fig/{nombre}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- Figura 1: datos de entrada y etiquetas ----
d = np.load("data/dataset.npz")
fig = plt.figure(figsize=(12, 4.8))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.45], wspace=0.12)
ax = fig.add_subplot(gs[0]); ax.imshow(np.array(ortho)[R0:R1, C0:C1], cmap="gray"); ax.set_title("a) Ortofoto (entrada)"); ax.axis("off")
sem = np.digitize(slope[R0:R1, C0:C1], [9, 15])
ax = fig.add_subplot(gs[1]); ax.imshow(sem, cmap=cmap_estado, vmin=0, vmax=2, interpolation="nearest")
ax.set_title("b) Pendiente (etiqueta)"); ax.axis("off")
ax.legend(handles=leyenda_estado, loc="lower left", fontsize=8, frameon=True, framealpha=0.9)
sub = gs[2].subgridspec(3, 5, wspace=0.06, hspace=0.06)
rng = np.random.default_rng(3)
for k in range(3):
    idx = rng.choice(np.where(d["y"] == k)[0], 5, replace=False)
    for j, i in enumerate(idx):
        a = fig.add_subplot(sub[k, j]); a.imshow(d["X"][i], cmap="gray", vmin=0, vmax=255); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(True); s.set_color(ESTADO[k]); s.set_linewidth(2.5)
        if j == 0:
            a.set_ylabel(CLASES[k], fontsize=8.5, color=TXT, labelpad=4)
        if k == 0 and j == 2:
            a.set_title("c) Parches de 96 × 96 m")
guardar(fig, "fig1_datos")

# ---- Figura 2: comparación de modelos ----
metr = [("Exactitud", lambda m: m["accuracy"]), ("F1 macro", lambda m: m["f1_macro"]),
        ("Recall «Peligroso»", lambda m: m["recall"][2]), ("Precisión «Peligroso»", lambda m: m["precision"][2])]
fig, ax = plt.subplots(figsize=(8.6, 3.6))
x = np.arange(len(metr)); bw = 0.26
for i, (_, n, col) in enumerate(MODELOS):
    vals = [f(res[n]) for _, f in metr]
    b = ax.bar(x + (i - 1) * bw, vals, bw - 0.03, color=col, label=n, zorder=3)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=8, color=TXT)
ax.set_xticks(x); ax.set_xticklabels([m for m, _ in metr])
ax.set_ylim(0, 1); ax.set_ylabel("Valor (0 a 1)")
ax.axhline(1 / 3, color="#999999", lw=1, ls="--", zorder=2)
ax.text(-0.62, 1 / 3 + 0.015, "azar (0.33)", ha="left", fontsize=8, color="#777777")
ax.grid(axis="y", color="#e7e7e7", zorder=0)
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.16), frameon=False)
guardar(fig, "fig2_comparacion")

# ---- Figura 3: matrices de confusión ----
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.5))
for ax, (_, n, _) in zip(axs, MODELOS):
    M = np.array(res[n]["matriz"]); Mn = M / M.sum(1, keepdims=True)
    ax.imshow(Mn, cmap="Blues", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{Mn[i,j]*100:.0f} %\n({M[i,j]})", ha="center", va="center", fontsize=8.5,
                    color="white" if Mn[i, j] > 0.55 else TXT)
    ax.set_xticks(range(3)); ax.set_yticks(range(3))
    ax.set_xticklabels(CLASES, fontsize=8.5); ax.set_yticklabels(CLASES, fontsize=8.5)
    ax.set_xlabel("Predicción"); ax.set_title(n)
    for s in ax.spines.values():
        s.set_visible(False)
axs[0].set_ylabel("Clase real")
fig.tight_layout()
guardar(fig, "fig3_matrices")

# ---- Figura 4: curvas de entrenamiento ----
h = res["CNN"]["historial"]; ep = np.arange(1, len(h["loss"]) + 1)
mlp = res["Red densa (MLP)"]
fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
axs[0].plot(ep, h["loss"], color="#00b894", lw=2, label="CNN")
axs[0].plot(np.arange(1, len(mlp["curva_perdida"]) + 1), mlp["curva_perdida"], color="#f47230", lw=2, label="Red densa (MLP)")
axs[0].set_title("a) Pérdida de entrenamiento"); axs[0].set_xlabel("Época"); axs[0].set_ylabel("Entropía cruzada")
axs[0].legend(frameon=False); axs[0].grid(color="#e7e7e7")
axs[1].plot(ep, h["acc_train"], color="#00b894", lw=2, ls="--", label="CNN · entrenamiento")
axs[1].plot(ep, h["acc_val"], color="#00b894", lw=2, label="CNN · validación")
be = res["CNN"]["mejor_epoca"]
axs[1].plot(be, h["acc_val"][be - 1], "o", ms=8, color="#00b894", mec="white", mew=2)
axs[1].annotate(f"mejor época ({be})", (be, h["acc_val"][be - 1]), xytext=(0, -22), textcoords="offset points",
                ha="center", fontsize=8, color=TXT)
axs[1].set_title("b) Exactitud de la CNN"); axs[1].set_xlabel("Época"); axs[1].set_ylabel("Exactitud")
axs[1].legend(frameon=False, loc="lower right"); axs[1].grid(color="#e7e7e7")
fig.tight_layout()
guardar(fig, "fig4_curvas")

# ---- Figura 5: integración con la ruta ----
mapas = np.load("data/mapas.npz")
fig, axs = plt.subplots(1, 3, figsize=(11, 5.2))
axs[0].imshow(np.array(ortho)[R0:R1, C0:C1], cmap="gray")
estilos = [("#257de0", "-"), ("#f47230", "-"), ("#ee7fac", "--")]
for r, (col, ls) in zip(integ["rutas"], estilos):
    c = np.array(r["celdas"]) - [R0, C0]
    axs[0].plot(c[:, 1], c[:, 0], color="#0b0b0b", lw=4.2, ls=ls)
    axs[0].plot(c[:, 1], c[:, 0], color=col, lw=2.4, ls=ls, label=r["ruta"])
b0 = np.array(integ["rutas"][0]["celdas"][0]) - [R0, C0]; b1 = np.array(integ["rutas"][0]["celdas"][-1]) - [R0, C0]
axs[0].plot(b0[1], b0[0], "s", ms=9, color="white", mec="black"); axs[0].text(b0[1] + 12, b0[0] - 10, "Base", color="white", fontsize=9, weight="bold")
axs[0].plot(b1[1], b1[0], "*", ms=14, color="white", mec="black"); axs[0].text(b1[1] - 10, b1[0] + 32, "B-4", color="white", fontsize=9, weight="bold", ha="right")
axs[0].set_title("a) Rutas sobre la ortofoto")
axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), fontsize=8, frameon=False)
for ax, M, t in [(axs[1], mapas["real"], "b) Peligro real (del DTM)"),
                 (axs[2], mapas["pred"], "c) Peligro predicho (solo imagen)")]:
    ax.imshow(np.array(ortho)[R0:R1, C0:C1], cmap="gray")
    Z = np.ma.masked_less(M[R0:R1, C0:C1], 0)
    ax.imshow(Z, cmap=cmap_estado, vmin=0, vmax=2, alpha=0.55, interpolation="nearest")
    ax.set_title(t)
    ax.legend(handles=leyenda_estado, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, fontsize=8, frameon=False)
for ax in axs:
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
fig.tight_layout()
guardar(fig, "fig5_integracion")

# ---- Figura 6: importancia de características (Random Forest) ----
imp = res["Random Forest"]["importancias"]
nombres = {"media": "Brillo medio", "desv": "Desviación de brillo", "p10": "Brillo p10", "p50": "Brillo mediano",
           "p90": "Brillo p90", "rango": "Rango de brillo", "grad_media": "Bordes (media)", "grad_desv": "Bordes (desv.)",
           "grad_p90": "Bordes (p90)", "laplaciano_desv": "Laplaciano", "dif_cuadrantes": "Contraste de sombras",
           **{f"hist_{i}": f"% píxeles brillo {i*32}–{i*32+31}" for i in range(8)},
           **{f"lbp_{i}": f"Patrón de textura LBP {i}" for i in range(10)},
           **{f"glcm_{a}_d{d}": f"GLCM {b} (dist. {d})" for a, b in [("contraste", "contraste"), ("homogeneidad", "homogeneidad"), ("energia", "energía"), ("correlacion", "correlación")] for d in (1, 2)}}
lab = [nombres.get(k, k.replace("_", " ")) for k in imp][::-1]
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.barh(lab, list(imp.values())[::-1], color="#257de0", height=0.6, zorder=3)
ax.set_xlabel("Importancia (reducción media de impureza)"); ax.grid(axis="x", color="#e7e7e7", zorder=0)
guardar(fig, "fig6_importancias")
print("figuras listas")
