"""
Lumen Architects demo - wireframe forms built in Blender.

Builds wireframe forms (edges only, no faces) and exports them to forms.glb.

Section forms - the site morphs between these as you scroll:
  f0_idea         geodesic sphere           (hero)
  f1_structure    lattice cube              (studio)
  f2_canopy       hypar gridshell canopy    (services)
  f3_tower        twisting tower            (work)
  f4_home         timber-frame house        (contact)

Project forms - shown when you hover a project in "Selected work":
  w1_harbour_row  terrace of six homes facing the sea
  w2_granary      stone granary with a glass extension
  w3_print_works  sawtooth-roof print works with a chimney
  w4_ashfield     long larch-clad house with a glazed end

Extras for the finale (in the house's coordinates):
  g_home_glass    glass walls and roof (faces)
  g_home_windows  window panes that light up (faces)
  m_door          empty marking the front door, for the camera fly-in

Run it either way:
  - Blender:  Scripting tab > open this file > Run Script
  - Terminal: blender -b -P build_forms.py     (or: python build_forms.py with the bpy module)

To add your own form, model it as edges only, name it f5_something (or w5_something
for a project), and export with "Loose Edges" ticked (Include > Data > Mesh).
"""
import math
import os

import bpy  # bpy first: the standalone bpy module only exposes bmesh after it loads
import bmesh

RADIUS = 1.7  # every form is scaled to fit a sphere of this radius


class Lines:
    """Small helper for building edge-only wireframes."""

    def __init__(self):
        self.verts, self.edges = [], []

    def add(self, a, b):
        self.verts.extend([a, b])
        self.edges.append((len(self.verts) - 2, len(self.verts) - 1))

    def poly(self, pts, closed=False):
        pairs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if closed else [])
        for a, b in pairs:
            self.add(a, b)

    def rect_y(self, x0, x1, y, z0, z1):
        """Rectangle in a wall facing -y / +y."""
        self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], closed=True)

    def rect_x(self, y0, y1, x, z0, z1):
        """Rectangle in a wall facing -x / +x."""
        self.poly([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], closed=True)

    def ring(self, pts, z):
        self.poly([(x, y, z) for x, y in pts], closed=True)

    def out(self):
        return self.verts, self.edges


# ---------------------------------------------------------------- section forms
# Each builder returns (verts, edges) or (verts, edges, extras) in Blender's Z-up space.

def form_idea():
    """Geodesic sphere with a small icosahedron inside it."""
    verts, edges = [], []
    for subdiv, radius in ((3, 1.0), (1, 0.38)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
        base = len(verts)
        verts += [tuple(v.co) for v in bm.verts]
        edges += [(base + e.verts[0].index, base + e.verts[1].index) for e in bm.edges]
        bm.free()
    return verts, edges


def form_structure(cells=5, size=2.2):
    """A cube divided into a 5 x 5 x 5 structural lattice."""
    n = cells + 1
    step = size / cells
    idx = lambda i, j, k: (i * n + j) * n + k
    verts = [(i * step - size / 2, j * step - size / 2, k * step - size / 2)
             for i in range(n) for j in range(n) for k in range(n)]
    edges = []
    for i in range(n):
        for j in range(n):
            for k in range(n):
                if i < cells: edges.append((idx(i, j, k), idx(i + 1, j, k)))
                if j < cells: edges.append((idx(i, j, k), idx(i, j + 1, k)))
                if k < cells: edges.append((idx(i, j, k), idx(i, j, k + 1)))
    return verts, edges


def form_canopy(grid=16, half=1.6):
    """Hyperbolic-paraboloid gridshell roof on four columns, over a site grid."""
    L = Lines()
    roof = lambda x, y: 0.55 + 0.45 * (x * x - y * y) / (half * half)
    step = 2 * half / grid
    for i in range(grid + 1):
        for j in range(grid + 1):
            x, y = -half + i * step, -half + j * step
            if i < grid: L.add((x, y, roof(x, y)), (x + step, y, roof(x + step, y)))
            if j < grid: L.add((x, y, roof(x, y)), (x, y + step, roof(x, y + step)))
    ground = -1.0
    for sx in (-1, 1):  # columns at the four corners
        for sy in (-1, 1):
            x, y = sx * half * 0.92, sy * half * 0.92
            L.add((x, y, roof(x, y)), (x, y, ground))
    g, ext = 8, half * 1.1  # light site grid under the roof
    for i in range(g + 1):
        t = -ext + 2 * ext * i / g
        L.add((t, -ext, ground), (t, ext, ground))
        L.add((-ext, t, ground), (ext, t, ground))
    return L.out()


def form_tower(floors=22, height=3.4, half=0.62, per_side=4, twist=math.radians(80)):
    """A tapering tower whose floor plates twist as it rises, with mullions."""
    ring = []
    for side in range(4):  # square perimeter, per_side points per side
        for s in range(per_side):
            t = -1 + 2 * s / per_side
            ring.append([(t, -1), (1, t), (-t, 1), (-1, -t)][side])
    m = len(ring)
    verts, edges = [], []
    for k in range(floors + 1):
        f = k / floors
        ang = twist * f
        sc = half * (1 - 0.28 * f)
        ca, sa = math.cos(ang), math.sin(ang)
        z = -height / 2 + height * f
        for (x, y) in ring:
            verts.append(((x * ca - y * sa) * sc, (x * sa + y * ca) * sc, z))
        base = k * m
        edges += [(base + j, base + (j + 1) % m) for j in range(m)]  # floor plate
        if k < floors:
            edges += [(base + j, base + m + j) for j in range(m)]  # mullions
    return verts, edges


def form_home(w=2.6, d=1.8, wall=1.15, ridge=2.0):
    """Timber-frame gabled house on a site grid, plus its glass, windows and door marker."""
    L = Lines()
    hx, hy = w / 2, d / 2
    for z in (0.0, wall):  # sole plate and top plate
        L.ring([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], z)
    nx = 11
    for i in range(nx):  # studs on the long walls + rafters
        x = -hx + w * i / (nx - 1)
        L.add((x, -hy, 0), (x, -hy, wall))
        L.add((x, hy, 0), (x, hy, wall))
        L.add((x, -hy, wall), (x, 0, ridge))
        L.add((x, hy, wall), (x, 0, ridge))
    ny = 7
    for i in range(1, ny - 1):  # gable studs, rising with the roof line
        y = -hy + d * i / (ny - 1)
        top = wall + (ridge - wall) * (1 - abs(y) / hy)
        L.add((-hx, y, 0), (-hx, y, top))
        L.add((hx, y, 0), (hx, y, top))
    L.add((-hx, 0, ridge), (hx, 0, ridge))  # ridge beam
    for f in (0.35, 0.7):  # purlins
        for sy in (-1, 1):
            L.add((-hx, sy * hy * (1 - f), wall + (ridge - wall) * f), (hx, sy * hy * (1 - f), wall + (ridge - wall) * f))
    fy = -hy - 0.001  # front wall
    dw, dh = 0.42, 0.85  # door frame
    L.poly([(-dw / 2, fy, 0), (-dw / 2, fy, dh), (dw / 2, fy, dh), (dw / 2, fy, 0)])
    windows = [(-0.78, 0.38, 0.88), (0.78, 0.38, 0.88)]
    for cx, z0, z1 in windows:  # two windows with a cross bar
        x0, x1 = cx - 0.26, cx + 0.26
        L.rect_y(x0, x1, fy, z0, z1)
        L.add((cx, fy, z0), (cx, fy, z1))
        L.add((x0, fy, (z0 + z1) / 2), (x1, fy, (z0 + z1) / 2))
    g, gh = 12, 1.6  # site grid
    for i in range(g + 1):
        t = -gh + 2 * gh * i / g
        L.add((t, -gh, -0.002), (t, gh, -0.002))
        L.add((-gh, t, -0.002), (gh, t, -0.002))

    # Glass: walls and roof planes
    gv = [(-hx, -hy, 0), (hx, -hy, 0), (hx, -hy, wall), (-hx, -hy, wall),
          (-hx, hy, 0), (hx, hy, 0), (hx, hy, wall), (-hx, hy, wall),
          (-hx, 0, ridge), (hx, 0, ridge)]
    gf = [(0, 1, 2, 3), (5, 4, 7, 6), (0, 3, 8, 7, 4), (1, 5, 6, 9, 2), (3, 2, 9, 8), (7, 8, 9, 6)]
    # Window panes, just in front of the wall (the doorway stays open for the camera)
    wv, wf = [], []
    py = fy - 0.004
    for x0, x1, z0, z1 in [(cx - 0.26, cx + 0.26, z0, z1) for cx, z0, z1 in windows]:
        b = len(wv)
        wv += [(x0, py, z0), (x1, py, z0), (x1, py, z1), (x0, py, z1)]
        wf.append((b, b + 1, b + 2, b + 3))
    extras = {"g_home_glass": (gv, gf), "g_home_windows": (wv, wf), "m_door": (0, fy - 0.01, dh * 0.5)}
    return L.verts, L.edges, extras


# ---------------------------------------------------------------- project forms

def form_harbour_row(n=6, hw=0.5, d=0.8, wall=0.62, ridge=0.95):
    """Harbour Row: a terrace of six homes with chimneys, facing the sea."""
    L = Lines()
    W, hy = n * hw, d / 2
    x0 = -W / 2
    for y, z in ((-hy, 0), (hy, 0), (-hy, wall), (hy, wall), (0, ridge)):
        L.add((x0, y, z), (x0 + W, y, z))
    prof = [(-hy, 0), (-hy, wall), (0, ridge), (hy, wall), (hy, 0)]
    for i in range(n + 1):  # gables and party walls
        x = x0 + i * hw
        L.poly([(x, y, z) for y, z in prof])
        if 0 < i < n:  # chimney stack on each party wall
            c, top = 0.06, ridge + 0.22
            sq = [(x - c, -c), (x + c, -c), (x + c, c), (x - c, c)]
            L.ring(sq, top)
            for (ax, ay) in sq:
                L.add((ax, ay, ridge - 0.03), (ax, ay, top))
    fy = -hy - 0.002
    for i in range(n):
        cx = x0 + (i + 0.5) * hw
        for sy in (-1, 1):  # rafters
            L.add((cx, sy * hy, wall), (cx, 0, ridge))
        L.rect_y(cx - 0.17, cx - 0.05, fy, 0, 0.36)     # front door
        L.rect_y(cx + 0.02, cx + 0.18, fy, 0.14, 0.34)  # ground-floor window
        L.rect_y(cx - 0.12, cx + 0.12, fy, 0.42, 0.56)  # upstairs window
    L.add((x0 - 0.2, -hy - 0.25, 0), (x0 + W + 0.2, -hy - 0.25, 0))  # sea wall
    for j in range(4):  # the sea
        y = -hy - 0.45 - j * 0.2
        L.poly([(-1.7 + 3.4 * k / 24, y + 0.04 * math.sin(k * 0.9 + j * 1.7), 0) for k in range(25)])
    return L.out()


def form_granary(w=1.3, d=0.95, h=1.55, ridge=2.2):
    """Granary Yard: a tall stone granary, now offices, with a glass side extension."""
    L = Lines()
    hx, hy = w / 2, d / 2
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    for z in (0, h * 0.25, h * 0.5, h * 0.75, h):  # ground, floor bands, eaves
        L.ring(corners, z)
    for (x, y) in corners:
        L.add((x, y, 0), (x, y, h))
    for sx in (-1, 1):  # gables
        L.poly([(sx * hx, -hy, h), (sx * hx, 0, ridge), (sx * hx, hy, h)])
    L.add((-hx, 0, ridge), (hx, 0, ridge))
    fl = h / 4
    for k in range(4):  # small granary windows on every floor
        z0 = k * fl + fl * 0.3
        z1 = z0 + fl * 0.4
        for c in range(4):
            x = -hx + w * (c + 0.5) / 4
            L.rect_y(x - 0.07, x + 0.07, -hy - 0.002, z0, z1)
        for c in range(3):
            y = -hy + d * (c + 0.5) / 3
            L.rect_x(y - 0.07, y + 0.07, -hx - 0.002, z0, z1)
    ex0, ex1, ey, eh = hx, hx + 0.85, 0.38, 0.68  # glass extension
    ext = [(ex0, -ey), (ex1, -ey), (ex1, ey), (ex0, ey)]
    L.ring(ext, 0)
    L.ring(ext, eh)
    for (x, y) in ext[1:3]:
        L.add((x, y, 0), (x, y, eh))
    for k in range(1, 6):
        x = ex0 + (ex1 - ex0) * k / 6
        L.add((x, -ey, 0), (x, -ey, eh))
    for k in range(1, 4):
        y = -ey + 2 * ey * k / 4
        L.add((ex1, y, 0), (ex1, y, eh))
    return L.out()


def form_print_works(Lx=2.6, d=1.4, wall=0.7, teeth=5, th=0.42):
    """Liffey Studios: a former print works with a north-light sawtooth roof and a chimney."""
    L = Lines()
    hy, x0 = d / 2, -Lx / 2
    tw = Lx / teeth
    prof = [(x0, 0), (x0, wall)]
    for i in range(teeth):
        xa = x0 + i * tw
        prof += [(xa, wall + th), (xa + tw, wall)]
    prof.append((x0 + Lx, 0))
    for y in (-hy, hy):  # sawtooth outline on front and back walls
        L.poly([(x, y, z) for x, z in prof])
        L.add((x0, y, 0), (x0 + Lx, y, 0))
    for (x, z) in prof:  # ridges and valleys running back
        L.add((x, -hy, z), (x, hy, z))
    for i in range(teeth):  # glazing bars in each north light
        xa = x0 + i * tw
        for k in range(1, 4):
            y = -hy + d * k / 4
            L.add((xa, y, wall), (xa, y, wall + th))
    for k in range(8):  # tall factory windows
        x = x0 + Lx * (k + 0.5) / 8
        L.rect_y(x - 0.09, x + 0.09, -hy - 0.002, 0.14, 0.56)
    cx, c, ch = x0 + Lx + 0.3, 0.09, 2.1  # chimney
    sq = [(cx - c, -c), (cx + c, -c), (cx + c, c), (cx - c, c)]
    for z in (0, ch * 0.35, ch * 0.7, ch):
        L.ring(sq, z)
    for (x, y) in sq:
        L.add((x, y, 0), (x, y, ch))
    return L.out()


def form_ashfield(Lx=3.0, d=0.95, hf=0.82, hb=0.6, split=0.55):
    """Ashfield House: a long, low home in larch battens with a glazed living end."""
    L = Lines()
    hx, hy = Lx / 2, d / 2
    roof = lambda y: hf + (hb - hf) * (y + hy) / d
    L.ring([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], 0)
    L.poly([(-hx, -hy, hf), (hx, -hy, hf), (hx, hy, hb), (-hx, hy, hb)], closed=True)  # mono-pitch roof
    for x in (-hx, hx):
        L.add((x, -hy, 0), (x, -hy, hf))
        L.add((x, hy, 0), (x, hy, hb))
    n = 22
    for k in range(1, n):  # larch battens on the solid part
        x = -hx + (split + hx) * k / n
        L.add((x, -hy - 0.002, 0), (x, -hy - 0.002, hf))
        L.add((x, hy + 0.002, 0), (x, hy + 0.002, hb))
    for k in range(1, 8):
        y = -hy + d * k / 8
        L.add((-hx - 0.002, y, 0), (-hx - 0.002, y, roof(y)))
    L.add((split, -hy, 0), (split, -hy, hf))  # glazed living end
    L.add((split, hy, 0), (split, hy, hb))
    for k in range(1, 4):
        x = split + (hx - split) * k / 4
        L.add((x, -hy, 0), (x, -hy, hf))
        y = -hy + d * k / 4
        L.add((hx, y, 0), (hx, y, roof(y)))
    dk = -hy - 0.5  # timber deck in front of the glass
    L.poly([(split, -hy, 0), (split, dk, 0), (hx + 0.2, dk, 0), (hx + 0.2, -hy, 0)])
    for k in range(1, 5):
        y = -hy - 0.5 * k / 5
        L.add((split, y, 0), (hx + 0.2, y, 0))
    return L.out()


FORMS = [
    ("f0_idea", form_idea),
    ("f1_structure", form_structure),
    ("f2_canopy", form_canopy),
    ("f3_tower", form_tower),
    ("f4_home", form_home),
    ("w1_harbour_row", form_harbour_row),
    ("w2_granary", form_granary),
    ("w3_print_works", form_print_works),
    ("w4_ashfield", form_ashfield),
]


def normalise(verts):
    """Centre on the bounding box and scale to fit RADIUS. Returns the verts, centre and scale."""
    mins = [min(v[i] for v in verts) for i in range(3)]
    maxs = [max(v[i] for v in verts) for i in range(3)]
    c = [(mins[i] + maxs[i]) / 2 for i in range(3)]
    s = RADIUS / max(math.dist(v, c) for v in verts)
    return [tuple((v[i] - c[i]) * s for i in range(3)) for v in verts], c, s


# ---------------------------------------------------------------- scene + export

def add_mesh(scene, name, verts, edges, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, edges, faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def main(out_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for name, build in FORMS:
        result = build()
        verts, edges = result[0], result[1]
        extras = result[2] if len(result) > 2 else {}
        verts, c, s = normalise(verts)
        add_mesh(scene, name, verts, edges, [])
        print(f"{name}: {len(verts)} verts, {len(edges)} edges")
        fit = lambda p: tuple((p[i] - c[i]) * s for i in range(3))  # same fit as its form
        for xname, value in extras.items():
            if xname.startswith("m_"):
                marker = bpy.data.objects.new(xname, None)
                marker.location = fit(value)
                scene.collection.objects.link(marker)
            else:
                fv, ff = value
                add_mesh(scene, xname, [fit(p) for p in fv], [], ff)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_mesh_edges=True,      # "Loose Edges" - keeps the wireframe lines
        use_mesh_vertices=False,
        export_materials="NONE",
        export_yup=True,
    )
    print("exported", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    main(os.path.join(here, "forms.glb"))
