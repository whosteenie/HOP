"""Apply a palette to the open material-pass Kestrel scene with apply_palette(name)."""
import bpy

# Ceramic, frame, barrel enamel, painted accents, optics, status lights (sRGB).
palettes = {
    'Nightfall': ('343945','525E72','222A36','CBFF38','B7FF38','FCFFAC'),
    'Rescue': ('C22E22','464953','2E3641','FFF0CD','54E8FF','FFAE38'),
    'Ranger': ('798158','47483D','343D32','E09B39','FFB339','F5762F'),
    'Cobalt': ('2059BE','384B65','162D5C','FFB317','74EDFF','FFE06A'),
    'Orchid': ('C6ACDB','55466B','362743','E63575','FF4699','77F9F2'),
}

def linear(code):
    def channel(v):
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return tuple(channel(v/255) for v in bytes.fromhex(code))

def apply_palette(name):
    shell, frame, enamel, accent, optic, status = map(linear, palettes[name])
    def tint(key, rgb, contrast=0, strength=1):
        mat=bpy.data.materials[key]
        rgb=tuple(x*strength for x in rgb)
        mat.diffuse_color=(*rgb,1)
        nodes=mat.node_tree.nodes
        if contrast:
            stops=list(nodes['Color Ramp'].color_ramp.elements)[-2:]
            for stop,k in zip(stops,(1-contrast,1+contrast)):
                stop.color=(*(x*k for x in rgb),1)
        else:
            nodes['Principled BSDF'].inputs['Base Color'].default_value=(*rgb,1)
    tint('01 • Glacier ceramic', shell, .065)
    tint('09 | Bone enamel', shell, strength=.72)
    for key in ('03 • Titanium','Thorax | Cooling ribs'):
        tint(key,frame,.105)
    tint('08 | Storm enamel',enamel)
    tint('Anodized blue | Abdominal inserts',enamel,.06)
    tint('Hydraulics | Burnished steel',frame,.04,1.4)
    tint('05 • Signal vermilion',accent,.065)
    tint('Coolant | Vermilion jacket',accent,.055,.82)
    for key,shade in [('06 • Arc cyan',optic),('K07 | Sapphire HUD',optic),('Status | Amber LED',status)]:
        if key!='K07 | Sapphire HUD':
            tint(key,shade)
        bpy.data.materials[key].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*shade,1)
    bpy.context.view_layer.update()
