import numpy as np
from scipy.io import savemat

fs, n, rpm = 12000, 120000, 1797
t = np.arange(n) / fs
fr = rpm / 60
f_bpfo = 3.585 * fr
rng = np.random.default_rng(0)

def base():
    return 0.1 * rng.standard_normal(n) + 0.05 * np.sin(2 * np.pi * fr * t)

healthy, fault = base(), base()

# Chocs périodiques à la BPFO, excitant une résonance à 3500 Hz
tt = np.arange(0, 0.02, 1 / fs)
imp = np.exp(-tt / 0.002) * np.sin(2 * np.pi * 3500 * tt)
for t0 in np.arange(0, n / fs, 1 / f_bpfo) + rng.normal(0, 0.0003, int(n / fs * f_bpfo) + 1)[:len(np.arange(0, n / fs, 1 / f_bpfo))]:
    i = int(t0 * fs)
    if 0 <= i and i + len(imp) < n:
        fault[i:i + len(imp)] += 1.0 * imp

savemat("data/97.mat", {"X097_DE_time": healthy.reshape(-1, 1)})
savemat("data/130.mat", {"X130_DE_time": fault.reshape(-1, 1)})
print("Fichiers synthétiques créés dans data/")