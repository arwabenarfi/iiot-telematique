from scipy.io import loadmat

for f in ("97.mat", "130.mat"):
    m = loadmat("data/" + f)
    key = [k for k in m if k.endswith("DE_time")][0]
    n = len(m[key])
    print(f, "| échantillons :", n,
          "| durée si 12 kHz : %.1f s" % (n / 12000),
          "| durée si 48 kHz : %.1f s" % (n / 48000))