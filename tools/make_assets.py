"""Генерирует звуки (audio/*.wav) и пиксельные рамки интерфейса (ui/*.png).

Всё синтезируется кодом, без чужих файлов, поэтому лицензионных ограничений нет.
Запуск из корня проекта:  python tools/make_assets.py
"""
import math
import os
import random
import struct
import wave
import zlib

SR = 22050
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
random.seed(7)


# ---------- общие помощники ----------

def save_wav(name, s, peak=0.9):
    m = max(1e-9, max(abs(x) for x in s))
    k = peak / m
    path = os.path.join(ROOT, "audio", name + ".wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x * k)) * 32767)) for x in s))
    print("audio/" + name + ".wav", round(len(s) / SR, 2), "s")


def zeros(sec):
    return [0.0] * int(sec * SR)


def mix(dst, src, at=0.0, gain=1.0):
    o = int(at * SR)
    for i, x in enumerate(src):
        if o + i < len(dst):
            dst[o + i] += x * gain
    return dst


def noise(sec):
    return [random.uniform(-1, 1) for _ in range(int(sec * SR))]


class Biquad:
    def __init__(self):
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0
        self.set_bp(1000, 1)

    def _set(self, b0, b1, b2, a0, a1, a2):
        self.b0, self.b1, self.b2 = b0 / a0, b1 / a0, b2 / a0
        self.a1, self.a2 = a1 / a0, a2 / a0

    def set_bp(self, f, q):
        w = 2 * math.pi * min(f, SR * 0.45) / SR
        al = math.sin(w) / (2 * q)
        self._set(al, 0, -al, 1 + al, -2 * math.cos(w), 1 - al)

    def set_lp(self, f, q=0.707):
        w = 2 * math.pi * min(f, SR * 0.45) / SR
        al = math.sin(w) / (2 * q)
        c = math.cos(w)
        self._set((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + al, -2 * c, 1 - al)

    def tick(self, x):
        y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2 - self.a1 * self.y1 - self.a2 * self.y2
        self.x2, self.x1, self.y2, self.y1 = self.x1, x, self.y1, y
        return y


def bandpass(s, f_of_t, q):
    """f_of_t: число или функция от времени (сек)."""
    b = Biquad()
    out = []
    for i, x in enumerate(s):
        if i % 32 == 0:
            b.set_bp(f_of_t(i / SR) if callable(f_of_t) else f_of_t, q)
        out.append(b.tick(x))
    return out


def lowpass(s, f, q=0.707):
    b = Biquad()
    b.set_lp(f, q)
    return [b.tick(x) for x in s]


def env(s, fn):
    return [x * fn(i / SR) for i, x in enumerate(s)]


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


# ---------- музыка дня: милый чиптюн, 8 тактов, бесшовный цикл ----------

def day_music():
    bpm = 104
    e = 60 / bpm / 2  # восьмая
    total = 64 * e
    out = zeros(total)

    def note(start, length, freq, kind, gain):
        n = int(length * SR)
        ph = 0.0
        buf = []
        for i in range(n):
            t = i / SR
            vib = 1 + 0.004 * math.sin(2 * math.pi * 5.5 * t) * min(1, t / 0.15)
            ph = (ph + freq * vib / SR) % 1.0
            if kind == "pulse":
                v = 1.0 if ph < 0.25 else -1.0
            elif kind == "tri":
                v = 4 * abs(ph - 0.5) - 1
            else:  # bell
                v = math.sin(2 * math.pi * ph) + 0.3 * math.sin(4 * math.pi * ph)
            a = min(1, t / 0.008)
            if kind == "bell":
                a *= math.exp(-t * 5)
            else:
                a *= 0.75 + 0.25 * math.exp(-t * 8)
                a *= min(1, (length - t) / 0.03)
            buf.append(v * a)
        mix(out, lowpass(buf, 4500), start, gain)

    mel = [(0, 1, 76), (1, 1, 79), (2, 1, 81), (3, 1, 79), (4, 2, 76), (6, 2, 72),
           (8, 1, 69), (9, 1, 72), (10, 1, 76), (11, 1, 72), (12, 2, 74), (14, 2, 72),
           (16, 1, 77), (17, 1, 76), (18, 1, 74), (19, 1, 72), (20, 2, 69), (22, 1, 72), (23, 1, 74),
           (24, 1, 74), (25, 1, 76), (26, 1, 74), (27, 1, 71), (28, 4, 67)]
    mel2 = [(a + 32, b, c) for a, b, c in mel[:19]] + [(56, 1, 74), (57, 1, 71), (58, 1, 67), (59, 1, 71), (60, 4, 72)]
    for st, ln, n in mel + mel2:
        note(st * e, ln * e * 0.92, midi(n), "pulse", 0.22)

    chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    roots = [48, 45, 41, 43]
    for bar in range(8):
        c = chords[bar % 4]
        for k in range(8):  # колокольчики-арпеджио
            note((bar * 8 + k) * e, e * 1.8, midi(c[[0, 1, 2, 1][k % 4]] + 12), "bell", 0.10)
        for k in range(4):  # бас четвертями: тоника, квинта
            r = roots[bar % 4] + (7 if k % 2 else 0)
            note((bar * 8 + k * 2) * e, e * 1.7, midi(r), "tri", 0.30)
        for k in range(4):  # тихий «шейкер» на слабую долю
            mix(out, env(bandpass(noise(0.05), 7000, 1.5), lambda t: math.exp(-t * 80)), (bar * 8 + k * 2 + 1) * e, 0.05)
    save_wav("day_music", out, 0.8)


# ---------- ночь: тихий жуткий ветер, бесшовный цикл ----------

def night_wind():
    L = 24.0
    n = noise(L + 3)
    howl = bandpass(n, lambda t: 380 + 220 * math.sin(2 * math.pi * t / 7.3) + 120 * math.sin(2 * math.pi * t / 3.1), 3.0)
    whistle = bandpass(noise(L + 3), lambda t: 1050 + 250 * math.sin(2 * math.pi * t / 5.7 + 1), 18.0)
    rumble = lowpass(noise(L + 3), 140)
    out = []
    for i in range(len(n)):
        t = i / SR
        gust = 0.55 + 0.3 * math.sin(2 * math.pi * t / 9.1) + 0.15 * math.sin(2 * math.pi * t / 2.7 + 2)
        out.append(howl[i] * gust + whistle[i] * 0.5 * max(0, gust - 0.5) + rumble[i] * 2.5)
    # бесшовная склейка: последние 3 с плавно уходят в начало
    cut = int(L * SR)
    fade = len(out) - cut
    res = out[:cut]
    for i in range(fade):
        k = i / fade
        res[i] = res[i] * k + out[cut + i] * (1 - k)
    save_wav("night_wind", res, 0.7)


# ---------- «голос» в стиле пиксельных игр ----------

def blip(name, f, dur, duty, lp):
    buf = []
    ph = 0.0
    for i in range(int(dur * SR)):
        t = i / SR
        ph = (ph + f * (1 - 0.15 * t / dur) / SR) % 1
        v = 1.0 if ph < duty else -1.0
        buf.append(v * min(1, t / 0.003) * math.exp(-t * 30))
    save_wav(name, lowpass(buf, lp), 0.8)


# ---------- удары ----------

def thump(f0, f1, dur, decay):
    ph = 0.0
    buf = []
    for i in range(int(dur * SR)):
        t = i / SR
        f = f1 + (f0 - f1) * math.exp(-t * 25)
        ph += 2 * math.pi * f / SR
        buf.append(math.sin(ph) * math.exp(-t * decay))
    return buf


def knife():
    out = zeros(0.9)
    swish = env(bandpass(noise(0.22), lambda t: 1500 + 16000 * t, 2.5), lambda t: math.sin(math.pi * t / 0.22) ** 2)
    mix(out, swish, 0.0, 0.8)
    cut = env(bandpass(noise(0.18), 2600, 1.2), lambda t: math.exp(-t * 30))
    mix(out, cut, 0.2, 1.0)
    mix(out, thump(180, 90, 0.15, 30), 0.2, 0.5)
    ring = [0.25 * math.sin(2 * math.pi * 3300 * t / SR) * math.exp(-t / SR * 9) + 0.15 * math.sin(2 * math.pi * 4870 * t / SR) * math.exp(-t / SR * 12) for t in range(int(0.6 * SR))]
    mix(out, ring, 0.21, 0.35)
    save_wav("knife", out)


def glove():
    out = zeros(0.8)
    whoosh = env(bandpass(noise(0.16), lambda t: 350 + 3000 * t, 1.5), lambda t: math.sin(math.pi * t / 0.16) ** 2)
    mix(out, whoosh, 0.0, 0.5)
    mix(out, thump(130, 45, 0.5, 9), 0.15, 1.0)
    mix(out, env(lowpass(noise(0.1), 900), lambda t: math.exp(-t * 45)), 0.15, 1.2)
    mix(out, env(bandpass(noise(0.03), 1800, 1), lambda t: math.exp(-t * 150)), 0.15, 0.6)
    save_wav("glove", out)


def saw():
    L = 1.6
    n = bandpass(noise(L), lambda t: 2300 + 900 * math.sin(2 * math.pi * 3 * t), 1.4)
    out = []
    ph = 0.0
    for i, x in enumerate(n):
        t = i / SR
        stroke = math.sin(math.pi * ((t * 3) % 1)) ** 2  # три движения пилы в секунду
        teeth = 0.45 + 0.55 * (1 if (t * 95) % 1 < 0.35 else 0)
        ph = (ph + (120 + 30 * math.sin(2 * math.pi * 3 * t)) / SR) % 1
        out.append((x * teeth + 0.12 * (2 * ph - 1)) * stroke * min(1, (L - t) / 0.1))
    save_wav("saw", out)


def gun():
    out = zeros(1.4)
    mix(out, env(noise(0.006), lambda t: 1), 0.0, 0.4)
    mix(out, env(noise(0.25), lambda t: math.exp(-t * 35)), 0.0, 1.0)
    mix(out, thump(90, 38, 0.6, 7), 0.0, 1.0)
    tail = env(lowpass(noise(1.3), 600), lambda t: 0.25 * math.exp(-t * 3.5))
    mix(out, tail, 0.03, 1.0)
    save_wav("gun", [math.tanh(x * 1.6) for x in out])


# ---------- вскрики (синтез голоса формантами) ----------

def voice(dur, f0_of_t, formants, breath, jitter, amp_of_t, muffle=None):
    ph = 0.0
    src = []
    for i in range(int(dur * SR)):
        t = i / SR
        f = f0_of_t(t) * (1 + jitter * random.uniform(-1, 1)) * (1 + 0.02 * math.sin(2 * math.pi * 6 * t))
        ph = (ph + f / SR) % 1
        pulse = (1 - 2 * ph) * 0.7 + random.uniform(-1, 1) * breath
        src.append(pulse)
    out = [0.0] * len(src)
    for fc, q, g in formants:
        for i, y in enumerate(bandpass(src, fc, q)):
            out[i] += y * g
    if muffle:
        out = lowpass(out, muffle)
    return [x * amp_of_t(i / SR) for i, x in enumerate(out)]


def fade(dur, a=0.03, r=0.12):
    return lambda t: min(1, t / a) * max(0, min(1, (dur - t) / r))


VOWEL_A = [(850, 6, 1.0), (1300, 8, 0.6), (2700, 10, 0.25)]
VOWEL_U = [(420, 5, 1.0), (850, 7, 0.4), (2400, 10, 0.1)]
VOWEL_A_SCREAM = [(950, 5, 1.0), (1550, 6, 0.8), (3000, 8, 0.45)]


def cries():
    # нож: короткий женский вскрик «ай!» (резкий подъём тона, гласная «а» переходит в «й»)
    d = 0.45
    def f0(t):
        return 500 + 260 * min(1, t / 0.06) - 220 * max(0, t - 0.08)
    def amp(t):
        return min(1, t / 0.012) * max(0, min(1, (d - t) / 0.18))
    src = []
    ph = 0.0
    for i in range(int(d * SR)):
        t = i / SR
        f = f0(t) * (1 + 0.012 * random.uniform(-1, 1))
        ph = (ph + f / SR) % 1
        src.append((1 - 2 * ph) * 0.7 + random.uniform(-1, 1) * 0.12)
    k = lambda t: min(1, max(0, (t - 0.12) / 0.2))  # 0 = «а», 1 = «й»
    out = [0.0] * len(src)
    for fa, fi, q, g in [(950, 420, 6, 1.0), (1500, 2400, 8, 0.7), (2950, 3100, 10, 0.35)]:
        for i, y in enumerate(bandpass(src, lambda t, fa=fa, fi=fi: fa + (fi - fa) * k(t), q)):
            out[i] += y * g
    s = [math.tanh(1.8 * x * amp(i / SR)) for i, x in enumerate(out)]
    save_wav("knife_cry", s, 0.6)

    # перчатка: глухой прерывающийся стон
    d = 1.1
    gaps = [(0.28, 0.36), (0.62, 0.68)]
    def amp(t):
        if any(a <= t < b for a, b in gaps):
            return 0.08
        return fade(d, 0.04, 0.3)(t)
    s = voice(d, lambda t: 210 - 50 * t, VOWEL_U, 0.35, 0.02, amp, muffle=1300)
    save_wav("glove_cry", s, 0.6)

    # пила: страшный протяжный крик
    d = 1.5
    s = voice(d, lambda t: 560 + 260 * math.sin(math.pi * min(1, t / 0.9) / 2) - 120 * max(0, t - 1.0),
              VOWEL_A_SCREAM, 0.45, 0.04, fade(d, 0.05, 0.35))
    save_wav("saw_cry", [math.tanh(x * 2.5) for x in s], 0.85)

    # пистолет: резкий крик, который обрывается
    d = 0.38
    s = voice(d, lambda t: 680 + 300 * t, VOWEL_A_SCREAM, 0.4, 0.04, lambda t: min(1, t / 0.02))
    save_wav("gun_cry", [math.tanh(x * 2.5) for x in s] + zeros(0.3), 0.85)


# ---------- сбои и финал ----------

def glitch_sfx():
    out = []
    for _ in range(9):
        seg = int(random.uniform(0.015, 0.045) * SR)
        f = random.choice([180, 420, 900, 1600, 2500])
        crush = random.choice([4, 8, 16])
        for i in range(seg):
            v = 1.0 if (i * f / SR) % 1 < 0.5 else -1.0
            v = v * 0.6 + random.uniform(-1, 1) * 0.4
            out.append(round(v * crush) / crush)
    save_wav("glitch", out, 0.6)


def freeze_sfx():
    # «зависшее видео»: один кусочек звука повторяется по кругу с цифровым треском
    grain = []
    ph = 0.0
    for i in range(int(0.06 * SR)):
        ph = (ph + 230 / SR) % 1
        grain.append((1 if ph < 0.4 else -1) * 0.5 + 0.3 * math.sin(2 * math.pi * 1250 * i / SR) + random.uniform(-0.2, 0.2))
    out = []
    while len(out) < int(1.9 * SR):
        out += grain
    out = [round(x * 6) / 6 for x in out]
    save_wav("freeze", out, 0.5)


def crt_off():
    out = zeros(1.0)
    ph = 0.0
    zap = []
    for i in range(int(0.5 * SR)):
        t = i / SR
        ph += 2 * math.pi * (3500 * math.exp(-t * 9) + 60) / SR
        zap.append(math.sin(ph) * math.exp(-t * 6))
    mix(out, zap, 0.0, 0.7)
    mix(out, thump(90, 30, 0.4, 10), 0.0, 0.8)
    mix(out, env(noise(0.08), lambda t: math.exp(-t * 60)), 0.0, 0.5)
    save_wav("crt_off", out, 0.8)


def final_scream():  # больше не вызывается: финальный крик теперь из audio/source/final_scream.mp3
    d = 2.2
    a = voice(d, lambda t: 300 + 60 * math.sin(2 * math.pi * 3 * t), VOWEL_A_SCREAM, 0.5, 0.06, fade(d, 0.05, 0.2))
    b = voice(d, lambda t: 720 + 180 * math.sin(math.pi * t / d), VOWEL_A_SCREAM, 0.5, 0.05, fade(d, 0.05, 0.2))
    save_wav("final_scream", [math.tanh(3 * (x + y)) for x, y in zip(a, b)], 0.9)


def voice_distort():
    buf = []
    ph = 0.0
    for i in range(int(0.08 * SR)):
        t = i / SR
        ph = (ph + 95 / SR) % 1
        v = (2 * ph - 1) * math.sin(2 * math.pi * 37 * t) + random.uniform(-0.3, 0.3)
        buf.append(math.tanh(3 * v) * min(1, t / 0.003) * math.exp(-t * 18))
    save_wav("voice_distort", buf, 0.8)


# ---------- пиксельные рамки (PNG без сторонних библиотек) ----------

def save_png(name, rows, scale=4, folder="ui"):
    h, w = len(rows), len(rows[0])
    raw = b""
    for y in range(h * scale):
        raw += b"\x00" + b"".join(bytes(rows[y // scale][x // scale]) for x in range(w * scale))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path = os.path.join(ROOT, folder, name + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print(folder + "/" + name + ".png")


def save_png_to(folder, name, rows, scale):
    save_png(name, rows, scale, folder)


def hexc(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def frame(name, outline, light, fill, shadow):
    D, L, P, S, T = hexc(outline), hexc(light), hexc(fill), hexc(shadow), (0, 0, 0, 0)
    rows = [[T, D, D, D, D, D, D, T],
            [D, L, L, L, L, L, L, D]]
    rows += [[D, L, P, P, P, P, S, D] for _ in range(4)]
    rows += [[D, S, S, S, S, S, S, D],
             [T, D, D, D, D, D, D, T]]
    save_png(name, rows)


if __name__ == "__main__":
    frame("panel", "5a2a3c", "ffe6ee", "f9c8d6", "eaa3ba")
    frame("btn_normal", "8a4a62", "fff4f8", "ffdce7", "f0abc1")
    frame("btn_hover", "8a4a62", "fff4f8", "ffc4d6", "eb97b1")
    frame("btn_pressed", "8a4a62", "eb97b1", "f5adc3", "fff0f5")
    frame("btn_disabled", "b9a1aa", "f4e8ec", "ead8de", "dcc6cd")
    blip("voice_nora", 560, 0.06, 0.5, 3000)
    blip("voice_system", 190, 0.07, 0.3, 2200)
    knife(); glove(); saw(); gun()
    # cries()  # крики теперь настоящие: их вырезает tools/cut_screams.py из audio/source/screams.mp3
    glitch_sfx(); freeze_sfx(); crt_off(); voice_distort()
    import drawings
    drawings.main(save_png_to)
    day_music()
    night_wind()
