"""Red neuronal convolucional implementada desde cero con NumPy.

[JUSTIFICA] Programa 3: RED NEURONAL CONVOLUCIONAL. No usa TensorFlow ni PyTorch:
aquí está programado cada paso (convolución, ReLU, max pooling, capa densa,
softmax, retropropagación y optimizador Adam). Se verificó con gradientes
numéricos antes de entrenar. Resultado: 59.5 % de exactitud, el mejor de los tres.

Arquitectura por defecto (entrada 32x32x1):
  Conv 3x3, 32 filtros + ReLU + MaxPool 2x2   -> 16x16x32
  Conv 3x3, 64 filtros + ReLU + MaxPool 2x2   ->  8x8x64
  Conv 3x3, 64 filtros + ReLU + MaxPool 2x2   ->  4x4x64
  Aplanar (1024) -> Densa 128 + ReLU + Dropout 0.25 -> Densa 3 + Softmax
Optimizador Adam, pérdida de entropía cruzada.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

F32 = np.float32


# [JUSTIFICA] CONVOLUCIÓN. im2col acomoda cada ventana de 3x3 de la imagen como una fila,
# así la convolución de todos los filtros se calcula con UNA multiplicación de matrices.
def im2col(x):                          # x: (N,H,W,C) -> (N*H*W, 9C), relleno 1
    N, H, W, C = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
    v = sliding_window_view(xp, (3, 3), axis=(1, 2))          # (N,H,W,C,3,3)
    return np.ascontiguousarray(v.transpose(0, 1, 2, 4, 5, 3)).reshape(N * H * W, 9 * C)


# Inverso de im2col: regresa el gradiente a la forma de la imagen (retropropagación).
def col2im(dcols, shape):
    N, H, W, C = shape
    d = dcols.reshape(N, H, W, 3, 3, C)
    dxp = np.zeros((N, H + 2, W + 2, C), F32)
    for i in range(3):
        for j in range(3):
            dxp[:, i:i + H, j:j + W, :] += d[:, :, :, i, j, :]
    return dxp[:, 1:-1, 1:-1, :]


class CNN:
    """convs: filtros por capa convolucional; cada capa va seguida de ReLU y MaxPool 2x2."""

    def __init__(self, convs=(32, 64, 64), densa=128, drop=0.25, size=32, seed=7):
        r = np.random.default_rng(seed)
        he = lambda fan_in, shape: (r.standard_normal(shape) * np.sqrt(2 / fan_in)).astype(F32)
        self.convs, self.drop, self.size = convs, drop, size
        self.p, cin = {}, 1
        for i, f in enumerate(convs, 1):
            self.p[f"W{i}"] = he(9 * cin, (9 * cin, f)); self.p[f"b{i}"] = np.zeros(f, F32); cin = f
        lado = size // 2 ** len(convs)
        n = len(convs)
        self.p[f"W{n+1}"] = he(lado * lado * cin, (lado * lado * cin, densa)); self.p[f"b{n+1}"] = np.zeros(densa, F32)
        self.p[f"W{n+2}"] = he(densa, (densa, 3)); self.p[f"b{n+2}"] = np.zeros(3, F32)
        self.m = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.t, self.rng = 0, r

    def n_parametros(self):
        return int(sum(v.size for v in self.p.values()))

    @staticmethod
    # [JUSTIFICA] MAX POOLING 2x2: se queda con el valor máximo de cada bloque;
    # reduce el tamaño a la mitad y hace a la red tolerante a pequeños desplazamientos.
    def pool_f(x):
        N, H, W, C = x.shape
        r = x.reshape(N, H // 2, 2, W // 2, 2, C)
        out = r.max(axis=(2, 4))
        return out, (r == out[:, :, None, :, None, :])

    @staticmethod
    def pool_b(d, mask):
        N, h, _, w, _, C = mask.shape
        return (mask * d[:, :, None, :, None, :]).reshape(N, h * 2, w * 2, C)

    # [JUSTIFICA] PASO HACIA ADELANTE: conv -> ReLU -> pool (x3) -> densa -> dropout -> salida.
    def forward(self, x, train=False):
        p, n = self.p, len(self.convs)
        c = {"capas": []}
        h = x
        for i in range(1, n + 1):
            N, H, W, _ = h.shape
            col = im2col(h)
            z = (col @ p[f"W{i}"] + p[f"b{i}"]).reshape(N, H, W, -1)   # convolución con los filtros aprendidos
            a = np.maximum(z, 0)                                       # activación ReLU
            out, mask = self.pool_f(a)                                 # reducción 2x2
            c["capas"].append((col, h.shape, z > 0, mask))
            h = out
        c["f"] = h.reshape(h.shape[0], -1)
        z = c["f"] @ p[f"W{n+1}"] + p[f"b{n+1}"]
        a = np.maximum(z, 0); c["r"] = z > 0
        if train and self.drop:
            c["dmask"] = (self.rng.random(a.shape) > self.drop).astype(F32) / (1 - self.drop)
            a = a * c["dmask"]
        c["a"], c["hshape"] = a, h.shape
        return a @ p[f"W{n+2}"] + p[f"b{n+2}"], c

    # [JUSTIFICA] RETROPROPAGACIÓN: entropía cruzada + regla de la cadena capa por capa,
    # de la salida hacia la entrada, para obtener el gradiente de cada filtro y peso.
    def backward(self, logits, y, c, wd=1e-4):
        p, g, n = self.p, {}, len(self.convs)
        N = len(y)
        e = np.exp(logits - logits.max(1, keepdims=True))
        prob = e / e.sum(1, keepdims=True)
        loss = float(-np.log(prob[np.arange(N), y] + 1e-9).mean())
        d = prob; d[np.arange(N), y] -= 1; d /= N
        g[f"W{n+2}"] = c["a"].T @ d; g[f"b{n+2}"] = d.sum(0)
        d = d @ p[f"W{n+2}"].T
        if "dmask" in c:
            d = d * c["dmask"]
        d = d * c["r"]
        g[f"W{n+1}"] = c["f"].T @ d; g[f"b{n+1}"] = d.sum(0)
        d = (d @ p[f"W{n+1}"].T).reshape(c["hshape"])
        for i in range(n, 0, -1):
            col, shape_in, relu, mask = c["capas"][i - 1]
            d = self.pool_b(d, mask) * relu
            d = d.reshape(-1, d.shape[-1])
            g[f"W{i}"] = col.T @ d; g[f"b{i}"] = d.sum(0)
            if i > 1:
                d = col2im(d @ p[f"W{i}"].T, shape_in)
        for k in p:
            if k[0] == "W":
                g[k] += wd * p[k]
        return loss, g

    # [JUSTIFICA] OPTIMIZADOR ADAM: actualiza cada peso con promedios móviles del gradiente.
    def adam(self, g, lr, b1=0.9, b2=0.999, eps=1e-8):
        self.t += 1
        for k in self.p:
            self.m[k] = b1 * self.m[k] + (1 - b1) * g[k]
            self.v[k] = b2 * self.v[k] + (1 - b2) * g[k] ** 2
            mh = self.m[k] / (1 - b1 ** self.t)
            vh = self.v[k] / (1 - b2 ** self.t)
            self.p[k] -= (lr * mh / (np.sqrt(vh) + eps)).astype(F32)

    def predict_proba(self, x, bs=512):
        out = []
        for i in range(0, len(x), bs):
            lg, _ = self.forward(x[i:i + bs])
            e = np.exp(lg - lg.max(1, keepdims=True))
            out.append(e / e.sum(1, keepdims=True))
        return np.concatenate(out)

    def save(self, ruta, **extra):
        np.savez(ruta, **self.p, **extra)

    def load(self, ruta):
        d = np.load(ruta)
        for k in self.p:
            self.p[k] = d[k]
        return d
