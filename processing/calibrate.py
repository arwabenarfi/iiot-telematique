import numpy as np
from scipy.io import loadmat
from features import time_features, envelope_spectrum, peak_at, bpfo

RPM, WINDOW = 1797, 4000

def load(path):
    m = loadmat(path)
    return m[[k for k in m if k.endswith("DE_time")][0]].flatten()

def stats(path):
    x = load(path)
    rows = []
    for s in range(0, len(x) - WINDOW, WINDOW):
        w = x[s:s + WINDOW]
        f, a = envelope_spectrum(w)
        rows.append([time_features(w)["kurt"], peak_at(f, a, bpfo(RPM))])
    return np.array(rows)

sain, defaut = stats("data/97.mat"), stats("data/130.mat")
res = {}
for i, nom in enumerate(["kurt", "bpfo"]):
    mu, sd = sain[:, i].mean(), sain[:, i].std()
    haut, bas = mu + 3 * sd, mu + sd
    res[nom] = (float(haut), float(bas))
    print(f"{nom}: sain moyenne={mu:.4f} σ={sd:.4f} max={sain[:, i].max():.4f} | défaut min={defaut[:, i].min():.4f}")
    print(f"      seuil haut (μ+3σ)={haut:.4f}   seuil bas (μ+σ)={bas:.4f}")
print()
print("SEUILS =", {k: (round(h, 4), round(b, 4)) for k, (h, b) in res.items()})