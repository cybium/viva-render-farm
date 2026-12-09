"""Render the professor face test frame by frame (no keyframes; values set per frame).
usage: blender -b prof_mehta_facetest.blend --python face_anim.py -- <mode expr|line> <outdir> <f0> <f1> [lips.json] [perf.json]
"""
import bpy, sys, os, json, math, random
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]
MODE, OUT, F0, F1 = a[0], a[1], int(a[2]), int(a[3])
LIPS = json.load(open(a[4])) if len(a) > 4 and a[4] != '-' else None
PERF = json.load(open(a[5])) if len(a) > 5 else None
os.makedirs(OUT, exist_ok=True)
FPS = 24
sc = bpy.context.scene
if os.environ.get('VIVA_ENGINE', 'EEVEE') == 'CYCLES':
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('VIVA_SAMPLES', '48'))
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling = True
    sc.render.threads_mode = 'AUTO'
else:
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 720, 900
sc.render.image_settings.file_format = 'PNG'
sc.render.fps = FPS
for n in ('Books', 'Right shelf books', 'Register', 'Desk lamp', 'Bookcase', 'Right bookcase'):
    o = bpy.data.objects.get(n)
    if o: o.hide_render = True
rig = bpy.data.objects['Professor_Rig']
meshes = [o for o in rig.children if o.type == 'MESH' and o.data.shape_keys]
KEYS = sorted({kb.name for o in meshes for kb in o.data.shape_keys.key_blocks if kb.name.startswith(('fu_', 'viseme_')) or kb.name in ('look_left', 'look_right', 'look_up', 'look_down', 'blink_left', 'blink_right', 'viva_brow_skeptical')})
def apply(vals):
    for o in meshes:
        kbs = o.data.shape_keys.key_blocks
        for k in KEYS:
            if k in kbs:
                kbs[k].slider_max = 2.0
                kbs[k].value = max(0.0, min(2.0, vals.get(k, 0.0)))
head = rig.pose.bones['head']; neck = rig.pose.bones['neck_01']
for b in (head, neck): b.rotation_mode = 'XYZ'
def pose(pitch, yaw, roll):  # degrees; split between neck and head
    r = [math.radians(v) for v in (pitch, yaw, roll)]
    neck.rotation_euler = Euler((r[0] * 0.4, r[1] * 0.4, r[2] * 0.4))
    head.rotation_euler = Euler((r[0] * 0.6, r[1] * 0.6, r[2] * 0.6))

# camera: head & shoulders, slight 3/4
hh = rig.matrix_world @ head.head; ht = rig.matrix_world @ head.tail
c = hh + (ht - hh) * 0.30
fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
side = rig.matrix_world.to_3x3() @ Vector((1, 0, 0))
cam = bpy.data.objects.new('FaceCam', bpy.data.cameras.new('FaceCam')); cam.data.lens = 70
sc.collection.objects.link(cam); sc.camera = cam
pos = c + fwd * 0.95 + side * 0.18 + Vector((0, 0, 0.02))
cam.location = pos; cam.rotation_euler = (c - pos + Vector((0, 0, -0.03))).to_track_quat('-Z', 'Y').to_euler()

EXPR = {
 'NEUTRAL': ({'fu_browInnerUp': 0.1}, (0, 0, 0)),
 'SKEPTICAL': ({'fu_browOuterUpLeft': 1.8, 'fu_browDownRight': 1.1, 'fu_eyeSquintRight': 0.6, 'fu_eyeWideLeft': 0.4, 'fu_mouthPressLeft': 0.5, 'fu_mouthLeft': 0.35, 'look_up': 0.1}, (8, -6, 7)),
 'STERN': ({'fu_browDownLeft': 1.4, 'fu_browDownRight': 1.4, 'fu_eyeSquintLeft': 0.45, 'fu_eyeSquintRight': 0.45, 'fu_mouthPressLeft': 0.8, 'fu_mouthPressRight': 0.8, 'fu_mouthFrownLeft': 0.35, 'fu_mouthFrownRight': 0.35, 'fu_jawForward': 0.2}, (7, 0, 0)),
 'AMUSED SMIRK': ({'fu_mouthSmileLeft': 1.3, 'fu_cheekSquintLeft': 0.5, 'fu_eyeSquintLeft': 0.35, 'fu_eyeSquintRight': 0.2, 'fu_browOuterUpRight': 0.35, 'fu_mouthDimpleLeft': 0.3}, (-2, 5, -4)),
 'LAUGH': ({'fu_jawOpen': 0.5, 'fu_mouthSmileLeft': 1.3, 'fu_mouthSmileRight': 1.3, 'fu_cheekSquintLeft': 1.2, 'fu_cheekSquintRight': 1.2, 'fu_eyeSquintLeft': 1.0, 'fu_eyeSquintRight': 1.0, 'fu_browInnerUp': 0.3, 'fu_mouthStretchLeft': 0.2, 'fu_mouthStretchRight': 0.2}, (-9, 0, 3)),
 'SHOCKED': ({'fu_browInnerUp': 1.0, 'fu_browOuterUpLeft': 1.0, 'fu_browOuterUpRight': 1.0, 'fu_eyeWideLeft': 1.0, 'fu_eyeWideRight': 1.0, 'fu_jawOpen': 0.5, 'fu_mouthFunnel': 0.3}, (-6, 0, 0)),
 'CONTEMPT': ({'fu_noseSneerLeft': 0.85, 'fu_mouthUpperUpLeft': 0.7, 'fu_mouthSmileLeft': 0.25, 'fu_browDownLeft': 0.5, 'fu_eyeSquintLeft': 0.45, 'fu_mouthPressRight': 0.3}, (3, -7, -3)),
 'EXASPERATED': ({'look_up': 0.55, 'fu_browInnerUp': 0.85, 'fu_mouthShrugUpper': 0.55, 'fu_mouthShrugLower': 0.4, 'fu_mouthPucker': 0.25, 'fu_eyeBlinkLeft': 0.12, 'fu_eyeBlinkRight': 0.12}, (-8, 3, 6)),
}
ORDER = list(EXPR)
HOLD = 58; TRANS = 10  # frames per expression slot, transition frames
def smooth(k): k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)
def mix(a_, b_, k):
    keys = set(a_) | set(b_); return {x: a_.get(x, 0) * (1 - k) + b_.get(x, 0) * k for x in keys}
random.seed(4)
BLINKS = set()
def add_blink(f): 
    for i, w in enumerate((0.5, 1.0, 1.0, 0.6, 0.25)): BLINKS.add((f + i, w))
def blink_at(f): return max([w for ff, w in BLINKS if ff == f], default=0.0)

def expr_state(f):
    i = min(f // HOLD, len(ORDER) - 1); local = f - i * HOLD
    cur, cp = EXPR[ORDER[i]]
    if i > 0 and local < TRANS:
        prev, pp = EXPR[ORDER[i - 1]]; k = smooth(local / TRANS)
        vals = mix(prev, cur, k); p = tuple(pp[j] * (1 - k) + cp[j] * k for j in range(3))
    else:
        vals, p = dict(cur), cp
    return ORDER[i], vals, p

if MODE == 'expr':
    for i in range(len(ORDER)):
        if ORDER[i] not in ('LAUGH', 'EXASPERATED'): add_blink(i * HOLD + 34)
    total = HOLD * len(ORDER)
    labels = {}
    for f in range(F0, min(F1, total)):
        name, vals, p = expr_state(f)
        t = f / FPS
        b = blink_at(f)
        if b: vals['fu_eyeBlinkLeft'] = max(vals.get('fu_eyeBlinkLeft', 0), b); vals['fu_eyeBlinkRight'] = max(vals.get('fu_eyeBlinkRight', 0), b)
        apply(vals)
        pose(p[0] + 0.8 * math.sin(t * 1.7), p[1] + 0.6 * math.sin(t * 1.1 + 1), p[2] + 0.5 * math.sin(t * 0.9 + 2))
        sc.render.filepath = os.path.join(OUT, f'f{f:05d}.png')
        bpy.ops.render.render(write_still=True)
        labels[f] = name
    json.dump(labels, open(os.path.join(OUT, f'labels_{F0}_{F1}.json'), 'w'))
elif MODE == 'line':
    frames = LIPS['frames']; n = len(frames)
    # performance: list of {t0, t1, expr, w} segments layered under the lips + head beats
    segs = PERF['segments'] if PERF else []
    beats = PERF.get('beats', []) if PERF else []
    for bt in PERF.get('blinks', []) if PERF else []: add_blink(int(bt * FPS))
    for f in range(F0, min(F1, n)):
        t = f / FPS
        base = {}; p = [0.0, 0.0, 0.0]
        for s in segs:
            k = smooth((t - s['t0']) / 0.25) * smooth((s['t1'] - t) / 0.3)
            if k <= 0: continue
            ev, ep = EXPR[s['expr']]
            w = s.get('w', 1.0) * k
            for x, v in ev.items():
                if x == 'fu_jawOpen': continue  # jaw belongs to the lips track
                base[x] = max(base.get(x, 0), v * w)
            for j in range(3): p[j] += ep[j] * w
        for bt in beats:  # nod on stressed words
            d = t - bt['t']
            if -0.15 < d < 0.35: p[0] += bt.get('amp', 4) * math.sin(math.pi * (d + 0.15) / 0.5)
        fr = frames[f]
        # mouth: visemes override mouth shapes from expressions proportionally to speech activity
        speak = min(1.0, sum(fr.get(v, 0) for v in fr if v != 'jaw'))
        for x in list(base):
            if x.startswith('fu_mouth') and 'Smile' not in x: base[x] *= (1 - 0.8 * speak)
        for v, wv in fr.items():
            if v == 'jaw': base['fu_jawOpen'] = max(base.get('fu_jawOpen', 0), wv)
            else: base['viseme_' + v] = wv
        b = blink_at(f)
        if b: base['fu_eyeBlinkLeft'] = max(base.get('fu_eyeBlinkLeft', 0), b); base['fu_eyeBlinkRight'] = max(base.get('fu_eyeBlinkRight', 0), b)
        apply(base)
        pose(p[0] + 0.7 * math.sin(t * 1.6), p[1] + 0.6 * math.sin(t * 1.05 + 1), p[2] + 0.5 * math.sin(t * 0.8 + 2))
        sc.render.filepath = os.path.join(OUT, f'f{f:05d}.png')
        bpy.ops.render.render(write_still=True)
print('DONE', MODE, F0, F1)
