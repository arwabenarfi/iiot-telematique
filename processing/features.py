import numpy as np
from scipy.stats import kurtosis
from scipy.signal import butter, sosfiltfilt, hilbert

FS = 12000

def bpfo(rpm):
    return 3.585 * rpm / 60

def time_features(x):
    x = x - np.mean(x)
    rms = np.sqrt(np.mean(x**2))
    return {"rms": rms, "crest": np.max(np.abs(x)) / rms,
            "kurt": kurtosis(x, fisher=False)}

def fft_spectrum(x):
    x = x - np.mean(x)
    a = np.abs(np.fft.rfft(x * np.hanning(len(x)))) / len(x)
    return np.fft.rfftfreq(len(x), 1 / FS), a

def envelope_spectrum(x, band=(2000, 5000)):
    sos = butter(4, band, btype="bandpass", fs=FS, output="sos")
    env = np.abs(hilbert(sosfiltfilt(sos, x - np.mean(x))))
    env -= env.mean()
    a = np.abs(np.fft.rfft(env * np.hanning(len(env)))) / len(env)
    return np.fft.rfftfreq(len(env), 1 / FS), a

def peak_at(f, a, target, tol=3):
    m = (f > target - tol) & (f < target + tol)
    return float(a[m].max())