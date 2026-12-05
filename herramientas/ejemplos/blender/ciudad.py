"""Blender + Freestyle: ciudad de bloques en perspectiva, exportada a SVG de líneas.
uso: blender -b -P ciudad.py -- salida_sin_extension"""
import bpy, random, math, sys, addon_utils
out = sys.argv[sys.argv.index("--") + 1]
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for i in range(-6, 7):
    for j in range(-6, 7):
        if random.random() < 0.15:
            continue
        h = random.choice([1, 1, 2, 3, 5, 8]) * (1.6 if abs(i) + abs(j) < 4 else 1)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 1.5, j * 1.5, h / 2))
        bpy.context.object.scale = (1, 1, h)
bpy.ops.mesh.primitive_plane_add(size=22, location=(0, 0, 0))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam); sc.camera = cam
cam.location = (26, -26, 22)
cam.rotation_euler = (math.radians(60), 0, math.radians(45))
cam.data.lens = 38
sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.cycles.use_denoising = False
bpy.context.view_layer.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 1240, 1754
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.0
addon_utils.enable("render_freestyle_svg", default_set=True)
sc.svg_export.use_svg_export = True
sc.svg_export.mode = "FRAME"
fs = bpy.context.view_layer.freestyle_settings
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("lineas")
ls.linestyle = bpy.data.linestyles.new("trazo")
ls.linestyle.color = (0.07, 0.07, 0.07); ls.linestyle.thickness = 1.0
ls.select_by_visibility = True; ls.visibility = "VISIBLE"      # solo aristas visibles (sin líneas ocultas)
ls.select_crease = True; ls.select_silhouette = True; ls.select_border = True
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
