"""Silba lejos en 3D. Renderiza los cuadros (sin texto) siguiendo los tiempos del reporte de render.py.

Uso (con el Python que tiene bpy):
  python silba_lejos.py --reporte ../salida/silba-lejos/prev1.reporte.json --wav ../salida/silba-lejos/prev1.wav \
      --salida ../salida/silba-lejos-3d/cuadros [--fps 30] [--res 540] [--muestras 12] [--solo 1,8,21]
"""
import argparse, json, math, os, sys, wave, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument("--reporte"); ap.add_argument("--wav"); ap.add_argument("--salida")
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--res", type=int, default=540)
ap.add_argument("--muestras", type=int, default=12); ap.add_argument("--solo", default="")
ap.add_argument("--desde", type=float, default=0); ap.add_argument("--hasta", type=float, default=1e9)
A = ap.parse_args([a for a in sys.argv[1:]])
REP = json.load(open(A.reporte))
SEGS = REP["segmentos"]
os.makedirs(A.salida, exist_ok=True)

# ---- envolvente del audio para mover bocas
with wave.open(A.wav) as w:
    sr = w.getframerate(); ch = w.getnchannels()
    au = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
au = au.reshape(-1, ch).mean(1)
hop = sr // 60
env = np.sqrt(np.convolve(au ** 2, np.ones(hop) / hop, "same")[::hop])
env = env / (np.percentile(env, 98) + 1e-6)
def nivel(t):
    i = int(t * 60)
    return float(env[i]) if 0 <= i < len(env) else 0.0

limpiar()
sc = bpy.context.scene

# ================================================================ escenario
tierra = mat_ruido("tierra", (0.035, 0.03, 0.018), (0.09, 0.075, 0.04), 0.35, bump=0.3)
caja(tierra, (0, -40, -0.05), (300, 300, 0.1))
patio = mat_ruido("patio", (0.11, 0.08, 0.05), (0.2, 0.15, 0.09), 1.2, bump=0.5)
cil(patio, 9, 0.02, (0, -5, 0.0), v=64)
bahareque = mat_ruido("bahareque", (0.42, 0.27, 0.15), (0.62, 0.45, 0.29), 2.5, bump=0.8)
caja(bahareque, (0, 2.5, 1.7), (14, 5, 3.4))                       # casa
caja(mat("zocalo", (0.25, 0.07, 0.05), 0.7), (0, -0.02, 0.35), (14, 0.08, 0.7))
cemento = mat_ruido("cemento", (0.22, 0.06, 0.04), (0.32, 0.1, 0.06), 3, rough=0.5, bump=0.15)
caja(cemento, (0, -1.7, 0.08), (14.5, 3.5, 0.16), bisel=0.03)       # piso del corredor
madera = mat_ruido("madera", (0.13, 0.07, 0.035), (0.26, 0.15, 0.07), 3, bump=0.5, estirar=(1, 1, 0.15))
POSTES = [(-6.2, -3.2), (-2.4, -3.2), (2.4, -3.2), (6.2, -3.2)]
for x, y in POSTES:
    cil(madera, 0.13, 3.4, (x, y, 1.7), v=12)
caja(madera, (0, -3.2, 3.35), (14.6, 0.22, 0.22))                   # viga
paja = mat_ruido("paja", (0.22, 0.15, 0.06), (0.48, 0.36, 0.16), 20, bump=1.0, estirar=(0.2, 1, 1), onda=True)
caja(paja, (0, 0.6, 3.95), (15.6, 9.6, 0.45), rot=(math.radians(-11), 0, 0), bisel=0.15)  # techo de palma
# puerta con luz adentro, ventana
caja(mat("puerta_luz", (0, 0, 0), 1, (1.0, 0.45, 0.15), 1.4), (1.0, -0.01, 1.2), (1.1, 0.02, 2.2))
caja(madera, (0.42, -0.08, 1.2), (0.12, 0.1, 2.3)); caja(madera, (1.58, -0.08, 1.2), (0.12, 0.1, 2.3)); caja(madera, (1.0, -0.08, 2.35), (1.3, 0.1, 0.12))
caja(madera, (1.75, -0.6, 1.15), (0.08, 1.1, 2.2), rot=(0, 0, math.radians(-50)))  # hoja abierta
caja(mat("ventana", (0, 0, 0), 1, (1.0, 0.5, 0.18), 0.7), (4.4, -0.01, 1.7), (1.0, 0.02, 0.9))
for k in range(4):
    cil(madera, 0.025, 0.9, (4.0 + k * 0.27, -0.05, 1.7), v=8)
caja(madera, (4.4, -0.08, 1.2), (1.2, 0.12, 0.08))
# mechero en la pared (llama + luz cálida)
cil(mat("lata", (0.3, 0.3, 0.28), 0.4, metal=0.8), 0.07, 0.22, (-0.2, -0.15, 2.35))
LLAMA = esfera(mat("llama", (0, 0, 0), 1, (1.0, 0.55, 0.15), 30), 0.045, (-0.2, -0.15, 2.52), (1, 1, 1.7))
bpy.ops.object.light_add(type="POINT", location=(-0.2, -0.35, 2.55))
MECHERO = bpy.context.object; MECHERO.data.energy = 70; MECHERO.data.color = (1.0, 0.5, 0.2); MECHERO.data.shadow_soft_size = 0.05
# reloj de péndulo pequeño
RX, RZ = -1.3, 2.3
cil(madera, 0.33, 0.09, (RX, -0.06, RZ), rot=(math.pi / 2, 0, 0), v=48)
cil(mat("caratula", (0.85, 0.8, 0.66), 0.4), 0.27, 0.1, (RX, -0.08, RZ), rot=(math.pi / 2, 0, 0), v=48)
negro = mat("negro", (0.01, 0.01, 0.01), 0.4)
for k in range(12):
    a = k / 12 * 2 * math.pi
    caja(negro, (RX + 0.22 * math.sin(a), -0.135, RZ + 0.22 * math.cos(a)), (0.02, 0.01, 0.05 if k % 3 == 0 else 0.03), rot=(0, a, 0))
def manecilla(largo, ancho, ang):
    pv = vacio("man", (RX, -0.14, RZ))
    caja(negro, (RX, -0.14, RZ + largo / 2), (ancho, 0.01, largo), padre=pv)
    pv.rotation_euler = (0, math.radians(ang), 0)
    return pv
manecilla(0.14, 0.03, 345); MINUTERO = manecilla(0.21, 0.02, 240)
caja(madera, (RX, -0.06, RZ - 0.7), (0.3, 0.06, 0.9), bisel=0.02)
PENDULO = vacio("pend", (RX, -0.1, RZ - 0.3))
cil(mat("laton", (0.7, 0.55, 0.2), 0.25, metal=1), 0.008, 0.6, (RX, -0.1, RZ - 0.6), padre=PENDULO)
cil(mat("laton2", (0.7, 0.55, 0.2), 0.25, metal=1), 0.07, 0.02, (RX, -0.11, RZ - 0.9), rot=(math.pi / 2, 0, 0), padre=PENDULO)
# repisa con veladora bajo las fotos
caja(madera, (-4.6, -0.15, 1.95), (1.0, 0.3, 0.05))
cil(mat("cera", (0.85, 0.8, 0.7), 0.5), 0.05, 0.16, (-4.6, -0.15, 2.06))
VELA = esfera(mat("llama2", (0, 0, 0), 1, (1.0, 0.55, 0.15), 30), 0.03, (-4.6, -0.15, 2.18), (1, 1, 1.8))
bpy.ops.object.light_add(type="POINT", location=(-4.6, -0.3, 2.25))
VELA_L = bpy.context.object; VELA_L.data.energy = 18; VELA_L.data.color = (1.0, 0.5, 0.2); VELA_L.data.shadow_soft_size = 0.03
# 7 fotos de difuntos en la pared
sepia = mat("sepia", (0.45, 0.36, 0.22), 0.8); som_f = mat("sombra_foto", (0.12, 0.08, 0.05), 0.9)
FOTOS = []
for i in range(7):
    x, z = -6.4 + i * 0.6, (2.4 if i % 2 == 0 else 2.85)
    caja(madera, (x, -0.04, z), (0.46, 0.04, 0.56), bisel=0.01)
    caja(sepia, (x, -0.065, z), (0.36, 0.02, 0.46))
    esfera(som_f, 0.08, (x, -0.075, z + 0.05), (1, 0.2, 1.2))
    esfera(som_f, 0.14, (x, -0.075, z - 0.17), (1.1, 0.2, 0.6))
    FOTOS.append((x, z))
# chinchorro entre dos postes
def chinchorro():
    x0, x1, y, z0, comba = -6.05, -2.55, -3.2, 2.15, 1.35
    verts, caras, nu, nv = [], [], 28, 9
    for i in range(nu + 1):
        u = i / nu
        x = x0 + (x1 - x0) * u
        sag = comba * (1 - (2 * u - 1) ** 2) ** 0.8
        ancho = 0.08 + 0.62 * math.sin(math.pi * u) ** 0.7
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            verts.append((x, y + v * ancho, z0 - sag + 0.22 * (v * v) * math.sin(math.pi * u)))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            caras.append((a, a + 1, a + nv + 2, a + nv + 1))
    m = mat_ruido("tela", (0.45, 0.07, 0.05), (0.75, 0.5, 0.12), 18, rough=0.9, bump=0.3, estirar=(1, 0.05, 1), onda=True)
    o = malla("chinchorro", verts, caras, m)
    sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.03
    return o
CHIN = chinchorro()
CHIN_PIV = (-4.3, -3.2, 2.15)
# ---- sabana y monte
pasto = mat("pasto", (0.09, 0.085, 0.03), 0.9)
rng = np.random.default_rng(3)
bpy.ops.mesh.primitive_cone_add(radius1=0.05, radius2=0, depth=0.5, vertices=5)
mata = bpy.context.object; mata.data.materials.append(pasto); mata.location = (0, 0, -5)
PASTO=[]
for k in range(420):
    x, y = rng.uniform(-22, 22), rng.uniform(-40, -4.5)
    if -10 < x < 10 and y > -9 and rng.random() < 0.7: continue
    for q in range(3):
        o = mata.copy(); sc.collection.objects.link(o)
        o.location = (x + rng.uniform(-.15, .15), y + rng.uniform(-.15, .15), 0.2)
        o.rotation_euler = (rng.uniform(-.4, .4), rng.uniform(-.4, .4), 0)
        o.scale = (1, 1, rng.uniform(0.6, 1.6)); PASTO.append(o)
def juntar(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)
    bpy.ops.object.join()
juntar(PASTO)
_antes = set(bpy.data.objects)
hoja = mat("hoja", (0.012, 0.03, 0.016), 0.9); tronco = mat("tronco", (0.03, 0.022, 0.015), 0.9)
for k in range(46):
    x, y = rng.uniform(-40, 40), rng.uniform(-48, -20)
    if k < 14: x = rng.uniform(-14, 10); y = rng.uniform(-34, -22)
    h = rng.uniform(3, 6.5)
    cil(tronco, 0.18, h, (x, y, h / 2), v=8)
    for q in range(4):
        ico(hoja, rng.uniform(1.4, 2.6), (x + rng.uniform(-1.2, 1.2), y + rng.uniform(-1, 1), h + rng.uniform(-0.5, 1.2)), (1, 1, 0.7), sub=2)
for k in range(9):  # palmas de moriche
    x, y = rng.uniform(-30, 30), rng.uniform(-45, -16); h = rng.uniform(7, 10)
    cil(tronco, 0.22, h, (x, y, h / 2), v=8)
    for q in range(10):
        a = q / 10 * 2 * math.pi
        caja(hoja, (x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), h - 0.4), (2.4, 0.35, 0.05), rot=(0, math.radians(25), a))
juntar([o for o in bpy.data.objects if o not in _antes and o.type == "MESH"])
cerco = madera
for k in range(9):
    x = 6 + k * 1.6
    cil(cerco, 0.07, 1.3, (x, -9, 0.65), v=8)
for z in (0.55, 1.0):
    caja(cerco, (12.4, -9, z), (13, 0.05, 0.06))
# ---- cielo, luna, estrellas
w = D.worlds.new("cielo"); sc.world = w; w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sx.inputs[0])
mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.55
L.new(sx.outputs["Z"], mr.inputs[0])
cr = N.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (0.05, 0.09, 0.2, 1); cr.color_ramp.elements[1].color = (0.004, 0.008, 0.03, 1)
L.new(mr.outputs[0], cr.inputs[0])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400;  L.new(tc.outputs["Generated"], nz.inputs["Vector"])
st = N.new("ShaderNodeValToRGB"); st.color_ramp.elements[0].position = 0.72; st.color_ramp.elements[1].position = 0.76
L.new(nz.outputs["Fac"], st.inputs[0])
mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.inputs[0].default_value = 0.6
L.new(cr.outputs["Color"], mx.inputs[6]); L.new(st.outputs["Color"], mx.inputs[7])
L.new(mx.outputs[2], N["Background"].inputs[0]); N["Background"].inputs[1].default_value = 1.0
esfera(mat("luna", (0, 0, 0), 1, (0.85, 0.9, 1.0), 12), 5, (-14, -150, 44))
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(72), 0, math.radians(-175)))
LUNA = bpy.context.object; LUNA.data.energy = 0.9; LUNA.data.color = (0.55, 0.68, 1.0); LUNA.data.angle = 0.03

bpy.ops.object.light_add(type="POINT", location=(0, 0, -5))
RELLENO = bpy.context.object; RELLENO.data.color = (0.6, 0.7, 1.0); RELLENO.data.shadow_soft_size = 0.6; RELLENO.data.energy = 0
# ================================================================ personajes
ABU = Toy("abuelo", (0.33, 0.19, 0.11), (0.78, 0.74, 0.64), (0.2, 0.18, 0.15), sombrero=("llanero", (0.62, 0.52, 0.36)),
          bigote=(0.88, 0.88, 0.86), cejas=(0.85, 0.85, 0.82))
YUL = Toy("yuli", (0.3, 0.17, 0.1), (0.75, 0.55, 0.15), (0.12, 0.12, 0.22), pelo=(0.02, 0.015, 0.012), trenza=True, alto=0.9, flaco=0.9)
SIL = Toy("silbon", (0.015, 0.012, 0.01), (0.012, 0.01, 0.01), (0.01, 0.01, 0.01), sombrero=("alon", (0.01, 0.01, 0.01)),
          flaco=0.55, alto=1.7, ojos=False, ojos_brillan=(0.75, 0.85, 1.0))
SACO = esfera(mat_ruido("saco", (0.12, 0.09, 0.05), (0.25, 0.19, 0.1), 30, bump=0.6), 0.5, (0.6, 0.4, 2.6), (0.8, 0.7, 1.3), padre=SIL.raiz)
# linterna en la mano del abuelo
bpy.context.view_layer.update()
_m = ABU.mano_d.matrix_world.translation
LIN = vacio("linterna", _m, ABU.brazo_d)
cil(mat("lin_cuerpo", (0.08, 0.08, 0.09), 0.3, metal=0.6), 0.06, 0.32, _m + Vector((0, 0, -0.12)), padre=LIN)
LENTE = cil(mat("lente", (0, 0, 0), 1, (1, 0.95, 0.8), 0.0), 0.075, 0.02, _m + Vector((0, 0, -0.29)), padre=LIN)
bpy.ops.object.light_add(type="SPOT", location=_m + Vector((0, 0, -0.31)))
FOCO = bpy.context.object; FOCO.data.spot_size = math.radians(28); FOCO.data.spot_blend = 0.4; FOCO.data.color = (1, 0.93, 0.8)
FOCO.data.shadow_soft_size = 0.03
bpy.context.view_layer.update()
FOCO.parent = LIN; FOCO.matrix_parent_inverse = LIN.matrix_world.inverted()
# haz de luz falso (cono emisivo transparente, sin sombra)
_lz = _m + Vector((0, 0, -0.31))
mh = D.materials.new("haz"); mh.use_nodes = True; nt = mh.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); mx_ = nt.nodes.new("ShaderNodeMixShader"); tr_ = nt.nodes.new("ShaderNodeBsdfTransparent")
em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs[0].default_value = (1, 0.9, 0.7, 1); em_.inputs[1].default_value = 2.0
lw_ = nt.nodes.new("ShaderNodeLayerWeight"); lw_.inputs[0].default_value = 0.35
ma_ = nt.nodes.new("ShaderNodeMath"); ma_.operation = "MULTIPLY"; ma_.inputs[1].default_value = 0.1
iv_ = nt.nodes.new("ShaderNodeInvert")
nt.links.new(lw_.outputs["Facing"], iv_.inputs["Color"]); nt.links.new(iv_.outputs[0], ma_.inputs[0])
nt.links.new(ma_.outputs[0], mx_.inputs[0]); nt.links.new(tr_.outputs[0], mx_.inputs[1]); nt.links.new(em_.outputs[0], mx_.inputs[2])
nt.links.new(mx_.outputs[0], o_.inputs["Surface"])
HAZ = cil(mh, 1.7, 9, _lz + Vector((0, 0, -4.5)), padre=LIN, r2=0.06)
HAZ.visible_shadow = False

def descendientes(o):
    out = [o]
    for c in o.children: out += descendientes(c)
    return out
SIL_OBJS = descendientes(SIL.raiz)
LIN_OBJS = descendientes(LIN)

# Yuli acostada en el chinchorro: de lado y girada hacia la cámara
def acostar_yuli(giro=-62):
    YUL.raiz.matrix_world = Matrix.Translation((-5.55, -3.1, 1.22)) @ Matrix.Rotation(math.radians(giro), 4, "X") @ Matrix.Rotation(math.radians(86), 4, "Y")
    YUL.brazo_i.rotation_euler = (0, 0, 0); YUL.brazo_d.rotation_euler = (0, 0, 0)
acostar_yuli()
YUL.piernas[0].rotation_euler = (math.radians(-8), 0, 0)

# ================================================================ render
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"; sc.cycles.samples = A.muestras; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 1
sc.cycles.use_adaptive_sampling = True
sc.render.use_persistent_data = True
sc.render.resolution_x = A.res; sc.render.resolution_y = A.res * 16 // 9
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.view_settings.exposure = 1.0
bpy.ops.object.camera_add(); CAM = bpy.context.object; sc.camera = CAM
CAM.data.sensor_fit = "VERTICAL"; CAM.data.sensor_height = 36
CAM.data.clip_end = 400

def mirar_a(o, pos, tgt, arriba=None):
    o.location = pos
    if arriba is None:
        o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return
    z = (Vector(pos) - Vector(tgt)).normalized(); x = Vector(arriba).cross(z).normalized(); y = z.cross(x)
    o.rotation_euler = Matrix((x, y, z)).transposed().to_euler()

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)

def camara(ts, dur, mov, pos, tgt, lens, shake=0.0, arriba=None):
    pos, tgt = Vector(pos), Vector(tgt); e = ease(ts / dur); d = tgt - pos
    der = d.cross(Vector((0, 0, 1))).normalized()
    if mov == "push": pos = pos + d * 0.14 * e
    elif mov == "pull": pos = pos + d * 0.14 * (1 - e)
    elif mov == "slam": pos = pos + d.normalized() * min(0.35 * d.length, 2.5) * (1 - math.exp(-ts * 5))
    elif mov == "punch": lens = lens * (1 + 0.22 * (1 - math.exp(-ts * 9))); pos = pos + d * 0.05 * e
    elif mov == "pan": pos = pos + der * (1.2 * (e - 0.5)); tgt = tgt + der * (0.6 * (e - 0.5))
    elif mov == "tilt": tgt = tgt + Vector((0, 0, 0.5 * (0.5 - e)))
    elif mov == "foco": lens = lens * (1 + 0.5 * e)
    t = ts + dur * 7.3
    j = 0.012 + shake
    tgt = tgt + Vector((j * math.sin(t * 1.3), 0, j * 0.8 * math.sin(t * 1.7 + 1)))
    if shake: tgt = tgt + Vector((shake * math.sin(t * 37), 0, shake * math.cos(t * 41)))
    mirar_a(CAM, pos, tgt, arriba); CAM.data.lens = lens

def cabeza(toy): bpy.context.view_layer.update(); return toy.cabeza.matrix_world @ Vector((0, 0, 0.48))

ABU_POS = (1.6, -2.75, 0.16)
def reset(tt):
    ABU.colocar(ABU_POS, 0); ABU.brazo_i.rotation_euler = (0, 0, 0); ABU.brazo_d.rotation_euler = (0, 0, 0)
    ABU.cabeza.rotation_euler = (0, 0, 0); ABU.mirar(0); ABU.ojos(1, tt); ABU.hablar(0); ABU.respirar(tt, 0.8)
    for o in LIN_OBJS: o.hide_render = True
    FOCO.data.energy = 0
    acostar_yuli(); YUL.ojos(0.05); YUL.mirar(0); YUL.hablar(0); YUL.cabeza.rotation_euler = (0, 0, 0)
    for o in SIL_OBJS: o.hide_render = True
    SIL.colocar((-3, -24, 0), math.pi); SIL.brazo_i.rotation_euler = (0, 0, 0); SIL.brazo_d.rotation_euler = (math.radians(-25), 0, 0)
    MECHERO.data.energy = 70 * (1 + 0.12 * math.sin(tt * 13) + 0.08 * math.sin(tt * 29))
    LLAMA.scale = (1, 1, 1.7 + 0.25 * math.sin(tt * 17))
    VELA_L.data.energy = 18 * (1 + 0.15 * math.sin(tt * 11 + 2))
    PENDULO.rotation_euler = (0, 0.25 * math.sin(tt * math.pi), 0)
    MINUTERO.rotation_euler = (0, math.radians(240 + tt * 0.1), 0)
    CHIN.rotation_euler = (0, 0, 0)
    LUNA.data.energy = 0.9; RELLENO.data.energy = 0

def linterna(on=True, energia=700):
    for o in LIN_OBJS: o.hide_render = False
    HAZ.hide_render = not on
    FOCO.data.energy = energia if on else 0
    LENTE.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25 if on else 0

def silbon(loc, rz=math.pi):
    for o in SIL_OBJS: o.hide_render = False
    SIL.colocar(loc, rz)

def mecer(tt, amp=4):
    a = math.radians(amp) * math.sin(tt * 1.6)
    CHIN.matrix_world = Matrix.Translation(CHIN_PIV) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation(-Vector(CHIN_PIV))
    YUL.raiz.matrix_world = Matrix.Translation(CHIN_PIV) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation(-Vector(CHIN_PIV)) @ YUL.raiz.matrix_world

def plano(n, ts, dur, tt, t0):
    """Pose + cámara del segmento n (1-based)."""
    mecer(tt, 2.5)
    if n in (1, 2):
        mov = "slam" if n == 1 else "punch"
        camara(ts, dur, mov, (2, -8, 1.15), (-3, -40, 7.5), 26)
    elif n in (3, 4):
        camara(ts, dur, "push" if n == 3 else "punch", (6.5, -15.5, 2.6), (-0.5, -1, 2.0), 30)
    elif n in (5, 6):
        camara(ts, dur, "pull" if n == 5 else "foco", (RX + 0.25, -2.6, RZ - 0.25), (RX, 0, RZ - 0.15), 42)
    elif n == 7:
        camara(ts, dur, "push", (0.6, -2.2, 1.75), (-2.5, -30, 2.8), 30)
    elif n in (8, 9):
        e = ease(ts / 1.2) if n == 8 else 1
        ABU.brazo_d.rotation_euler = (math.radians(-125 * e), 0, math.radians(-38 * e))
        ABU.cabeza.rotation_euler = (math.radians(8 * e), 0, 0)
        if n == 9:
            soplo = 0.5 + 0.5 * math.sin(ts * 9) if ts < 1.6 else 0
            ABU.boca.scale = (0.7, 0.45, 0.35 + 0.2 * soplo)
        camara(ts, dur, "pan" if n == 8 else "foco", (4.2, -9.5, 1.2), (1.6, -2.75, 2.05), 38)
    elif n == 10:
        ABU.cabeza.rotation_euler = (0, 0, math.radians(-12)); ABU.mirar(-0.6)
        ABU.hablar(nivel(t0 + ts) * 1.4)
        h = cabeza(ABU)
        camara(ts, dur, "push", h + Vector((0.6, -3.4, 0.05)), h - Vector((0, 0, 0.1)), 45)
    elif n in (11, 12):
        camara(ts, dur, "pull" if n == 11 else "tilt", (-2.2, -8.2, 2.5), (-4.3, -3.2, 1.25), 34)
    elif n in (13, 14, 15):
        if n == 13: camara(ts, dur, "push", (-4.6, -2.0, 2.6), (-4.6, 0, 2.62), 30)
        elif n == 14:
            x = -6.4 + 3.6 * ease(ts / dur)
            camara(ts, dur, "still", (x, -2.6, 2.62), (x, 0, 2.62), 40)
        else: camara(ts, dur, "foco", (-4.6, -2.3, 2.62), (-4.6, 0, 2.62), 30)
    elif n in (16, 18):
        YUL.ojos(1.0 if n == 18 else min(1, ts / 0.5), None)
        if n == 18: YUL.mirar(-0.9 + 0.6 * math.sin(ts * 0.8)); YUL.cabeza.rotation_euler = (0, 0, 0)
        h = cabeza(YUL); M3 = YUL.cabeza.matrix_world.to_3x3()
        cara, up = M3 @ Vector((0, -1, 0)), M3 @ Vector((0, 0, 1))
        RELLENO.data.energy = 25; RELLENO.location = h + cara * 1.2 + up * 0.8
        camara(ts, dur, "punch" if n == 16 else "push", h + cara * 3.2 + up * 0.3, h, 40, arriba=up)
    elif n in (17, 24):
        silbon((-3, -24, 0))
        camara(ts, dur, "push" if n == 17 else "foco", (0.4, -5.5, 1.5), (-3, -24, 3.2), 50)
    elif n in (19, 20):
        linterna(True)
        ABU.brazo_d.rotation_euler = (math.radians(-80), 0, 0)
        if n == 19:
            sil = 2.6 <= ts < 3.3
            if sil: ABU.brazo_i.rotation_euler = (math.radians(-140), 0, math.radians(25))
            camara(ts, dur, "push", (-2.6, -5.4, 1.6), (1.6, -3.6, 1.9), 30)
        else:
            g = ease(ts / dur * 1.3)
            ABU.raiz.rotation_euler = (0, 0, math.radians(-90) * g)
            ABU.cabeza.rotation_euler = (0, 0, math.radians(-20) * g)
            camara(ts, dur, "still", (0.5, -0.3, 2.5), (2.4 - 2.6 * g, -14 + 9 * g, 1.0), 24)
    elif n == 21:
        linterna(True, 1600); HAZ.hide_render = True
        h = cabeza(YUL); dv = h - Vector(ABU_POS)
        ABU.raiz.rotation_euler = (0, 0, math.atan2(dv.x, -dv.y) - 0.18); ABU.brazo_d.rotation_euler = (math.radians(-84), 0, 0)
        YUL.ojos(1.0); YUL.mirar(0.8, 0.2)
        camara(ts, dur, "punch", Vector((h.x + 0.5, -2.5, h.z + 0.25)), cabeza(ABU) - Vector((0, 0, 0.5)), 30, shake=0.02 if ts < 0.8 else 0.004)
    elif n in (22, 23):
        silbon((-2.2, -13.5, 0), math.pi + 0.15)
        if n == 23: SIL.raiz.location.y += 0.8 * ease(ts / 0.4)
        camara(ts, dur, "pull" if n == 22 else "punch", (-0.6, -6.2, 0.6), (-2.2, -13.5, 3.6), 32)
    elif n == 25:
        silbon((-2.2, -11.5, 0), math.pi)
        LUNA.data.energy = 0.15
        h = cabeza(SIL)
        camara(ts, dur, "push", h + Vector((0.2, 2.6, -0.2)), h, 50)
    elif n in (26, 27):
        ABU.raiz.rotation_euler = (0, 0, math.radians(8)); ABU.cabeza.rotation_euler = (math.radians(-6), 0, math.radians(10))
        ABU.mirar(0.4, -0.3)
        if n == 26:
            on = ts < 1.1
            linterna(on); ABU.brazo_d.rotation_euler = (math.radians(-45), 0, 0)
        else:
            for o in LIN_OBJS: o.hide_render = False
            HAZ.hide_render = True
            ABU.brazo_d.rotation_euler = (math.radians(-10), 0, 0)
            ABU.hablar(nivel(t0 + ts) * 1.4); ABU.ojos(0.55)
        h = cabeza(ABU)
        camara(ts, dur, "push", h + Vector((0.9, -2.0, -0.2)), h - Vector((0, 0, 0.15)), 34 if n == 26 else 44)

# ================================================================ bucle de cuadros
total = SEGS[-1]["inicio_s"] + SEGS[-1]["dur_s"]
nfr = int(total * A.fps)
solo = [int(s) for s in A.solo.split(",") if s]
lista = []
for f in range(nfr):
    t = f / A.fps
    if not (A.desde <= t < A.hasta): continue
    i = max(k for k, s in enumerate(SEGS) if s["inicio_s"] <= t + 1e-6)
    s = SEGS[i]
    if solo:
        mid = int((s["inicio_s"] + s["dur_s"] * 0.6) * A.fps)
        if (i + 1) not in solo or f != mid: continue
    lista.append((f, t, i))
t_ini = time.time()
for k, (f, t, i) in enumerate(lista):
    s = SEGS[i]; n = i + 1
    out = os.path.join(A.salida, f"f_{f:05d}.png")
    if os.path.exists(out) and not solo: continue
    if n == len(SEGS):  # tarjeta final: la arma el montaje
        continue
    reset(t)
    plano(n, t - s["inicio_s"], s["dur_s"], t, s["inicio_s"])
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    if k % 20 == 0:
        el = time.time() - t_ini
        print(f"cuadro {f} seg {n}  {k + 1}/{len(lista)}  {el / (k + 1):.2f}s/cuadro", flush=True)
print("LISTO", len(lista))
