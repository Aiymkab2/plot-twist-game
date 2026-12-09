"""Вырезает крики Норы из записи audio/source/screams.mp3 в audio/*_cry.wav.

Нужна библиотека miniaudio (pip install miniaudio). Запуск из корня проекта:
    python tools/cut_screams.py audio/source/screams.mp3 audio
Чтобы взять другой кусок, поменяй секунды в списке cuts.
"""
import miniaudio, sys, array, wave, struct
src, outdir = sys.argv[1], sys.argv[2]
SR = 44100
d = miniaudio.decode_file(src, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=SR)
s = array.array('h', d.samples)
# (имя, начало, конец, плавное начало, плавный конец) в секундах
cuts = [
    ("knife_cry", 3.45, 4.05, 0.02, 0.15),   # короткий крик
    ("glove_cry", 5.10, 5.85, 0.02, 0.20),   # короткий крик
    ("saw_cry",   0.05, 1.55, 0.02, 0.30),   # длинный крик в начале файла
    ("gun_cry",   9.85, 10.45, 0.01, 0.04),  # начало самого громкого крика, резко обрывается
]
for name, a, b, fi, fo in cuts:
    seg = [x / 32768 for x in s[int(a*SR):int(b*SR)]]
    n = len(seg)
    for i in range(n):
        t = i / SR
        g = min(1, t / fi) * min(1, (n / SR - t) / fo)
        seg[i] *= g
    k = 0.85 / max(1e-9, max(abs(x) for x in seg))   # одинаковая громкость у всех
    with wave.open(f"{outdir}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x*k))*32767)) for x in seg))
    print(name, round(n/SR, 2), "s")
