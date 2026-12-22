"""Kestrel surface finishes. Run once on the assembled model before saving."""
import re
import bpy

mats = bpy.data.materials
ceramic, carbon, frame, glass, orange, cyan, alloy = (
    mats[f'{i:02} • {name}'] for i, name in enumerate(
        ('Glacier ceramic', 'Carbon elastomer', 'Titanium', 'Smoked sapphire',
         'Signal vermilion', 'Arc cyan', 'Alloy'), 1))
storm = mats['08 | Storm enamel']


def surface(mat, metal, rough, coat=0, gloss=.22):
    bs = mat.node_tree.nodes['Principled BSDF']
    mat.metallic, mat.roughness = metal, rough
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Coat Weight'].default_value = coat
    bs.inputs['Coat Roughness'].default_value = gloss
    return bs


def finish(mat, color, metal, rough, spread, scale, depth, contrast, chip=None, coat=0):
    # Reuse the per-object texture offset. The two endpoints bound the
    # roughness variation. Only coated parts have exposed substrate.
    nodes = mat.node_tree.nodes
    bs = surface(mat, metal, rough, coat)
    mat.diffuse_color = (*color, 1)
    stops = nodes['Color Ramp'].color_ramp.elements
    if chip is None and len(stops) == 3:
        stops.remove(stops[0])
    if chip is not None:
        stops[0].color = (*chip, 1)
    for stop, factor in zip(list(stops)[-2:], (1-contrast, 1+contrast)):
        stop.color = (*(c*factor for c in color), 1)
    remap = nodes['Map Range']
    remap.inputs['To Min'].default_value = rough-spread
    remap.inputs['To Max'].default_value = rough+spread
    if not bs.inputs['Roughness'].is_linked:
        mat.node_tree.links.new(remap.outputs[0], bs.inputs['Roughness'])
    grain = nodes['Noise Texture']
    grain.inputs['Scale'].default_value = scale
    grain.inputs['Detail'].default_value = 3
    bump = nodes['Bump']
    bump.inputs['Strength'].default_value = .23
    bump.inputs['Distance'].default_value = depth * .000001
    return bs


def variant(name, *args):
    mat = carbon.copy()
    mat.name = name
    finish(mat, *args)
    return mat


# Satin ceramic and painted inserts retain individual chips and edge wear.
finish(ceramic, (.60,.677,.702), 0,.32,.105, 1100,85,.065, (.105,.105,.10),.17)
paint = finish(orange, (.79,.066,.009), 0,.34,.09, 930,98,.065, (.09,.074,.06),.13)
paint.inputs['Specular IOR Level'].default_value = .34
surface(mats['09 | Bone enamel'], .04,.35,.12)
surface(storm, .42,.295,.18)
for metal in (frame, mats['Thorax | Cooling ribs']):
    finish(metal, (.105,.155,.195), .80,.395,.14, 800,174,.105)
finish(alloy, (.435,.477,.506), .93,.286,.11, 1150,78,.055)
finish(mats['Anodized blue | Abdominal inserts'], (.062,.118,.15), .81,.31,.085, 900,64,.06)

# Fixed hardware, polished rod stock and dark telescoping stages.
oxide = variant('Hardware | Black oxide', (.047,.062,.078), .83,.325,.095, 1150,85,.065)
chrome = variant('Hydraulics | Hard chrome', (.56,.60,.635), .98,.185,.055, 1400,28,.025)
slide = variant('Hydraulics | Burnished steel', (.15,.218,.255), .90,.245,.07, 1200,45,.04)
# Rubber does not expose a brown metal substrate.
for mat in (carbon, mats['Thorax | Reinforced rubber']):
    finish(mat, (.017,.023,.031), 0,.535,.095, 1100,115,.06)
for mat in (mats['Brow | Carbon seal'], mats['Limb | Compression seal']):
    finish(mat, (.011,.015,.021), 0,.625,.085, 1500,85,.045)
surface(mats['Bellows | Graphite rubber'], 0,.51)
grip = variant('Traction | Molded rubber', (.023,.027,.032), 0,.675,.12, 710,330,.095)
feed = variant('Coolant | Vermilion jacket', (.68,.061,.012), 0,.49,.105, 1150,125,.055)

# Preserve the HUD, light masks and brightness, including gray standby lenses.
# Reduce glare on the small readouts while keeping a clear visor reflection.
surface(mats['K07 | Sapphire HUD'], .12,.155,.38,.095)
surface(glass, 0,.205,.07,.17).inputs['Specular IOR Level'].default_value = .16
for mat in (cyan, mats['Status | Amber LED'], mats['Status | Unlit gray lens']):
    surface(mat, 0,.205,.09,.17).inputs['Specular IOR Level'].default_value = .21

for obj in bpy.context.scene.objects:
    name = re.sub(r'\.\d+$', '', obj.name)
    for slot in obj.material_slots:
        old = slot.material
        if old == alloy and name in ('Waist | Ram','Elbow drive shaft','Hamstring shaft','Achilles shaft'):
            slot.material = chrome
        elif old == frame and name.startswith(('Hamstring slide ', 'Elbow slide', 'Waist | Slide','Waist | Inner stage')):
            slot.material = slide
        elif old in (carbon, storm) and name in ('Heel brake','Split sole','Palm grip','Grip rib'):
            slot.material = grip
        elif old == orange and name == 'Coolant feed':
            slot.material = feed
        elif old == carbon and (name.endswith((' | Hex',' | Hinge eye',' | Bush',' | Journal',
                                              ' | Thrust washer','socket bolt',' | Socket axle'))
                                or name in ('Winch | Spindle','Winch','Rail lock','Elbow slide wiper')):
            slot.material = oxide
        elif old == glass and name == 'Winch':
            slot.material = oxide
        elif old == storm and name == 'Lift | Mount bolt':
            slot.material = oxide
