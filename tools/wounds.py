"""Слои ран поверх спрайтов Норы blank/sad (art/nora/wounds/*.png, 1024×1024, прозрачные).

Каждый удар добавляет следующий слой своего предмета, поэтому раны появляются в том же порядке,
в каком игрок выбирал предметы. Координаты подобраны под позу blank.png и sad.png (она у них одинаковая).
Запуск из корня проекта:  python tools/wounds.py
"""
import math
import os
import random
import struct
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = 1024
B = 6  # размер «пикселя» пиксель-арта

BLOOD_D, BLOOD, BLOOD_L = (92, 10, 16, 255), (140, 22, 30, 255), (190, 50, 58, 230)
STAIN = (130, 20, 28, 150)
BR_C, BR, BR_E = (60, 34, 80, 175), (92, 58, 112, 140), (140, 130, 70, 70)
HOLE = (40, 6, 10, 255)


class Layer:
    def __init__(self, seed):
        random.seed(seed)
        self.px = bytearray(N * N * 4)

    def block(self, x, y, col, over=True):
        bx, by = int(x) // B * B, int(y) // B * B
        for yy in range(by, min(N, by + B)):
            for xx in range(bx, min(N, bx + B)):
                i = (yy * N + xx) * 4
                if over or self.px[i + 3] == 0:
                    self.px[i:i + 4] = bytes(col)

    def line(self, x0, y0, x1, y1, col, jag=0.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / B) + 1
        for i in range(n + 1):
            t = i / n
            j = random.uniform(-jag, jag) * B
            self.block(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + j, col)

    def blob(self, cx, cy, r, col, over=False):
        for y in range(int(cy - r - B), int(cy + r + B), B):
            for x in range(int(cx - r - B), int(cx + r + B), B):
                rr = r * (1 + 0.25 * math.sin(math.atan2(y - cy, x - cx) * 3 + cx))
                if math.hypot(x - cx, y - cy) < rr:
                    self.block(x, y, col, over)

    def save(self, name):
        raw = b"".join(b"\x00" + bytes(self.px[y * N * 4:(y + 1) * N * 4]) for y in range(N))
        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        path = os.path.join(ROOT, "art", "nora", "wounds", name + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
        print("art/nora/wounds/" + name + ".png")


def cut(name, x0, y0, x1, y1, drips=2, seed=1):
    """Порез: тёмная линия, светлый край, пара капель."""
    L = Layer(seed)
    L.line(x0, y0 + B, x1, y1 + B, BLOOD_D)
    L.line(x0, y0, x1, y1, BLOOD)
    L.line(x0 + B, y0 - B, x1 - B, y1 - B, BLOOD_L)
    for _ in range(drips):
        t = random.uniform(0.3, 0.9)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        for k in range(random.randint(1, 3)):
            L.block(x, y + B * (2 + k), BLOOD)
    L.save(name)


def bruise(name, cx, cy, r, seed=1):
    """Синяк: фиолетовое пятно, темнее в середине, желтоватый край."""
    L = Layer(seed)
    L.blob(cx, cy, r * 0.55, BR_C)
    L.blob(cx, cy, r * 0.85, BR)
    L.blob(cx, cy, r * 1.15, BR_E)
    L.save(name)


def saw_wound(name, x0, y0, x1, y1, seed=1):
    """Рваная рана от пилы: зубчатая линия и пятно крови на одежде."""
    L = Layer(seed)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    L.blob(mx, my + B * 2, math.hypot(x1 - x0, y1 - y0) * 0.45, STAIN)
    L.line(x0, y0, x1, y1, BLOOD_D, jag=1.0)
    L.line(x0, y0 - B, x1, y1 - B, BLOOD, jag=0.8)
    for _ in range(3):
        t = random.uniform(0.2, 0.9)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        for k in range(random.randint(2, 4)):
            L.block(x, y + B * (2 + k), BLOOD)
    L.save(name)


def shot(name, cx, cy, seed=1):
    """Ранение от пули: тёмная точка и расплывшееся пятно на свитере, потёк вниз."""
    L = Layer(seed)
    L.blob(cx, cy + B, 30, STAIN)
    L.blob(cx, cy, 15, BLOOD)
    L.blob(cx, cy, 6, HOLE, over=True)
    for k in range(6):
        L.block(cx + random.choice([-B, 0, B]), cy + 20 + k * B, BLOOD)
    L.save(name)


if __name__ == "__main__":
    # нож: царапины и порезы
    cut("knife_1", 392, 420, 428, 448, seed=11)      # плечо слева (рукав)
    cut("knife_2", 548, 236, 578, 250, 1, seed=12)   # щека
    cut("knife_3", 612, 496, 648, 524, seed=13)      # предплечье справа
    cut("knife_4", 498, 392, 552, 422, seed=14)      # свитер на груди
    # перчатка: синяки
    bruise("glove_1", 486, 254, 20, seed=21)         # скула под левым глазом
    bruise("glove_2", 566, 284, 18, seed=22)         # скула и челюсть справа
    bruise("glove_3", 530, 168, 18, seed=23)         # лоб
    bruise("glove_4", 392, 545, 20, seed=24)         # левое предплечье
    # пила: рваные раны (несильно)
    saw_wound("saw_1", 604, 404, 646, 438, seed=31)  # правое плечо
    saw_wound("saw_2", 372, 500, 410, 532, seed=32)  # левое предплечье
    saw_wound("saw_3", 470, 452, 556, 466, seed=33)  # низ свитера
    # пистолет: ранение плеча и руки
    shot("gun_1", 606, 372, seed=41)                 # правое плечо
    shot("gun_2", 404, 440, seed=42)                 # левая рука
    shot("gun_3", 628, 470, seed=43)                 # правая рука
