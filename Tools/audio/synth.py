"""Every sound of the game is synthesised here, nothing is sampled or downloaded.
    synth.py sfx            -> SourceArt/Audio/sfx_*.wav
    synth.py music [ids]    -> SourceArt/Audio/bgm_*.wav from Tools/audio/score.json (composed by Gemini)
Music loops are seamless: whatever rings past the last bar is folded back into the first bars."""
import json
import os
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "SourceArt", "Audio"))
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12.0)


def T(sec):
    return np.arange(int(sec * SR)) / SR


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


def env(n, a, r, curve=1.0):
    """Attack / release envelope over n samples."""
    e = np.ones(n)
    a, r = max(1, min(n, int(a * SR))), max(1, min(n, int(r * SR)))
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** (2 * curve)
    return e


def edge(x, ms=3):
    """No clicks: a few milliseconds of fade on both ends."""
    k = min(len(x) // 2, int(SR * ms / 1000))
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    return x


def rng(seed):
    return np.random.default_rng(seed)


# ---------------------------------------------------------------- instruments: f(midi, seconds held, velocity, seed) -> mono
def pad(m, d, v, s):
    n, f, r = int((d + 2.2) * SR), hz(m), rng(s)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for det in (-0.0035, 0.0, 0.0031):
        ph = r.uniform(0, 6.28)
        drift = 1 + 0.0009 * np.sin(2 * np.pi * r.uniform(0.07, 0.16) * t + ph)
        base = 2 * np.pi * f * (1 + det) * np.cumsum(drift) / SR + ph
        for h, a in ((1, 1.0), (2, 0.34), (3, 0.16), (4, 0.06), (5, 0.03)):
            x += a * np.sin(h * base)
    x *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t + r.uniform(0, 6.28))
    return filt(x, "low", min(2600, 700 + 6 * f * v), 2) * env(n, min(1.6, 0.35 * d + 0.3), 2.4) * v * 0.16


def pluck(m, d, v, s):
    """Karplus-Strong string, bright attack, long natural decay."""
    f = hz(m)
    n = int(min(5.0, d + 2.6) * SR)
    p = SR / f
    N = int(p)
    r = rng(s)
    b = filt(r.uniform(-1, 1, N + 64), "low", min(9000, 1800 + 7000 * v))[64:64 + N]
    b -= b.mean()
    out = np.zeros(n + N + 2)
    out[:N] = b
    damp = 0.9965 if m < 72 else 0.9945
    frac = p - N
    for i in range(N, len(out), N):         # block-wise: every period is the averaged previous one
        prev = out[i - N:i]
        nxt = np.empty_like(prev)
        nxt[0] = prev[0] * 0.5 + (out[i - N - 1] if i > N else 0) * 0.5
        nxt[1:] = 0.5 * (prev[1:] + prev[:-1])
        k = min(N, len(out) - i)
        out[i:i + k] = damp * nxt[:k]
    # the averaging adds half a sample; resample to the exact pitch
    want, have = f, SR / (N + 0.5)
    idx = np.arange(n) * want / have
    idx = idx[idx < len(out) - 1]
    x = np.interp(idx, np.arange(len(out)), out)
    x = np.pad(x, (0, n - len(x)))
    bend = np.exp(-T(n / SR)[:n] * 40) * 0.12
    x = x * (1 + bend)
    return edge(filt(x, "high", 70) * env(n, 0.001, 0.8) * v * 0.55)


def piano(m, d, v, s):
    f, n = hz(m), int(min(7.0, d + 3.0) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for h in range(1, 9):
        fh = f * h * np.sqrt(1 + 0.0004 * h * h)
        if fh > 9000:
            break
        a = (0.62 ** (h - 1)) * (0.5 + 0.5 * v)
        x += a * np.exp(-t * (0.55 + 0.34 * h) * (1 + (m - 60) * 0.02)) * (np.sin(2 * np.pi * fh * t) + 0.4 * np.sin(2 * np.pi * fh * 1.0009 * t + 0.7))
    felt = filt(rng(s).normal(0, 1, n), "low", 420) * np.exp(-t * 60) * 0.3
    rel = np.where(t < d + 0.25, 1.0, np.exp(-(t - d - 0.25) * 3.2))
    return edge(filt((x + felt) * rel, "low", 3200) * env(n, 0.004, 0.6) * v * 0.26)


def flute(m, d, v, s):
    n, f, r = int((d + 0.5) * SR), hz(m), rng(s)
    t = np.arange(n) / SR
    vib = 1 + 0.0045 * np.sin(2 * np.pi * 4.6 * t + r.uniform(0, 6)) * np.clip((t - 0.35) * 2, 0, 1)
    scoop = 1 - 0.018 * np.exp(-t * 14)
    ph = 2 * np.pi * f * np.cumsum(vib * scoop) / SR
    x = np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.09 * np.sin(3 * ph)
    air = filt(r.normal(0, 1, n), "band", [min(f * 0.9, 9000), min(f * 2.6, 15000)]) * 0.17
    swell = 0.75 + 0.25 * np.sin(np.pi * np.clip(t / max(d, 0.1), 0, 1))
    return (x + air) * swell * env(n, 0.09, 0.45) * v * 0.22


def bell(m, d, v, s):
    f, n = hz(m), int(min(7.0, d + 4.0) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, a, dec in ((1, 1.0, 0.9), (2.0, 0.35, 1.5), (2.76, 0.3, 2.2), (5.40, 0.14, 4.5), (8.93, 0.05, 8)):
        if f * k < 12000:
            x += a * np.exp(-t * dec) * np.sin(2 * np.pi * f * k * t)
    return edge(x * env(n, 0.002, 1.2) * v * 0.2)


def gong(m, d, v, s):
    f, n = hz(m), int(9.0 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, a, dec, late in ((0.5, 0.7, 0.32, 0.0), (1, 1.0, 0.38, 0.0), (1.19, 0.5, 0.55, 0.02), (1.56, 0.4, 0.7, 0.03), (2.0, 0.45, 0.8, 0.04), (2.66, 0.3, 1.2, 0.05), (3.76, 0.14, 2.0, 0.05), (4.9, 0.07, 3.0, 0.05)):
        x += a * np.exp(-t * dec) * (1 - np.exp(-t / (late + 0.004))) * np.sin(2 * np.pi * f * k * t + k) * (1 + 0.12 * np.sin(2 * np.pi * (0.7 + 0.2 * k) * t))
    return edge(filt(x, "low", 2400) * env(n, 0.006, 3.0) * v * 0.3)


def bass(m, d, v, s):
    n = int((d + 0.7) * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return filt(x, "low", 520) * env(n, 0.05, 0.6) * (0.7 + 0.3 * np.exp(-t * 1.5)) * v * 0.34


def wood(m, d, v, s):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.sin(2 * np.pi * f * t * (1 + 0.05 * np.exp(-t * 90))) * np.exp(-t * 26) + 0.4 * np.sin(2 * np.pi * f * 2.41 * t) * np.exp(-t * 48)
    x += 0.25 * filt(rng(s).normal(0, 1, n), "band", [900, 4200]) * np.exp(-t * 160)
    return edge(x * env(n, 0.001, 0.1) * v * 0.4)


INST = dict(pad=pad, pluck=pluck, piano=piano, flute=flute, bell=bell, gong=gong, bass=bass, wood=wood)


# ---------------------------------------------------------------- space
def room_ir(sec=3.2, seed=5, dark=3800):
    n = int(sec * SR)
    t = np.arange(n) / SR
    ch = []
    for k in range(2):
        x = rng(seed + k).normal(0, 1, n) * np.exp(-t * 6.0 / sec)
        x = filt(filt(x, "low", dark), "high", 180)
        x[:int(0.018 * SR)] *= np.linspace(0, 1, int(0.018 * SR))
        ch.append(x / np.sqrt(np.sum(x ** 2)))
    return ch


IR = None


def wet(st, amount, sec=3.2):
    global IR
    if IR is None or IR[0] != sec:
        IR = (sec, room_ir(sec))
    n = st.shape[1]
    out = np.zeros((2, n + int(sec * SR)))
    out[:, :n] = st * (1 - 0.35 * amount)
    for c in range(2):
        tail = fftconvolve(st[c], IR[1][c])[:out.shape[1]]
        out[c, :len(tail)] += tail * amount * 0.9
    return out


def ambience(kind, n, seed):
    """Endless texture whose end meets its beginning (built from periodic noise)."""
    r = rng(seed)

    def noise(lo, hi, tilt=0.0):
        F = np.fft.rfftfreq(n, 1 / SR)
        mag = np.where((F > lo) & (F < hi), np.maximum(F, 1.0) ** tilt, 0.0)
        x = np.fft.irfft(mag * np.exp(1j * r.uniform(0, 2 * np.pi, len(F))), n)
        return x / (np.std(x) + 1e-9)

    def slow(cycles, depth):
        t = np.arange(n) / n
        x = sum(np.sin(2 * np.pi * (c * t + r.uniform())) for c in cycles) / len(cycles)
        return 1 - depth + depth * (0.5 + 0.5 * x)
    out = np.zeros((2, n))
    for c in range(2):
        if kind == "wind":
            out[c] = noise(90, 900, -0.6) * slow((3, 5, 8), 0.75) + 0.25 * noise(900, 2600, -0.7) * slow((4, 7, 11), 0.9)
        elif kind == "water":
            out[c] = 0.7 * noise(180, 1500, -0.5) * slow((9, 14, 23), 0.45) + 0.35 * noise(1500, 5200, -0.6) * slow((31, 47, 58), 0.7)
        elif kind == "rain":
            out[c] = 0.55 * noise(900, 9000, -0.45) * slow((3, 5), 0.25)
            drops = np.zeros(n)
            for _ in range(int(n / SR * 9)):
                i, f, a = r.integers(0, n), r.uniform(1400, 4200), r.uniform(0.2, 1.0) ** 2
                k = int(0.05 * SR)
                t = np.arange(k) / SR
                seg = a * np.sin(2 * np.pi * f * t * (1 + 2.2 * t)) * np.exp(-t * 95)
                drops[(i + np.arange(k)) % n] += seg
            out[c] += 2.2 * drops
    return out * 0.05


def save(name, st, peak_db=-3.0, rms_db=None):
    st = np.atleast_2d(st)
    if rms_db is not None:
        st = st * (10 ** (rms_db / 20) / (np.sqrt(np.mean(st ** 2)) + 1e-9))
        st = np.tanh(st * 1.05) / 1.05 if np.max(np.abs(st)) > 0.7 else st
    top = 10 ** (peak_db / 20)
    m = np.max(np.abs(st))
    if rms_db is None or m > top:
        st = st * top / m
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(st.shape[0])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st.T, -1, 1) * 32767).astype("<i2").tobytes())
    return st


# ---------------------------------------------------------------- music
def render(tr):
    beat = 60.0 / tr["bpm"]
    n = int(round(tr["bars"] * 4 * beat * SR))
    tail = int(12 * SR)
    dry = np.zeros((2, n + tail))
    for li, l in enumerate(tr["layers"]):
        f = INST[l["inst"]]
        pan = (float(l.get("pan", 0)) + 1) * np.pi / 4
        gl, gr = np.cos(pan) * 1.414, np.sin(pan) * 1.414
        for k, (b, d, m, v) in enumerate(l["notes"]):
            hum = rng(li * 7919 + k).normal(0, 0.006)
            x = f(m, d * beat, float(v), li * 1000 + k) * float(l["vol"])
            i = max(0, int((b * beat + hum) * SR))
            x = x[:dry.shape[1] - i]
            dry[0, i:i + len(x)] += x * gl
            dry[1, i:i + len(x)] += x * gr
    full = wet(dry, float(tr.get("reverb", 0.4)))
    loop = full[:, :n].copy()
    rest = full[:, n:]
    for i in range(0, rest.shape[1], n):        # the tail continues over the beginning
        seg = rest[:, i:i + n]
        loop[:, :seg.shape[1]] += seg
    loop /= np.sqrt(np.mean(loop ** 2)) + 1e-9
    am = tr.get("ambience", {})
    if am.get("type", "none") != "none":
        a = ambience(am["type"], n, 77)
        loop += a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * float(am.get("vol", 0.2)) * 0.6
    return loop


# ---------------------------------------------------------------- effects
def mix(*parts):
    """[(start seconds, mono array, gain)] -> mono"""
    n = max(int(s * SR) + len(x) for s, x, _g in parts)
    out = np.zeros(n)
    for s, x, g in parts:
        i = int(s * SR)
        out[i:i + len(x)] += x * g
    return out


def burst(sec, lo, hi, dec, seed, attack=0.002):
    t = T(sec)
    return filt(rng(seed).normal(0, 1, len(t)), "band", [lo, hi]) * np.exp(-t * dec) * np.clip(t / attack, 0, 1)


def tone(f0, f1, sec, dec, h2=0.2):
    t = T(sec)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + h2 * np.sin(2 * ph)) * np.exp(-t * dec) * np.clip(t / 0.003, 0, 1)


def effects():
    P = lambda m, v=0.8, d=0.3: pluck(m, d, v, m)
    B = lambda m, v=0.7, d=0.4: bell(m, d, v, m)
    S = {
        "step": (mix((0, burst(0.09, 180, 900, 70, 1), 0.5), (0.012, burst(0.07, 900, 2600, 95, 2), 0.13)), 0.1, -21),
        "pick": (mix((0, burst(0.16, 1800, 6500, 34, 3, 0.02), 0.16), (0.03, B(81, 0.5), 0.55), (0.03, P(69, 0.6), 0.5)), 0.25, -9),
        "combine": (mix((0, P(64), 0.7), (0.09, P(69), 0.7), (0.19, B(76), 0.8), (0.19, B(81, 0.45), 0.5)), 0.4, -7),
        "split": (mix((0, burst(0.13, 2200, 8000, 42, 4), 0.22), (0.02, P(76, 0.7), 0.6), (0.11, P(71, 0.7), 0.6)), 0.3, -9),
        "fail": (mix((0, wood(55, 0, 0.8, 5), 0.9), (0.13, wood(50, 0, 0.8, 6), 0.9), (0, tone(150, 120, 0.3, 14), 0.25)), 0.15, -11),
        "fill": (mix((0, burst(0.3, 500, 3200, 13, 7, 0.05), 0.12), (0.1, bell(69, 1.4, 0.8, 8), 0.9), (0.1, piano(57, 1.2, 0.7, 9), 0.8), (0.24, bell(76, 1.2, 0.5, 10), 0.6)), 0.5, -6),
        "push": (mix((0, burst(0.26, 90, 620, 11, 11, 0.03), 0.75), (0.02, burst(0.2, 600, 1900, 17, 12, 0.04), 0.13), (0.2, tone(95, 70, 0.12, 32), 0.35)), 0.12, -11),
        "splash": (mix((0, tone(210, 80, 0.3, 12), 0.6), (0.02, burst(0.6, 500, 5200, 7.5, 13, 0.015), 0.42), (0.28, tone(620, 940, 0.09, 40), 0.16), (0.42, tone(760, 1180, 0.08, 44), 0.12), (0.57, tone(560, 880, 0.08, 44), 0.09)), 0.3, -8),
        "hurt": (mix((0, tone(170, 48, 0.8, 5.5, 0.45), 0.95), (0, burst(0.32, 120, 1500, 14, 14), 0.42), (0.05, gong(38, 0, 0.7, 15)[:int(1.6 * SR)] * env(int(1.6 * SR), 0.001, 1.2), 0.5)), 0.3, -6),
        "wake": (mix((0, pad(50, 0.9, 0.8, 16), 0.9), (0, pad(57, 0.9, 0.7, 17), 0.8), (0.5, bell(74, 1, 0.45, 18), 0.6)), 0.6, -10),
        "save": (mix((0, gong(45, 0, 0.65, 19)[:int(3.4 * SR)] * env(int(3.4 * SR), 0.001, 2.4), 0.8), (0.06, bell(69, 1.5, 0.45, 20), 0.6), (0.3, bell(76, 1.5, 0.4, 21), 0.5)), 0.55, -8),
        "page": (mix((0, burst(0.12, 1500, 7000, 40, 22, 0.02), 0.2), (0.015, wood(79, 0, 0.35, 23), 0.35)), 0.1, -17),
        "click": (mix((0, wood(72, 0, 0.6, 24), 0.7), (0, burst(0.04, 2500, 7000, 150, 25), 0.1)), 0.08, -14),
        "repel": (mix((0, burst(0.7, 300, 3800, 6, 26, 0.08), 0.35), (0.04, B(83, 0.6, 1.0), 0.5), (0.14, B(76, 0.6, 1.0), 0.5), (0.24, B(71, 0.6, 1.0), 0.5)), 0.5, -9),
        "ready": (mix((0, B(76, 0.5, 1.2), 0.7), (0.22, B(79, 0.45, 1.2), 0.6)), 0.5, -14),
        "clear": (mix(*[(0.17 * i, P(m, 0.8, 1.2), 0.6) for i, m in enumerate((57, 64, 69, 71, 76))], (0.85, B(81, 0.7, 2.0), 0.8), (0.85, pad(57, 2.2, 0.8, 27), 0.9), (0.85, pad(64, 2.2, 0.7, 28), 0.8), (0.85, pad(69, 2.2, 0.6, 29), 0.7)), 0.6, -6),
    }
    for name, (x, rv, db) in S.items():
        st = wet(np.stack([x, x]), rv, 1.6)
        live = np.nonzero(np.max(np.abs(st), axis=0) > np.max(np.abs(st)) * 0.0018)[0]
        st = st[:, :live[-1] + 1]
        k = min(st.shape[1], int(0.12 * SR))
        st[:, -k:] *= np.linspace(1, 0, k) ** 2
        save("sfx_" + name, st, peak_db=db)
        print("%-8s %.2f s  peak %.0f dB" % (name, st.shape[1] / SR, db))


if __name__ == "__main__":
    if sys.argv[1] == "sfx":
        effects()
    else:
        score = json.load(open(os.path.join(HERE, "score.json"), encoding="utf-8"))
        for tr in score["tracks"]:
            if len(sys.argv) > 2 and tr["id"] not in sys.argv[2:]:
                continue
            st = save("bgm_" + tr["id"], render(tr), peak_db=-2.0, rms_db=-21.0)
            seam = float(np.max(np.abs(st[:, 0] - st[:, -1])))
            q = [round(float(20 * np.log10(np.sqrt(np.mean(p ** 2)) + 1e-9)), 1) for p in np.array_split(st, 8, axis=1)]
            print("%-6s %.1f s | peak %.1f dB | seam jump %.4f | loudness by eighth %s" % (tr["id"], st.shape[1] / SR, 20 * np.log10(np.max(np.abs(st))), seam, q))
