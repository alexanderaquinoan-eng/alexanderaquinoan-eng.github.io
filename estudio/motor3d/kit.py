"""Kit 3D (Blender como módulo de Python, `pip install bpy`): materiales, muñecos tipo juguete, cielo y render.

Estilo: personajes de juguete (cabeza grande, ojos enormes, extremidades de cilindro),
luz cinematográfica y Cycles con pocas muestras + denoiser.
"""
import math, random
import bpy
from mathutils import Vector, Euler

D = bpy.data


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- materiales
def mat(nombre, col, rough=0.6, emit=None, fuerza=0.0, metal=0.0, sss=0.0):
    m = D.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = fuerza
    return m


def mat_ruido(nombre, c1, c2, escala=6.0, rough=0.85, bump=0.4, estirar=(1, 1, 1), onda=False):
    """Material con textura de ruido (tierra, bahareque, paja, madera)."""
    m = mat(nombre, c1, rough)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = estirar
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    if onda:
        tx = N.new("ShaderNodeTexWave")
        tx.inputs["Scale"].default_value = escala
        tx.inputs["Distortion"].default_value = 6
        tx.inputs["Detail"].default_value = 2
        fac = tx.outputs["Fac"]
    else:
        tx = N.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = escala
        tx.inputs["Detail"].default_value = 2
        fac = tx.outputs["Fac"]
    L.new(mp.outputs["Vector"], tx.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*c1, 1)
    cr.color_ramp.elements[1].color = (*c2, 1)
    cr.color_ramp.elements[0].position = 0.3
    cr.color_ramp.elements[1].position = 0.7
    L.new(fac, cr.inputs["Fac"])
    L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bu = N.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value = bump
    L.new(fac, bu.inputs["Height"])
    L.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- primitivas
def _fin(o, m, suave=True, padre=None):
    if m is not None:
        o.data.materials.append(m)
    if suave and o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
    if padre is not None:
        bpy.context.view_layer.update()
        o.parent = padre
        o.matrix_parent_inverse = padre.matrix_world.inverted()
    return o


def esfera(m, r=1.0, loc=(0, 0, 0), esc=(1, 1, 1), padre=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = esc
    return _fin(o, m, padre=padre)


def ico(m, r=1.0, loc=(0, 0, 0), esc=(1, 1, 1), sub=3, padre=None, suave=True):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=sub)
    o = bpy.context.object
    o.scale = esc
    return _fin(o, m, suave, padre)


def cil(m, r, h, loc=(0, 0, 0), rot=(0, 0, 0), padre=None, v=32, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.object
    return _fin(o, m, padre=padre)


def caja(m, loc, esc, rot=(0, 0, 0), bisel=0.0, padre=None, suave=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = esc
    if bisel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bisel
        md.segments = 4
        md.affect = "EDGES"
        suave = True
    return _fin(o, m, suave, padre)


def vacio(nombre, loc=(0, 0, 0), padre=None):
    o = D.objects.new(nombre, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if padre is not None:
        bpy.context.view_layer.update()
        o.parent = padre
        o.matrix_parent_inverse = padre.matrix_world.inverted()
    return o


def malla(nombre, verts, caras, m, suave=True):
    me = D.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.update()
    o = D.objects.new(nombre, me)
    bpy.context.collection.objects.link(o)
    return _fin(o, m, suave)


# ---------------------------------------------------------------- muñeco
class Toy:
    """Muñeco de juguete. Raíz en los pies, mirando a -Y.

    Partes animables: raiz, cabeza (pivote del cuello), brazo_i / brazo_d (pivotes del hombro),
    boca (escala z = abrir), pupilas (offset), parpados.
    """

    def __init__(self, nombre, piel, camisa, pantalon, sombrero=None, bigote=None, pelo=None,
                 trenza=False, flaco=1.0, alto=1.0, ojos=True, ojos_brillan=None, cejas=(0.05, 0.035, 0.03)):
        self.raiz = vacio(nombre)
        R = self.raiz
        zapato = mat(nombre + "_zap", (0.05, 0.035, 0.025), 0.5)
        mp, mc, mpa = mat(nombre + "_piel", piel, 0.55), mat(nombre + "_cam", camisa, 0.8), mat(nombre + "_pan", pantalon, 0.8)
        self.mats = dict(piel=mp, camisa=mc, pantalon=mpa)
        H = alto
        self.piernas = []
        for x in (-0.17, 0.17):
            pv = vacio(nombre + "_cad", (x * flaco, 0, 0.82 * H), R)
            cil(mpa, 0.13 * flaco, 0.78 * H, (x * flaco, 0, 0.43 * H), padre=pv)
            esfera(zapato, 0.15, (x * flaco, -0.06, 0.06), (1, 1.4, 0.55), padre=pv)
            self.piernas.append(pv)
        self.torso = caja(mc, (0, 0, 0.82 * H + 0.45 * H), (0.72 * flaco, 0.42, 0.95 * H), bisel=0.14, padre=R)
        caja(mpa, (0, 0, 0.86 * H), (0.74 * flaco, 0.44, 0.12), bisel=0.04, padre=R)  # cinturón
        esfera(mat(nombre + "_heb", (0.6, 0.5, 0.25), 0.3, metal=1), 0.05, (0, -0.22, 0.86 * H), (1.4, 0.5, 1), padre=R)
        hz = 0.82 * H + 0.95 * H
        self.brazos = []
        for s in (-1, 1):
            pv = vacio(nombre + "_hom", (s * 0.47 * flaco, 0, hz - 0.12), R)
            cil(mc, 0.115, 0.42 * H, (s * 0.47 * flaco, 0, hz - 0.12 - 0.2 * H), padre=pv)
            cil(mp, 0.1, 0.4 * H, (s * 0.47 * flaco, 0, hz - 0.12 - 0.58 * H), padre=pv)
            mano = esfera(mp, 0.13, (s * 0.47 * flaco, 0, hz - 0.12 - 0.8 * H), (1, 0.8, 1.15), padre=pv)
            self.brazos.append(pv)
        self.brazo_i, self.brazo_d = self.brazos  # izquierdo de la pantalla / derecho de la pantalla
        self.mano_d = mano
        self.cabeza = vacio(nombre + "_cue", (0, 0, hz), R)
        C = self.cabeza
        cil(mp, 0.12, 0.2, (0, 0, hz + 0.05), padre=C)
        hc = hz + 0.48
        self.hc = hc
        esfera(mp, 0.5, (0, 0, hc), (1, 0.95, 1), padre=C, seg=48)
        esfera(mp, 0.09, (-0.5, 0, hc), (0.5, 1, 1.2), padre=C)
        esfera(mp, 0.09, (0.5, 0, hc), (0.5, 1, 1.2), padre=C)
        self.pupilas, self.parpados = [], []
        blanco = mat(nombre + "_ojo", (0.92, 0.92, 0.9), 0.15)
        negro = mat(nombre + "_pup", (0.01, 0.01, 0.01), 0.1)
        if ojos:
            for x in (-0.19, 0.19):
                esfera(blanco, 0.17, (x, -0.38, hc + 0.06), (1, 0.7, 1.05), padre=C)
                p = esfera(negro, 0.07, (x, -0.5, hc + 0.05), (1, 0.5, 1), padre=C)
                self.pupilas.append((p, Vector(p.location)))
                pa = esfera(mp, 0.18, (x, -0.37, hc + 0.06), (1.03, 0.78, 1.03), padre=C)
                self.parpados.append((pa, Vector(pa.location)))
                caja(mat(nombre + "_ceja", cejas, 0.9), (x, -0.47, hc + 0.3), (0.22, 0.05, 0.05), rot=(0, 0.25 if x < 0 else -0.25, 0), padre=C)
        if ojos_brillan:
            gl = mat(nombre + "_glow", (0, 0, 0), 1, ojos_brillan, 6.0)
            for x in (-0.15, 0.15):
                esfera(gl, 0.04, (x, -0.47, hc + 0.05), padre=C)
        self.boca = esfera(mat(nombre + "_boca", (0.12, 0.02, 0.02), 0.6), 0.1, (0, -0.47, hc - 0.2), (1.3, 0.45, 0.25), padre=C)
        self.boca_z0 = 0.25
        if bigote:
            mb = mat(nombre + "_big", bigote, 0.9)
            for s in (-1, 1):
                esfera(mb, 0.1, (s * 0.1, -0.49, hc - 0.1), (1.4, 0.5, 0.55), padre=C)
        if pelo:
            mpe = mat(nombre + "_pelo", pelo, 0.7)
            esfera(mpe, 0.53, (0, 0.06, hc + 0.08), (1, 0.98, 1), padre=C)
            caja(mpe, (0, -0.25, hc + 0.43), (0.8, 0.3, 0.16), bisel=0.08, padre=C)
            if trenza:
                for k in range(6):
                    esfera(mpe, 0.11 - k * 0.008, (0.25, 0.38, hc - 0.2 - k * 0.16), padre=C)
        self.sombrero = None
        if sombrero:
            tipo, col = sombrero
            ms = mat(nombre + "_som", col, 0.85)
            if tipo == "llanero":
                cil(ms, 0.82, 0.05, (0, 0, hc + 0.42), padre=C)
                cil(ms, 0.36, 0.42, (0, 0, hc + 0.62), padre=C, r2=0.3)
                cil(mat(nombre + "_cinta", (0.08, 0.05, 0.03), 0.8), 0.365, 0.08, (0, 0, hc + 0.48), padre=C)
            else:  # alón del espanto: ala enorme y caída
                cil(ms, 1.15, 0.05, (0, 0, hc + 0.38), padre=C, r2=0.95)
                cil(ms, 0.4, 0.6, (0, 0, hc + 0.68), padre=C, r2=0.32)
        self._blink = random.Random(hash(nombre) & 0xFFFF)

    # ---------------- poses
    def colocar(self, loc, rz=0.0):
        self.raiz.location = loc
        self.raiz.rotation_euler = (0, 0, rz)

    def respirar(self, t, k=1.0):
        s = 1 + 0.012 * k * math.sin(t * 2.4)
        self.torso.scale.z = self.torso.scale.z / getattr(self, "_s", 1) * s
        self._s = s
        self.cabeza.location.z = self.cabeza.location.z - getattr(self, "_dz", 0) + 0.015 * k * math.sin(t * 2.4)
        self._dz = 0.015 * k * math.sin(t * 2.4)

    def mirar(self, dx, dz=0.0):
        for p, l0 in self.pupilas:
            p.location = (l0.x + 0.08 * dx, l0.y, l0.z + 0.07 * dz)

    def ojos(self, abiertos=1.0, t=None):
        """abiertos 0..1; con t parpadea solo cada ~3-5 s."""
        a = abiertos
        if t is not None:
            ph = (t + 1.7 * len(self.raiz.name)) % 4.1
            if ph < 0.13:
                a = min(a, abs(ph - 0.065) / 0.065)
        for pa, l0 in self.parpados:
            pa.location = (l0.x, l0.y + 0.34 * a, l0.z)

    def hablar(self, nivel):
        self.boca.scale.z = self.boca_z0 + 0.7 * max(0.0, min(1.0, nivel))
