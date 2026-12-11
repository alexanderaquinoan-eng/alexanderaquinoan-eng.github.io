import escenas as S
from PIL import Image, ImageDraw
def cuarto(arg=""):
    im = S.nursery()
    capa = Image.new("RGBA", (S.W2, S.H2), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    d.rectangle([0, 0, 170, S.H2], fill=(2, 2, 4, 255)); d.ellipse([850, 1700, 1300, 2300], fill=(2, 2, 4, 255))
    return im, {"capas": [(capa, 0.9)]}
ESCENAS = {"cuarto": cuarto}
