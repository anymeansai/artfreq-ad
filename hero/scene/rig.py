"""Render settings, the camera and the studio lights."""
import math, bpy
from mathutils import Vector
from geo import link


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def render_setup(sc, scale=1.0, samples=48, fps=30, blur=True, res=(1080, 1920)):
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = res; r.resolution_percentage = round(scale * 100); r.fps = fps
    c = sc.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.adaptive_min_samples = min(16, samples)
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'
    c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 12; c.volume_bounces = 0
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .5
    c.use_light_tree = True; c.seed = 7
    r.use_motion_blur = blur; r.motion_blur_shutter = .5
    r.use_persistent_data = True
    r.image_settings.media_type = 'IMAGE' if hasattr(r.image_settings, 'media_type') else None
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.35, .45, .7, 1); bg.inputs[1].default_value = .006


def aim(ob, target, roll=0.0):
    d = Vector(target) - ob.location
    q = d.to_track_quat('-Z', 'Y'); ob.rotation_mode = 'QUATERNION'
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), roll)
    ob.rotation_quaternion = q


def camera(sc, loc, target, lens=50, focus=None, fstop=2.8, roll=0.0, blades=0):
    cam = bpy.data.cameras.new('cam'); ob = link(bpy.data.objects.new('cam', cam)); ob.location = loc; aim(ob, target, roll)
    cam.lens = lens; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.sensor_width = 24; cam.clip_start = .005; cam.clip_end = 200
    if fstop:
        cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop; cam.dof.aperture_blades = blades
        cam.dof.focus_distance = (Vector(focus if focus is not None else target) - ob.location).length
    sc.camera = ob; return ob


def strip(name, loc, target, size, power, color=(1, 1, 1), spread=180, visible=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color; l.spread = math.radians(spread)
    o = link(bpy.data.objects.new(name, l)); o.location = loc; aim(o, target); o.visible_camera = visible
    return o
