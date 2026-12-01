"""
SQ — el 29 solo, en horizontal (2 y 9 lado a lado, según el boceto).

Mismo sistema que la Parte 1 de la caja: retícula de cuadrados de 1,15 cm con
fragmentos del paisaje puntillista, y la misma dispersión alrededor.
Hoja: 29 x 22,1 cm horizontal a 300 dpi; el número (24,15 x 12,65 cm) va centrado en ancho,\ny desde abajo entra el paisaje con el mismo borde escalonado y huecos de la caja.

Uso: python3 numero_29.py
Salida: output/numero_29/
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from scipy.ndimage import distance_transform_edt, gaussian_filter, zoom

RNG = np.random.default_rng(29)
DPI = 300
PX_CM = DPI / 2.54
def cm(v):
    return int(round(v * PX_CM))

PAPER = np.array([251, 250, 246], np.float32)
MARK = 4
CELL = cm(1.15)          # mismo tamaño de cuadro que la caja
GAP = 1                  # columnas entre el 2 y el 9
OUT = "output/numero_29"
os.makedirs(OUT, exist_ok=True)

def stylize(img, out_w, out_h):
    """Reinterpreta una foto como ilustración de marcas pequeñas y planos de color."""
    ww, wh = out_w // MARK, out_h // MARK
    im = img.resize((ww, wh), Image.LANCZOS)
    # simplificar formas: suavizado que conserva bordes + filtro modal
    for _ in range(2):
        im = im.filter(ImageFilter.MedianFilter(5))
    im = ImageEnhance.Color(im).enhance(1.45)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    # paleta reducida tipo tintas de impresión
    q = im.quantize(colors=18, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = q.filter(ImageFilter.ModeFilter(5))
    base = np.asarray(q.convert("RGB"), np.float32)

    # desplazar la paleta hacia verdes / azules / amarillos con acentos cálidos
    r, g, b = base[..., 0], base[..., 1], base[..., 2]
    lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255.0
    green = (g > r) & (g > b)
    base[..., 1] = np.where(green, g * 1.04, g)
    base[..., 0] = np.where(green & (lum > 0.45), r * 1.08, r)  # verdes claros -> amarillentos
    sky = (b >= g) & (lum > 0.45)
    base[..., 2] = np.where(sky, b * 1.05, b)

    h, w = base.shape[:2]
    out = base.copy()
    # mezcla puntillista: algunas marcas toman el color de una vecina cercana
    for k in range(3):
        dy = RNG.integers(-3, 4, size=(h, w))
        dx = RNG.integers(-3, 4, size=(h, w))
        yy = np.clip(np.arange(h)[:, None] + dy, 0, h - 1)
        xx = np.clip(np.arange(w)[None, :] + dx, 0, w - 1)
        pick = RNG.random((h, w)) < 0.16
        out[pick] = base[yy, xx][pick]
    # variación de tinta por marca
    out += RNG.normal(0, 7, out.shape).astype(np.float32)
    out *= (1 + RNG.normal(0, 0.05, (h, w, 1))).astype(np.float32)
    # papel visible entre marcas (más en zonas claras)
    lum = (0.3 * out[..., 0] + 0.59 * out[..., 1] + 0.11 * out[..., 2]) / 255.0
    p_paper = 0.015 + 0.12 * np.clip(lum, 0, 1) ** 2
    gap = RNG.random((h, w)) < p_paper
    out[gap] = out[gap] * 0.25 + PAPER * 0.75
    # marcas oscuras dispersas (grano de impresión)
    dark = RNG.random((h, w)) < 0.035
    out[dark] *= 0.72
    out = np.clip(out, 0, 255)

    full = np.repeat(np.repeat(out, MARK, 0), MARK, 1)
    pad_h, pad_w = out_h - full.shape[0], out_w - full.shape[1]
    full = np.pad(full, ((0, pad_h), (0, pad_w), (0, 0)), mode="edge")
    # máscara de las marcas de papel (puntos blancos del puntillismo), a tamaño final
    g = np.repeat(np.repeat(gap, MARK, 0), MARK, 1)
    stylize.last_gap = np.pad(g, ((0, pad_h), (0, pad_w)), mode="edge")
    return full


glyph_2 = [
    "..XXXXXX..",
    ".XXXXXXXXX",
    "XXX....XXX",
    "XX......XX",
    "........XX",
    "......XXX.",
    "....XXXX..",
    "..XXXX....",
    ".XXX......",
    "XXXXXXXXXX",
    "XXXXXXXXXX",
]
glyph_9 = [
    ".XXXXXXXX.",
    "XXXXXXXXXX",
    "XX......XX",
    "XX......XX",
    "XX......XX",
    "XXXXXXXXXX",
    ".XXXXXXXXX",
    "........XX",
    "........XX",
    "XXXXXXXXXX",
    "XXXXXXXXX.",
]
GH, GW = len(glyph_2), len(glyph_2[0])
# Hoja horizontal de 29 x 22,1 cm; el número va centrado y la retícula cubre toda la hoja
W, H = cm(29.0), cm(22.1)
NUM_W, NUM_H = (GW + GAP + GW) * CELL, GH * CELL
num_left = (W - NUM_W) // 2
TOP_ROWS = 2                          # filas de dispersión encima del número
num_top = TOP_ROWS * CELL
ML = int(np.ceil(num_left / CELL))    # columnas de dispersión a cada lado
ncols = ML + GW + GAP + GW + ML
nrows = int(np.ceil(H / CELL)) + 1
ox, oy = num_left - ML * CELL, 0      # origen de la retícula

shape = np.zeros((nrows, ncols), bool)
for r in range(GH):
    for c in range(GW):
        shape[TOP_ROWS + r, ML + c] = glyph_2[r][c] == "X"
        shape[TOP_ROWS + r, ML + GW + GAP + c] = glyph_9[r][c] == "X"
dist = distance_transform_edt(~shape)

# fragmentos del paisaje (misma zona de la foto que en la caja: valle y colinas)
photo = Image.open("assets/paisaje.jpg").convert("RGB")
pw, ph = photo.size
fx0, fy0 = int(pw * 0.02), int(ph * 0.47)
fw = int((ph - fy0) * W / H)
fragments = stylize(photo.crop((fx0, fy0, fx0 + fw, ph)), W, H)
frag_gap = stylize.last_gap

canvas = np.empty((H, W, 3), np.float32)
canvas[:] = PAPER
alpha = np.zeros((H, W), bool)

# Paisaje que entra desde abajo con borde escalonado (igual que el borde de la caja)
num_bottom = TOP_ROWS + GH
LO, HI = num_bottom + 2, num_bottom + 4   # fila del borde: entre 2 y 4 filas bajo el número
edge = []
e = num_bottom + 3
for c in range(ncols):
    e = int(np.clip(e + RNG.integers(-1, 2), LO, HI))
    edge.append(e)
for c in range(ncols):
    x0, x1 = max(ox + c * CELL, 0), min(ox + (c + 1) * CELL, W)
    y0 = oy + edge[c] * CELL
    if x1 > x0 and y0 < H:
        canvas[y0:, x0:x1] = fragments[y0:, x0:x1]
        alpha[y0:, x0:x1] = True

count = 0
for r in range(nrows):
    for c in range(ncols):
        if r >= edge[c]:
            continue
        if shape[r, c]:
            n = shape[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].sum() - 1
            s = float(np.clip(0.80 + 0.16 * (n / 8) + RNG.normal(0, 0.03), 0.76, 0.97))
        else:
            d = dist[r, c]
            s = 0.32 * np.exp(-(d - 1) * 0.5) * RNG.uniform(0.8, 1.15)
            if d > 2.5 and RNG.random() > max(0.4, np.exp(-(d - 2.5) * 0.3)):
                s = 0
            s = max(s, RNG.uniform(0.035, 0.06) if RNG.random() < 0.6 else 0)
            s = float(min(s, 0.92))
        if s <= 0:
            continue
        size = max(int(round(CELL * s)), 6)
        cx, cy = ox + c * CELL + CELL / 2, oy + r * CELL + CELL / 2
        x0, y0 = int(round(cx - size / 2)), int(round(cy - size / 2))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + size, W), min(y0 + size, H)
        if xb <= xa or yb <= ya:
            continue
        canvas[ya:yb, xa:xb] = fragments[ya:yb, xa:xb]
        alpha[ya:yb, xa:xb] = True
        count += 1

# Huecos blancos "desprendidos" a celda completa junto al borde del paisaje
for c in range(ncols):
    for r in range(edge[c], nrows):
        k = r - edge[c]
        if RNG.random() > (0.30 if k == 0 else 0.16 if k == 1 else 0.07):
            continue
        x0, y0 = ox + c * CELL, oy + r * CELL
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + CELL, W), min(y0 + CELL, H)
        if xb <= xa or yb <= ya or yb > H - cm(0.3):
            continue
        canvas[ya:yb, xa:xb] = PAPER
        alpha[ya:yb, xa:xb] = False

# textura de papel impreso (igual que en la caja)
grain = zoom(gaussian_filter(RNG.normal(0, 1, (H // 2, W // 2)).astype(np.float32), 0.6), 2, order=1)
grain = np.pad(grain, ((0, max(0, H - grain.shape[0])), (0, max(0, W - grain.shape[1]))), mode="edge")[:H, :W]
blot = zoom(gaussian_filter(RNG.normal(0, 1, (H // 40, W // 40)).astype(np.float32), 3), 40, order=1)
blot = np.pad(blot, ((0, max(0, H - blot.shape[0])), (0, max(0, W - blot.shape[1]))), mode="edge")[:H, :W]
canvas *= (1 + 0.022 * grain + 0.05 * blot)[..., None]
canvas = np.clip(canvas, 0, 255).astype(np.uint8)

img = Image.fromarray(canvas, "RGB")
w_cm, h_cm = W / PX_CM, H / PX_CM
name = f"sq_29_horizontal_{w_cm:.2f}x{h_cm:.2f}cm_300dpi".replace(".", ",", 0)
# PNG transparente: blanco y puntos blancos del puntillismo sin fondo
rgba = img.copy()
rgba.putalpha(Image.fromarray(((alpha & ~frag_gap) * 255).astype(np.uint8), "L"))
rgba.save(f"{OUT}/{name}.png", dpi=(DPI, DPI), optimize=True)
img.save(f"{OUT}/{name}_fondo_blanco.pdf", resolution=DPI)
img.resize((2400, int(2400 * H / W)), Image.LANCZOS).save(f"{OUT}/preview.jpg", quality=90)
print("ok", W, H, f"{w_cm:.2f} x {h_cm:.2f} cm", "cuadrados:", count)
