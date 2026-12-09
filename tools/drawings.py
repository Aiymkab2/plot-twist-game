"""Пиксельные детские рисунки на листе бумаги (art/draw/*.png).

Холст 64×48 «пикселей», каждый пиксель увеличен в 4 раза (итог 256×192).
Запускается из make_assets.py.
"""
import math
import random

W, H = 64, 48
T = (0, 0, 0, 0)


def c(h, a=255):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


PAPER, PAPER_SH, LINE, MARGIN = c("fbf6ea"), c("e6dcc6"), c("cfe0f0"), c("f2c3c3")
TAPE, OUT = c("f3e7a6"), c("4a3a3a")


class Sheet:
    def __init__(self, seed):
        random.seed(seed)
        self.p = [[T] * W for _ in range(H)]
        for y in range(2, H - 1):
            for x in range(1, W - 2):
                self.p[y][x] = PAPER
        for y in range(8, H - 2, 6):  # линейки тетради
            for x in range(1, W - 2):
                self.p[y][x] = LINE
        for y in range(2, H - 1):
            self.p[y][6] = MARGIN
        for y in range(3, H):  # тень листа справа и снизу
            self.p[y][W - 2] = PAPER_SH
        for x in range(2, W - 1):
            self.p[H - 1][x] = PAPER_SH
        for i in range(6):  # загнутый уголок справа сверху
            for j in range(6 - i):
                self.p[2 + i][W - 3 - j] = T if j < 5 - i else PAPER_SH
            self.p[2 + i][W - 8 + i] = PAPER_SH
        for y in range(0, 4):  # скотч
            for x in range(27, 37):
                self.p[y][x] = TAPE

    def dot(self, x, y, col):
        x, y = int(round(x)), int(round(y))
        if 1 <= x < W - 2 and 2 <= y < H - 1:
            self.p[y][x] = col

    def line(self, x0, y0, x1, y1, col, wobble=0.6, gaps=0.08):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 1
        off = 0.0
        for i in range(n + 1):
            t = i / n
            off += random.uniform(-0.25, 0.25)
            off = max(-wobble, min(wobble, off))
            nx, ny = -(y1 - y0), (x1 - x0)
            ln = math.hypot(nx, ny) or 1
            if random.random() > gaps:  # восковой мелок оставляет пропуски
                self.dot(x0 + (x1 - x0) * t + nx / ln * off, y0 + (y1 - y0) * t + ny / ln * off, col)

    def ellipse(self, cx, cy, rx, ry, col, wob=0.12):
        pts = []
        k = random.uniform(0, 6)
        for i in range(25):
            a = 2 * math.pi * i / 24
            r = 1 + wob * math.sin(3 * a + k)
            pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], col, 0.3, 0.03)

    def scribble(self, cx, cy, rx, ry, col, density=0.6):
        """Закрашивание штрихами, как ребёнок: зигзаг, не до краёв."""
        y = cy - ry * 0.7
        while y < cy + ry * 0.7:
            w = rx * math.sqrt(max(0, 1 - ((y - cy) / ry) ** 2)) * random.uniform(0.6, 0.9)
            self.line(cx - w, y, cx + w, y + random.uniform(-1, 1), col, 0.4, 1 - density)
            y += 1.6

    def rows(self):
        return self.p


def sun(s, x, y, r=3):
    s.scribble(x, y, r, r, c("f7c948"), 0.8)
    s.ellipse(x, y, r, r, c("e8a317"))
    for i in range(8):
        a = i * math.pi / 4 + random.uniform(-0.2, 0.2)
        s.line(x + (r + 1.5) * math.cos(a), y + (r + 1.5) * math.sin(a),
               x + (r + 4) * math.cos(a), y + (r + 4) * math.sin(a), c("e8a317"))


def heart(s, x, y, col):
    for dy, row in enumerate(["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]):
        for dx, ch in enumerate(row):
            if ch == "1":
                s.dot(x + dx, y + dy, col)


def cat():
    s = Sheet(11)
    orange, dark, pink = c("e8913a"), OUT, c("ef8fa8")
    s.scribble(39, 32, 12, 7, orange)             # тело
    s.ellipse(39, 32, 13, 8, dark)
    for lx in (31, 35, 43, 47):                   # лапы
        s.line(lx, 38, lx + random.uniform(-1, 1), 43, dark)
    s.line(52, 30, 57, 24, dark)                  # хвост
    s.line(57, 24, 55, 18, dark)
    s.scribble(23, 21, 8, 7, orange)              # голова
    s.ellipse(23, 21, 9, 8, dark, 0.18)
    s.line(16, 16, 15, 7, dark); s.line(15, 7, 21, 13, dark)    # уши (одно больше)
    s.line(26, 13, 31, 9, dark); s.line(31, 9, 30, 17, dark)
    s.dot(20, 19, dark); s.dot(20, 20, dark); s.dot(27, 18, dark)  # глаза разного размера
    s.dot(23, 23, pink); s.dot(24, 23, pink)
    s.line(21, 25, 23, 26, dark); s.line(23, 26, 25, 25, dark)  # ротик
    for dy in (-1, 1):                            # усы
        s.line(17, 23 + dy, 9, 22 + dy * 2, dark)
        s.line(29, 23 + dy, 37, 21 + dy * 2, dark)
    sun(s, 54, 10)
    return s.rows()


def us():
    s = Sheet(22)
    blue, pinkd, skin, brown, green = c("3b6fd1"), c("e46b9b"), c("f2c6a0"), c("7a4a2a"), c("5fae4a")
    for x in range(2, W - 3):                     # травка
        if random.random() < 0.7:
            s.dot(x, 43 + random.choice([0, 0, -1]), green)
    # папа
    s.scribble(22, 12, 4, 4, skin); s.ellipse(22, 12, 4, 4, OUT)
    s.dot(21, 11, OUT); s.dot(24, 11, OUT); s.line(21, 14, 24, 14, OUT)
    s.line(22, 16, 22, 31, blue); s.line(23, 16, 23, 31, blue)
    s.line(22, 31, 18, 42, blue); s.line(23, 31, 27, 42, blue)
    s.line(22, 20, 15, 26, blue); s.line(23, 20, 33, 25, blue)
    # Нора
    s.scribble(38, 22, 3, 3, skin); s.ellipse(38, 22, 3, 3, OUT)
    s.line(35, 20, 34, 30, brown); s.line(41, 20, 42, 28, brown)  # волосы
    s.dot(37, 22, OUT); s.dot(39, 22, OUT); s.dot(38, 24, pinkd)
    for i in range(9):                            # платье-треугольник
        s.line(38 - i * 0.6, 26 + i, 38 + i * 0.6, 26 + i, pinkd, 0.2, 0.15)
    s.line(36, 35, 35, 42, OUT); s.line(40, 35, 41, 42, OUT)
    s.line(35, 28, 33, 25, OUT)                   # держатся за руки
    s.line(41, 28, 45, 31, OUT)
    heart(s, 27, 6, c("e2384d"))
    sun(s, 52, 9)
    return s.rows()


def room():
    s = Sheet(33)
    black, grey, dgrey, brown = c("2b2626"), c("8a8585"), c("5a5555"), c("6e5236")
    for k in range(-30, 44, 3):                   # тёмная диагональная штриховка стен
        x0, y0 = 11 + max(0, -k), 33 - max(0, k)
        n = min(53 - x0, y0 - 11)
        if n > 1:
            s.line(x0, y0, x0 + n, y0 - n, random.choice([dgrey, grey]), 0.5, 0.3)
    for k in range(0, 44, 4):
        s.line(11 + k, 11, 11 + k + random.uniform(-3, 3), 33, dgrey, 0.6, 0.6)
    s.line(10, 9, 54, 10, black, 0.8); s.line(54, 10, 53, 42, black, 0.8)   # стены без окон
    s.line(53, 42, 10, 41, black, 0.8); s.line(10, 41, 10, 9, black, 0.8)
    s.line(10, 34, 53, 35, black)                 # пол
    s.line(32, 10, 32, 16, black); s.dot(31, 17, c("d9cf8a")); s.dot(32, 17, c("d9cf8a"))  # лампочка
    for y in range(36, 41):                       # грязный пол
        s.line(11, y, 53, y, c("b8ab92"), 0.3, 0.5)
    for x, y, r in [(15, 37, 3), (22, 35, 2.5), (30, 38, 3.5), (40, 36, 2.5), (47, 38, 3), (51, 34, 2)]:
        col = random.choice([brown, black, dgrey, c("9a8f6a")])
        s.scribble(x, y, r, 2.4, col, 1.0)      # кучи мусора
        s.ellipse(x, y, r, 2.2, black, 0.3)
    return s.rows()


def dad():
    s = Sheet(44)
    blue, skin, brown = c("3b6fd1"), c("f2c6a0"), c("6b4a2e")
    s.scribble(30, 14, 7, 7, skin); s.ellipse(30, 14, 7, 7, OUT, 0.15)
    s.line(24, 9, 36, 8, brown); s.line(25, 8, 33, 6, brown)          # волосы
    s.ellipse(27, 13, 2, 2, OUT, 0); s.ellipse(33, 13, 2, 2, OUT, 0)  # очки
    s.line(29, 13, 31, 13, OUT)
    s.line(26, 17, 28, 19, OUT); s.line(28, 19, 32, 19, OUT); s.line(32, 19, 34, 17, OUT)  # улыбка
    for i in range(14):                           # рубашка
        s.line(30 - 3 - i * 0.4, 22 + i, 30 + 3 + i * 0.4, 22 + i, blue, 0.2, 0.25)
    s.line(30, 22, 30, 30, c("e2384d"))           # галстук
    s.line(25, 24, 17, 31, OUT); s.line(35, 24, 43, 30, OUT)          # руки
    s.line(27, 36, 25, 44, OUT); s.line(33, 36, 35, 44, OUT)          # ноги
    heart(s, 46, 20, c("e2384d"))
    heart(s, 12, 12, c("ef8fa8"))
    sun(s, 53, 9)
    return s.rows()


def main(save):
    save("art/draw", "cat_paper", cat(), 4)
    save("art/draw", "us_paper", us(), 4)
    # room_paper (День 3) теперь делает tools/closet_drawing.gd из картинки коморки
    save("art/draw", "dad_paper", dad(), 4)
