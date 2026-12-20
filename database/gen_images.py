"""
Generate distinct, attractive SVG product images for Clay Cart.
Each product gets a unique illustration matching its type.
Run: python database/gen_images.py
"""
import os, re

OUT = os.path.join(os.path.dirname(__file__), "..", "static", "images", "catalogue")
os.makedirs(OUT, exist_ok=True)

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

# ── Colour palettes ────────────────────────────────────────────────────────────
T = {  # terracotta family
    "bg":"#FDF0E8","bg2":"#F5DEC8","body":"#C8622A","body2":"#A04818","shine":"#E8926A",
    "dark":"#6B2E0A","accent":"#D4875A","label":"#5A2D0C","lid":"#B05520","floor":"#E8C8A8"
}
B = {  # black clay
    "bg":"#E8E0D8","bg2":"#D0C8BC","body":"#2A2420","body2":"#1A1410","shine":"#504840",
    "dark":"#0A0806","accent":"#403830","label":"#1A1410","lid":"#352C24","floor":"#C8C0B0"
}
BL = {  # blue pottery
    "bg":"#E8F0F8","bg2":"#C8DCF0","body":"#2860A8","body2":"#1A4888","shine":"#5890D0",
    "dark":"#102848","accent":"#4878C0","label":"#102848","lid":"#2060B0","floor":"#B8D0E8"
}
G = {  # golden/ochre
    "bg":"#FBF2E0","bg2":"#F0DEB8","body":"#C89028","body2":"#A07010","shine":"#E0B840",
    "dark":"#604808","accent":"#D0A030","label":"#503808","lid":"#B88020","floor":"#E8D098"
}
GR = {  # green (plants/decor)
    "bg":"#EAF4EA","bg2":"#C8E8C8","body":"#386828","body2":"#285018","shine":"#60A048",
    "dark":"#183808","accent":"#509038","label":"#1A3808","lid":"#408030","floor":"#B8DCA8"
}

def rect(x,y,w,h,rx=0,**kw):
    s = " ".join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {s}/>'

def path(d,**kw):
    s = " ".join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<path d="{d}" {s}/>'

def circle(cx,cy,r,**kw):
    s = " ".join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" {s}/>'

def ellipse(cx,cy,rx,ry,**kw):
    s = " ".join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" {s}/>'

def text_lines(name, c):
    words = name.split(); lines=[]; cur=""
    for w in words:
        if len(cur)+len(w)+1 <= 20: cur=(cur+" "+w).strip()
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    lines=lines[:3]
    out=""
    for i,l in enumerate(lines):
        y=252+i*14
        out+=f'<text x="120" y="{y}" text-anchor="middle" font-family="Georgia,serif" font-size="11" font-weight="600" fill="{c["label"]}">{l}</text>'
    return out

def wrap(body, name, c, extra_defs=""):
    label_bg = f'<rect x="16" y="237" width="208" height="50" rx="8" fill="white" opacity="0.75"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 290" width="480" height="580">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{c["bg"]}"/>
    <stop offset="100%" stop-color="{c["bg2"]}"/>
  </linearGradient>
  <radialGradient id="shine" cx="30%" cy="25%" r="65%">
    <stop offset="0%" stop-color="white" stop-opacity="0.45"/>
    <stop offset="100%" stop-color="white" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="body_g" cx="35%" cy="30%" r="70%">
    <stop offset="0%" stop-color="{c["shine"]}"/>
    <stop offset="55%" stop-color="{c["body"]}"/>
    <stop offset="100%" stop-color="{c["body2"]}"/>
  </radialGradient>
  {extra_defs}
</defs>
<rect width="240" height="290" fill="url(#bg)"/>
{body}
{label_bg}
{text_lines(name,c)}
</svg>'''

# ── Shape builders ─────────────────────────────────────────────────────────────

def handi(c, bands=3, lid=True, wide=False):
    w = 72 if wide else 62
    body = f'''
  <!-- shadow -->
  {ellipse(120,218,w-10,8,fill=c["dark"],opacity="0.18")}
  <!-- body -->
  <path d="M {120-w},215 Q {120-w-10},170 {120-w+5},130 Q {120-w+15},75 120,68 Q {120+w-15},75 {120+w-5},130 Q {120+w+10},170 {120+w},215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M {120-w},215 Q {120-w-10},170 {120-w+5},130 Q {120-w+15},75 120,68 Q {120+w-15},75 {120+w-5},130 Q {120+w+10},170 {120+w},215 Z"
    fill="url(#shine)"/>'''
    if lid:
        body += f'''
  <!-- lid -->
  <path d="M {120-w+8},72 Q 120,45 {120+w-8},72 Q {120+w-15},82 120,85 Q {120-w+15},82 {120-w+8},72 Z"
    fill="{c["lid"]}" stroke="{c["dark"]}" stroke-width="1"/>
  <!-- knob -->
  {ellipse(120,45,10,5,fill=c["accent"])}
  {ellipse(120,43,8,4,fill=c["shine"])}'''
    # bands
    for i in range(bands):
        y = 110 + i*28
        body += f'\n  <path d="M {120-w+5+i*2},{y} Q 120,{y+5} {120+w-5-i*2},{y}" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'
    return body

def matka(c, size=1.0, painted=False):
    r = int(68*size); ry = int(72*size)
    cx,cy = 120, 148
    body = f'''
  {ellipse(cx,cy+70,r-15,10,fill=c["dark"],opacity="0.15")}
  {ellipse(cx,cy,r,ry,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1.2")}
  {ellipse(cx,cy,r,ry,fill="url(#shine)")}'''
    if painted:
        for ang in [0,60,120,180,240,300]:
            import math
            x = cx + int((r-10)*math.cos(math.radians(ang)))
            y = cy + int((ry//2)*math.sin(math.radians(ang)))
            body += f'\n  {circle(x,y,5,fill=c["accent"],opacity="0.5")}'
    # neck
    body += f'''
  {rect(cx-15,cy-ry-18,30,20,rx=5,fill=c["lid"])}
  {ellipse(cx,cy-ry-18,18,6,fill=c["accent"])}
  {ellipse(cx,cy-ry-36,12,5,fill=c["body"])}'''
    return body

def surahi(c):
    return f'''
  {ellipse(120,210,18,8,fill=c["dark"],opacity="0.15")}
  <!-- slender neck -->
  <path d="M 108,210 Q 106,180 104,155 Q 96,130 100,100 Q 105,65 120,58 Q 135,65 140,100 Q 144,130 136,155 Q 134,180 132,210 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 108,210 Q 106,180 104,155 Q 96,130 100,100 Q 105,65 120,58 Q 135,65 140,100 Q 144,130 136,155 Q 134,180 132,210 Z"
    fill="url(#shine)"/>
  <!-- lip -->
  {ellipse(120,58,22,8,fill=c["accent"])}
  {ellipse(120,55,14,4,fill=c["shine"])}
  <!-- band -->
  <path d="M 103,155 Q 120,160 137,155" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'''

def diya(c, petals=False):
    body = f'''
  {ellipse(120,210,45,12,fill=c["dark"],opacity="0.15")}
  <!-- diya base -->
  <path d="M 75,195 Q 72,175 80,160 Q 92,145 120,142 Q 148,145 160,160 Q 168,175 165,195 Q 148,205 120,208 Q 92,205 75,195 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 75,195 Q 72,175 80,160 Q 92,145 120,142 Q 148,145 160,160 Q 168,175 165,195 Q 148,205 120,208 Q 92,205 75,195 Z"
    fill="url(#shine)"/>
  <!-- wick -->
  <path d="M 120,142 L 118,118 Q 119,110 120,100" stroke="#C8A020" stroke-width="2.5" fill="none"/>
  <!-- flame -->
  <path d="M 120,100 Q 114,88 116,78 Q 118,68 120,62 Q 122,68 124,78 Q 126,88 120,100 Z" fill="#FFB020" opacity="0.95"/>
  <path d="M 120,96 Q 117,88 118,80 Q 119,74 120,70 Q 121,74 122,80 Q 123,88 120,96 Z" fill="#FFF080"/>
  <!-- oil -->
  {ellipse(120,172,30,8,fill=c["accent"],opacity="0.4")}'''
    if petals:
        for a,r in [(270,38),(330,32),(30,32),(90,32),(150,32),(210,32)]:
            import math
            x = 120+int(r*math.cos(math.radians(a)))
            y = 172+int(14*math.sin(math.radians(a)))
            body += f'\n  {ellipse(x,y,10,5,fill=c["accent"],opacity="0.6",transform=f"rotate({a-90},{x},{y})")}'
    return body

def diya_set(c, count=3):
    body = f'{ellipse(120,215,65,12,fill=c["dark"],opacity="0.14")}'
    positions = [(80,195),(120,188),(160,195)] if count==3 else [(70,195),(105,190),(140,190),(175,195)]
    for i,(x,y) in enumerate(positions[:count]):
        s = 0.75 if i%2==0 else 0.85
        body += f'''
  <path d="M {x-int(28*s)},{y} Q {x-int(30*s)},{y-int(15*s)} {x-int(20*s)},{y-int(25*s)} Q {x},{y-int(28*s)} {x+int(20*s)},{y-int(25*s)} Q {x+int(30*s)},{y-int(15*s)} {x+int(28*s)},{y} Q {x+int(18*s)},{y+int(8*s)} {x},{y+int(10*s)} Q {x-int(18*s)},{y+int(8*s)} {x-int(28*s)},{y} Z"
    fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  <path d="M {x},{y-int(28*s)} L {x-3},{y-int(50*s)} Q {x},{y-int(60*s)} {x+3},{y-int(50*s)} Z" fill="#C8A020"/>
  <path d="M {x},{y-int(60*s)} Q {x-4},{y-int(70*s)} {x},{y-int(76*s)} Q {x+4},{y-int(70*s)} {x},{y-int(60*s)} Z" fill="#FFB020" opacity="0.9"/>'''
    return body

def kulhad(c):
    return f'''
  {ellipse(120,218,30,8,fill=c["dark"],opacity="0.15")}
  <!-- tapered cup -->
  <path d="M 92,215 Q 90,185 95,165 Q 100,145 108,138 L 132,138 Q 140,145 145,165 Q 150,185 148,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 92,215 Q 90,185 95,165 Q 100,145 108,138 L 132,138 Q 140,145 145,165 Q 150,185 148,215 Z"
    fill="url(#shine)"/>
  <!-- rim -->
  {ellipse(120,138,24,7,fill=c["accent"])}
  <!-- tea inside -->
  {ellipse(120,142,20,5,fill="#A05828",opacity="0.6")}
  <!-- steam -->
  <path d="M 112,130 Q 108,118 112,106" stroke="white" stroke-width="1.5" fill="none" opacity="0.5"/>
  <path d="M 120,128 Q 116,116 120,104" stroke="white" stroke-width="1.5" fill="none" opacity="0.5"/>
  <path d="M 128,130 Q 124,118 128,106" stroke="white" stroke-width="1.5" fill="none" opacity="0.5"/>
  <!-- band -->
  <path d="M 94,175 Q 120,180 146,175" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'''

def kulhad_set(c, n=3):
    body = f'{ellipse(120,220,65,10,fill=c["dark"],opacity="0.12")}'
    xs = [80,120,160] if n==3 else [70,105,140,175]
    for x in xs[:n]:
        body += f'''
  <path d="M {x-18},215 Q {x-19},195 {x-16},182 Q {x-12},170 {x-8},165 L {x+8},165 Q {x+12},170 {x+16},182 Q {x+19},195 {x+18},215 Z"
    fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  {ellipse(x,165,10,4,fill=c["accent"])}'''
    return body

def tawa(c):
    return f'''
  {ellipse(120,195,70,12,fill=c["dark"],opacity="0.15")}
  <!-- flat tawa -->
  {ellipse(120,180,70,18,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1.5")}
  {ellipse(120,180,70,18,fill="url(#shine)")}
  <!-- surface texture -->
  {ellipse(120,178,55,13,fill="none",stroke=c["accent"],stroke_width="1",opacity="0.4")}
  {ellipse(120,178,38,9,fill="none",stroke=c["accent"],stroke_width="1",opacity="0.4")}
  <!-- handle -->
  <path d="M 190,180 Q 205,178 215,175 Q 215,185 205,183 Q 198,183 190,185 Z"
    fill="{c["lid"]}" stroke="{c["dark"]}" stroke-width="1"/>'''

def bowl(c, deep=False):
    h = 55 if deep else 35
    return f'''
  {ellipse(120,210,58,10,fill=c["dark"],opacity="0.15")}
  <path d="M 62,195 Q 60,175 70,160 Q 85,{210-h} 120,{208-h} Q 155,{210-h} 170,160 Q 180,175 178,195 Q 155,210 120,214 Q 85,210 62,195 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 62,195 Q 60,175 70,160 Q 85,{210-h} 120,{208-h} Q 155,{210-h} 170,160 Q 180,175 178,195 Q 155,210 120,214 Q 85,210 62,195 Z"
    fill="url(#shine)"/>
  {ellipse(120,159,55,12,fill=c["accent"],opacity="0.35")}'''

def vase(c, tall=False):
    h = 160 if tall else 140
    return f'''
  {ellipse(120,218,30,8,fill=c["dark"],opacity="0.15")}
  <!-- vase body -->
  <path d="M 95,215 Q 85,185 88,160 Q 72,138 75,108 Q 80,70 120,62 Q 160,70 165,108 Q 168,138 152,160 Q 155,185 145,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 95,215 Q 85,185 88,160 Q 72,138 75,108 Q 80,70 120,62 Q 160,70 165,108 Q 168,138 152,160 Q 155,185 145,215 Z"
    fill="url(#shine)"/>
  <!-- lip -->
  {ellipse(120,62,28,8,fill=c["accent"])}
  <!-- band -->
  <path d="M 88,160 Q 120,166 152,160" stroke="{c["dark"]}" stroke-width="1.8" fill="none" opacity="0.4"/>
  <path d="M 82,135 Q 120,142 158,135" stroke="{c["dark"]}" stroke-width="1.2" fill="none" opacity="0.3"/>'''

def planter(c):
    return f'''
  {ellipse(120,220,52,10,fill=c["dark"],opacity="0.14")}
  <!-- tapered planter -->
  <path d="M 68,215 Q 65,185 70,165 Q 78,145 90,138 L 150,138 Q 162,145 170,165 Q 175,185 172,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 68,215 Q 65,185 70,165 Q 78,145 90,138 L 150,138 Q 162,145 170,165 Q 175,185 172,215 Z"
    fill="url(#shine)"/>
  <!-- rim -->
  {ellipse(120,138,38,10,fill=c["accent"])}
  <!-- soil -->
  {ellipse(120,142,33,8,fill="#6B3A1F",opacity="0.7")}
  <!-- plant leaves -->
  <path d="M 120,130 Q 105,110 100,90 Q 115,100 120,118" fill="{c["body"]}" opacity="0.8"/>
  <path d="M 120,130 Q 135,108 142,88 Q 127,100 120,118" fill="{c["body"]}" opacity="0.8"/>
  <path d="M 120,130 Q 118,105 120,88" stroke="{c["body2"]}" stroke-width="1.5" fill="none"/>'''

def kalash(c):
    return f'''
  {ellipse(120,218,35,9,fill=c["dark"],opacity="0.15")}
  <!-- body -->
  <path d="M 85,215 Q 78,185 82,155 Q 70,130 72,100 Q 76,68 120,60 Q 164,68 168,100 Q 170,130 158,155 Q 162,185 155,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 85,215 Q 78,185 82,155 Q 70,130 72,100 Q 76,68 120,60 Q 164,68 168,100 Q 170,130 158,155 Q 162,185 155,215 Z"
    fill="url(#shine)"/>
  <!-- neck ring -->
  {ellipse(120,155,40,8,fill=c["lid"])}
  <!-- mouth -->
  {ellipse(120,105,28,10,fill=c["accent"])}
  <!-- coconut top -->
  {ellipse(120,95,16,10,fill="#8B6020")}
  <!-- mango leaves -->
  <path d="M 110,100 Q 100,82 105,70 Q 112,78 112,92" fill="#388020" opacity="0.85"/>
  <path d="M 120,98 Q 118,78 120,66 Q 122,78 120,98" fill="#388020" opacity="0.85"/>
  <path d="M 130,100 Q 140,82 135,70 Q 128,78 128,92" fill="#388020" opacity="0.85"/>
  <!-- band -->
  <path d="M 76,170 Q 120,177 164,170" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'''

def gullak(c):
    return f'''
  {ellipse(120,218,42,10,fill=c["dark"],opacity="0.15")}
  <!-- round piggy body -->
  {ellipse(120,165,52,55,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1.2")}
  {ellipse(120,165,52,55,fill="url(#shine)")}
  <!-- coin slot -->
  {rect(112,112,16,4,rx=2,fill=c["dark"])}
  <!-- snout -->
  {ellipse(120,195,16,10,fill=c["accent"])}
  {circle(116,193,3,fill=c["dark"],opacity="0.5")}
  {circle(124,193,3,fill=c["dark"],opacity="0.5")}
  <!-- eyes -->
  {circle(104,155,5,fill="white")} {circle(105,155,3,fill=c["dark"])}
  {circle(136,155,5,fill="white")} {circle(137,155,3,fill=c["dark"])}
  <!-- ears -->
  <path d="M 90,135 Q 82,118 92,110 Q 100,118 95,135 Z" fill="{c["accent"]}"/>
  <path d="M 150,135 Q 158,118 148,110 Q 140,118 145,135 Z" fill="{c["accent"]}"/>'''

def havan_kund(c):
    return f'''
  {ellipse(120,220,52,10,fill=c["dark"],opacity="0.14")}
  <!-- square base -->
  <path d="M 68,215 L 68,145 Q 68,135 78,132 L 162,132 Q 172,135 172,145 L 172,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.5"/>
  <path d="M 68,215 L 68,145 Q 68,135 78,132 L 162,132 Q 172,135 172,145 L 172,215 Z"
    fill="url(#shine)"/>
  <!-- steps pattern -->
  {rect(72,155,96,2,fill=c["dark"],opacity="0.2")}
  {rect(72,175,96,2,fill=c["dark"],opacity="0.2")}
  {rect(72,195,96,2,fill=c["dark"],opacity="0.2")}
  <!-- fire inside -->
  <path d="M 120,132 Q 110,115 112,98 Q 118,88 120,80 Q 122,88 128,98 Q 130,115 120,132 Z" fill="#E84020" opacity="0.9"/>
  <path d="M 120,128 Q 114,115 116,102 Q 119,94 120,88 Q 121,94 124,102 Q 126,115 120,128 Z" fill="#FFB020"/>
  <path d="M 120,124 Q 118,114 119,106 Q 120,100 120,96 Q 120,100 121,106 Q 122,114 120,124 Z" fill="#FFEE80"/>
  <!-- decorative border -->
  <rect x="68" y="132" width="104" height="8" rx="2" fill="{c["accent"]}" opacity="0.5"/>'''

def chulah(c):
    return f'''
  {ellipse(120,220,55,10,fill=c["dark"],opacity="0.14")}
  <!-- arch body -->
  <path d="M 65,215 Q 63,185 65,165 Q 68,148 80,140 L 160,140 Q 172,148 175,165 Q 177,185 175,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.5"/>
  <path d="M 65,215 Q 63,185 65,165 Q 68,148 80,140 L 160,140 Q 172,148 175,165 Q 177,185 175,215 Z"
    fill="url(#shine)"/>
  <!-- arch opening -->
  <path d="M 92,215 Q 90,185 95,170 Q 100,155 120,152 Q 140,155 145,170 Q 150,185 148,215 Z"
    fill="{c["dark"]}" opacity="0.8"/>
  <!-- fire -->
  <path d="M 120,152 Q 112,138 114,124 Q 118,114 120,108 Q 122,114 126,124 Q 128,138 120,152 Z" fill="#E84020" opacity="0.85"/>
  <path d="M 120,148 Q 115,136 117,126 Q 119,118 120,114 Q 121,118 123,126 Q 125,136 120,148 Z" fill="#FFB020"/>
  <!-- top openings -->
  {ellipse(90,140,14,6,fill=c["dark"],opacity="0.5")}
  {ellipse(150,140,14,6,fill=c["dark"],opacity="0.5")}'''

def jar(c, neck="tall"):
    if neck == "narrow":
        return f'''
  {ellipse(120,220,32,8,fill=c["dark"],opacity="0.14")}
  <path d="M 88,215 Q 84,185 86,160 Q 70,135 72,105 Q 76,65 120,56 Q 164,65 168,105 Q 170,135 154,160 Q 156,185 152,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 88,215 Q 84,185 86,160 Q 70,135 72,105 Q 76,65 120,56 Q 164,65 168,105 Q 170,135 154,160 Q 156,185 152,215 Z"
    fill="url(#shine)"/>
  {ellipse(120,56,16,6,fill=c["accent"])}
  <path d="M 86,160 Q 120,167 154,160" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'''
    else:
        return f'''
  {ellipse(120,218,42,9,fill=c["dark"],opacity="0.14")}
  <path d="M 78,215 Q 74,180 78,155 Q 72,130 75,100 Q 80,65 120,58 Q 160,65 165,100 Q 168,130 162,155 Q 166,180 162,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <path d="M 78,215 Q 74,180 78,155 Q 72,130 75,100 Q 80,65 120,58 Q 160,65 165,100 Q 168,130 162,155 Q 166,180 162,215 Z"
    fill="url(#shine)"/>
  <!-- lid -->
  <path d="M 82,62 Q 120,42 158,62 Q 150,74 120,78 Q 90,74 82,62 Z" fill="{c["lid"]}" stroke="{c["dark"]}" stroke-width="1"/>
  {ellipse(120,42,10,5,fill=c["accent"])}
  <path d="M 76,155 Q 120,163 164,155" stroke="{c["dark"]}" stroke-width="1.5" fill="none" opacity="0.35"/>'''

def candle_stand(c):
    return f'''
  {ellipse(120,220,30,8,fill=c["dark"],opacity="0.14")}
  <!-- base disc -->
  {ellipse(120,210,30,10,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1")}
  <!-- stem -->
  <rect x="114" y="150" width="12" height="62" rx="4" fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  <!-- cup top -->
  {ellipse(120,150,20,8,fill=c["accent"])}
  <path d="M 100,150 Q 100,138 120,135 Q 140,138 140,150" fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  <!-- candle -->
  <rect x="113" y="100" width="14" height="38" rx="3" fill="#FFF8E8"/>
  <!-- flame -->
  <path d="M 120,100 Q 115,90 117,80 Q 119,72 120,68 Q 121,72 123,80 Q 125,90 120,100 Z" fill="#FFB020"/>
  <path d="M 120,96 Q 118,88 119,82 Q 120,78 120,74 Q 120,78 121,82 Q 122,88 120,96 Z" fill="#FFF080"/>'''

def wall_panel(c):
    return f'''
  {rect(55,65,130,160,rx=8,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="2")}
  {rect(55,65,130,160,rx=8,fill="url(#shine)")}
  <!-- decorative pattern -->
  {ellipse(120,145,35,35,fill="none",stroke=c["accent"],stroke_width="2",opacity="0.5")}
  {ellipse(120,145,22,22,fill="none",stroke=c["accent"],stroke_width="1.5",opacity="0.4")}
  <!-- corner motifs -->
  {circle(70,80,8,fill=c["accent"],opacity="0.4")}
  {circle(170,80,8,fill=c["accent"],opacity="0.4")}
  {circle(70,210,8,fill=c["accent"],opacity="0.4")}
  {circle(170,210,8,fill=c["accent"],opacity="0.4")}
  <!-- lotus center -->
  <path d="M 120,145 Q 110,130 108,118 Q 118,124 120,135 Q 122,124 132,118 Q 130,130 120,145 Z"
    fill="{c["accent"]}" opacity="0.6"/>
  <path d="M 120,145 Q 103,142 94,133 Q 106,131 116,138 Q 110,126 112,114 Q 118,122 120,133 Z"
    fill="{c["accent"]}" opacity="0.5"/>
  <path d="M 120,145 Q 137,142 146,133 Q 134,131 124,138 Q 130,126 128,114 Q 122,122 120,133 Z"
    fill="{c["accent"]}" opacity="0.5"/>
  {circle(120,145,8,fill=c["accent"],opacity="0.6")}'''

def photo_frame(c):
    return f'''
  {rect(52,62,136,170,rx=10,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="2.5")}
  {rect(52,62,136,170,rx=10,fill="url(#shine)")}
  <!-- inner frame -->
  {rect(65,75,110,145,rx=6,fill=c["bg"],opacity="0.5",stroke=c["accent"],stroke_width="1.5")}
  <!-- photo area -->
  {rect(70,80,100,130,rx=4,fill="#E8E0D8")}
  <!-- sample photo content -->
  <path d="M 70,170 Q 90,145 110,155 Q 130,145 170,170 L 170,210 L 70,210 Z" fill="#A8C0A0" opacity="0.5"/>
  {circle(100,120,20,fill="#D0A878",opacity="0.4")}
  <!-- hanging hole -->
  {circle(120,68,5,fill=c["dark"],opacity="0.5")}
  <!-- texture border -->
  <path d="M 52,100 Q 65,97 65,100" stroke="{c["accent"]}" stroke-width="2" fill="none" opacity="0.4"/>
  <path d="M 52,130 Q 65,127 65,130" stroke="{c["accent"]}" stroke-width="2" fill="none" opacity="0.4"/>
  <path d="M 52,160 Q 65,157 65,160" stroke="{c["accent"]}" stroke-width="2" fill="none" opacity="0.4"/>'''

def fountain(c):
    return f'''
  {ellipse(120,218,55,10,fill=c["dark"],opacity="0.14")}
  <!-- basin -->
  <path d="M 65,215 Q 62,195 68,180 Q 80,168 120,165 Q 160,168 172,180 Q 178,195 175,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.2"/>
  <!-- stem -->
  <rect x="114" y="128" width="12" height="40" rx="4" fill="{c["lid"]}"/>
  <!-- top bowl -->
  {ellipse(120,128,30,10,fill=c["accent"])}
  <path d="M 90,128 Q 90,116 120,112 Q 150,116 150,128" fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  <!-- water arcs -->
  <path d="M 120,112 Q 108,95 100,85" stroke="#80C8E8" stroke-width="2.5" fill="none" opacity="0.7"/>
  <path d="M 120,112 Q 132,95 140,85" stroke="#80C8E8" stroke-width="2.5" fill="none" opacity="0.7"/>
  <path d="M 120,112 Q 120,92 120,80" stroke="#80C8E8" stroke-width="2" fill="none" opacity="0.6"/>
  <!-- droplets -->
  {ellipse(100,88,3,4,fill="#80C8E8",opacity="0.7")}
  {ellipse(140,88,3,4,fill="#80C8E8",opacity="0.7")}
  {ellipse(120,78,3,5,fill="#80C8E8",opacity="0.7")}'''

def urli(c):
    return f'''
  {ellipse(120,210,65,12,fill=c["dark"],opacity="0.14")}
  <!-- wide shallow bowl -->
  <path d="M 55,195 Q 52,178 62,165 Q 78,150 120,148 Q 162,150 178,165 Q 188,178 185,195 Q 162,208 120,210 Q 78,208 55,195 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.5"/>
  <path d="M 55,195 Q 52,178 62,165 Q 78,150 120,148 Q 162,150 178,165 Q 188,178 185,195 Q 162,208 120,210 Q 78,208 55,195 Z"
    fill="url(#shine)"/>
  <!-- water surface -->
  {ellipse(120,170,55,14,fill="#6BAED6",opacity="0.3")}
  <!-- floating flowers -->
  {circle(100,170,10,fill="#E84080",opacity="0.6")}
  {circle(120,168,12,fill="#F0E060",opacity="0.6")}
  {circle(142,170,10,fill="#E84080",opacity="0.6")}
  <!-- petals -->
  {ellipse(100,170,10,5,fill="#FFB0C8",opacity="0.5")}
  {ellipse(140,170,10,5,fill="#FFB0C8",opacity="0.5")}
  <!-- floating candle -->
  {circle(120,170,6,fill="#FFF8E0",opacity="0.8")}
  <path d="M 120,164 Q 118,159 119,155 Q 120,152 121,155 Q 122,159 120,164 Z" fill="#FFB020" opacity="0.8"/>'''

def wind_chime(c):
    dark = c["dark"]
    body_col = c["body"]
    body2 = c["body2"]
    accent = c["accent"]
    b = f'<rect x="68" y="80" width="84" height="10" rx="4" fill="url(#body_g)" stroke="{body2}" stroke-width="1"/>'
    data = [(80,30,8,12),(95,45,7,10),(110,55,9,13),(125,45,7,10),(140,30,8,12),(155,38,6,9),(168,22,5,8)]
    for x, drop, rx, ry in data:
        b += f'\n  <line x1="{x}" y1="90" x2="{x}" y2="{90+drop}" stroke="{dark}" stroke-width="1" opacity="0.5"/>'
        b += f'\n  <ellipse cx="{x}" cy="{90+drop+10}" rx="{rx}" ry="{ry}" fill="{body_col}" stroke="{body2}" stroke-width="1"/>'
    b += f'\n  <ellipse cx="120" cy="165" rx="14" ry="20" fill="{accent}" stroke="{body2}" stroke-width="1"/>'
    b += f'\n  <circle cx="80" cy="124" r="3" fill="{accent}" opacity="0.5"/>'
    b += f'\n  <circle cx="110" cy="148" r="3" fill="{accent}" opacity="0.5"/>'
    b += f'\n  <circle cx="140" cy="124" r="3" fill="{accent}" opacity="0.5"/>'
    return b

def spice_box(c):
    return f'''
  {ellipse(120,220,52,9,fill=c["dark"],opacity="0.14")}
  <!-- main box -->
  {rect(68,145,104,70,rx=8,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1.5")}
  {rect(68,145,104,70,rx=8,fill="url(#shine)")}
  <!-- lid -->
  {rect(66,138,108,12,rx=6,fill=c["lid"],stroke=c["dark"],stroke_width="1")}
  {ellipse(120,138,20,5,fill=c["accent"])}
  <!-- dividers -->
  <line x1="120" y1="145" x2="120" y2="215" stroke="{c["dark"]}" stroke-width="1.2" opacity="0.3"/>
  <line x1="68" y1="180" x2="172" y2="180" stroke="{c["dark"]}" stroke-width="1.2" opacity="0.3"/>
  <!-- spice colours -->
  {ellipse(94,163,18,10,fill="#D44810",opacity="0.4")}
  {ellipse(146,163,18,10,fill="#D0A020",opacity="0.4")}
  {ellipse(94,198,18,10,fill="#206040",opacity="0.4")}
  {ellipse(146,198,18,10,fill="#B02010",opacity="0.4")}'''

def roti_warmer(c):
    return f'''
  {ellipse(120,220,52,9,fill=c["dark"],opacity="0.14")}
  <!-- dome lid -->
  <path d="M 68,185 Q 68,145 120,138 Q 172,145 172,185 Z" fill="{c["lid"]}" stroke="{c["dark"]}" stroke-width="1.2"/>
  <path d="M 68,185 Q 68,145 120,138 Q 172,145 172,185 Z" fill="url(#shine)"/>
  <!-- knob -->
  {ellipse(120,138,12,5,fill=c["accent"])}
  {ellipse(120,135,8,3,fill=c["shine"])}
  <!-- base -->
  {rect(65,183,110,32,rx=6,fill=f"url(#body_g)",stroke=c["body2"],stroke_width="1.2")}
  {ellipse(120,183,55,8,fill=c["accent"],opacity="0.3")}
  <!-- steam holes on lid -->
  {circle(100,160,3,fill=c["dark"],opacity="0.3")}
  {circle(120,155,3,fill=c["dark"],opacity="0.3")}
  {circle(140,160,3,fill=c["dark"],opacity="0.3")}
  <!-- steam -->
  <path d="M 100,160 Q 97,150 100,142" stroke="white" stroke-width="1.5" fill="none" opacity="0.4"/>
  <path d="M 120,155 Q 117,145 120,137" stroke="white" stroke-width="1.5" fill="none" opacity="0.4"/>
  <path d="M 140,160 Q 137,150 140,142" stroke="white" stroke-width="1.5" fill="none" opacity="0.4"/>'''

def tealight(c, n=4):
    body = f'{ellipse(120,215,65,10,fill=c["dark"],opacity="0.12")}'
    positions = [(80,195),(110,185),(150,185),(170,195)] if n==4 else [(90,192),(120,185),(150,192)]
    for x,y in positions:
        body += f'''
  {ellipse(x,y,16,6,fill=c["body"],stroke=c["body2"],stroke_width="1")}
  <path d="M {x-14},{y} Q {x-15},{y-10} {x},{y-12} Q {x+15},{y-10} {x+14},{y} Z" fill="{c["body"]}" stroke="{c["body2"]}" stroke-width="1"/>
  <!-- candle -->
  {ellipse(x,y-12,8,3,fill="#FFF8E8")}
  <path d="M {x},{y-15} Q {x-3},{y-23} {x},{y-28} Q {x+3},{y-23} {x},{y-15} Z" fill="#FFB020" opacity="0.85"/>'''
    return body

def nativity(c):
    return f'''
  {ellipse(120,220,60,10,fill=c["dark"],opacity="0.12")}
  <!-- stable arch -->
  <path d="M 60,215 L 60,135 Q 60,100 120,95 Q 180,100 180,135 L 180,215 Z"
    fill="url(#body_g)" stroke="{c["body2"]}" stroke-width="1.5"/>
  <path d="M 60,215 L 60,135 Q 60,100 120,95 Q 180,100 180,135 L 180,215 Z"
    fill="url(#shine)"/>
  <!-- inner opening -->
  <path d="M 80,215 L 80,145 Q 80,118 120,112 Q 160,118 160,145 L 160,215 Z"
    fill="{c["dark"]}" opacity="0.65"/>
  <!-- star -->
  <path d="M 120,78 L 123,88 L 133,88 L 125,94 L 128,104 L 120,98 L 112,104 L 115,94 L 107,88 L 117,88 Z"
    fill="#F0C020" opacity="0.9"/>
  <!-- figures silhouette -->
  {ellipse(105,195,8,20,fill=c["accent"],opacity="0.6")}
  {ellipse(120,190,10,25,fill=c["accent"],opacity="0.7")}
  {ellipse(138,195,7,18,fill=c["accent"],opacity="0.6")}
  <!-- halos -->
  {circle(120,168,8,fill="none",stroke="#F0C020",stroke_width="1.5",opacity="0.5")}'''

# ── Product → shape map ────────────────────────────────────────────────────────
PRODUCTS = [
    # (output_filename, product_name, shape_fn, palette)
    ("p-handi-biryani.jpg",      "Jaipur Terracotta Biryani Handi",        lambda c: handi(c,3,True),         T),
    ("p-handi-mehandi.jpg",      "Mehandi Decorative Clay Handi",           lambda c: handi(c,2,True,wide=True),T),
    ("p-kadhai-cooking.jpg",     "Punjabi Kadhai Style Clay Cooking Pot",   lambda c: handi(c,2,False,wide=True),T),
    ("p-dal-handi.jpg",          "Dal-Cooking Handi with Lid",              lambda c: handi(c,4,True),         T),
    ("p-black-curd-pot.jpg",     "Black Clay Curd-Setting Pot",             lambda c: handi(c,2,False),        B),
    ("p-biryani-deg.jpg",        "Rustic Clay Biryani Deg",                 lambda c: handi(c,3,True,wide=True),T),
    ("p-blue-pottery-handi.jpg", "Handpainted Blue Pottery Handi",          lambda c: handi(c,2,True),         BL),
    ("p-chicken-handi.jpg",      "Mitti Chicken Handi",                     lambda c: handi(c,3,False),        T),
    ("p-soup-pot.jpg",           "Clay Soup Pot with Side Handles",         lambda c: bowl(c,deep=True),       T),
    ("p-kalash-puja.jpg",        "Traditional Kalash Shaped Puja Pot",      lambda c: kalash(c),               G),
    ("p-matka-rajasthani.jpg",   "Carved Rajasthani Cooling Matka",         lambda c: matka(c,1.0),            T),
    ("p-surahi-table.jpg",       "Handcrafted Earthen Table Surahi",        lambda c: surahi(c),               T),
    ("p-matka-family.jpg",       "Compact Family Matka",                    lambda c: matka(c,0.85),           T),
    ("p-ghara-community.jpg",    "Community Ghara Water Pot",               lambda c: matka(c,1.1),            T),
    ("p-cooler-tap.jpg",         "Clay Water Cooler Jug with Tap",          lambda c: matka(c,0.9)+f'\n  {rect(165,170,16,12,rx=3,fill=G["accent"])}',T),
    ("p-matka-painted.jpg",      "Designer Painted Matka",                  lambda c: matka(c,0.9,painted=True),G),
    ("p-matka-mini.jpg",         "Mini Table Matka",                        lambda c: matka(c,0.65),           T),
    ("p-surahi-lid.jpg",         "Storage Surahi with Lid",                 lambda c: surahi(c),               B),
    ("p-fridge-bottle.jpg",      "Terracotta Fridge Bottle Set",            lambda c: surahi(c),               G),
    ("p-ghada-antique.jpg",      "Antique Finish Water Ghada",              lambda c: matka(c,1.05),           B),
    ("p-diya-carved-set.jpg",    "Heritage Carved Terracotta Diya Set",     lambda c: diya_set(c,3),           G),
    ("p-diya-single.jpg",        "Single Long-Wick Diya",                   lambda c: diya(c),                 T),
    ("p-diya-lotus.jpg",         "Lotus Shaped Clay Diya",                  lambda c: diya(c,petals=True),     G),
    ("p-diya-lantern.jpg",       "Hanging Clay Lantern Diya",               lambda c: diya(c),                 B),
    ("p-diya-lakshmi.jpg",       "Ashta Lakshmi Diya Set",                  lambda c: diya_set(c,4),           G),
    ("p-diya-kandeel.jpg",       "Kandeel Clay Lamp with Stand",            lambda c: candle_stand(c),         T),
    ("p-diya-akhand.jpg",        "Akhand Jyot Deepak",                      lambda c: diya(c),                 G),
    ("p-tealight-holders.jpg",   "Terracotta Tea-Light Holders",            lambda c: tealight(c,4),           T),
    ("p-diya-elephant.jpg",      "Elephant Motif Diya Pair",                lambda c: diya_set(c,3),           T),
    ("p-diya-dome.jpg",          "Chandigarh Dome Clay Lamp",               lambda c: diya(c,petals=True),     BL),
    ("p-kulhad-set.jpg",         "Artisan Clay Kulhad Tea Cup Set",         lambda c: kulhad_set(c,3),         T),
    ("p-dahi-tawa-combo.jpg",    "Traditional Dahi Handi & Clay Tawa",      lambda c: tawa(c),                 T),
    ("p-tawa-roti.jpg",          "Clay Cooking Tawa",                       lambda c: tawa(c),                 B),
    ("p-serving-bowl.jpg",       "Terracotta Serving Bowl Set",             lambda c: bowl(c),                 T),
    ("p-casserole.jpg",          "Clay Casserole Hot Pot",                  lambda c: handi(c,2,True,wide=True),G),
    ("p-chai-kettle.jpg",        "Mitti Chai Kettle",                       lambda c: kulhad(c),               T),
    ("p-idli-steamer.jpg",       "Clay Idli Steamer Plates",                lambda c: bowl(c),                 T),
    ("p-terracotta-glass.jpg",   "Terracotta Glass Set",                    lambda c: kulhad_set(c,3),         B),
    ("p-spice-box.jpg",          "Clay Spice Boxes",                        lambda c: spice_box(c),            T),
    ("p-roti-warmer.jpg",        "Clay Roti Warmer Pot",                    lambda c: roti_warmer(c),          T),
    ("p-vase-table.jpg",         "Kumharwada Rustic Terracotta Table Vase", lambda c: vase(c,tall=True),       T),
    ("p-planter-medium.jpg",     "Terracotta Planter Medium",               lambda c: planter(c),              GR),
    ("p-wall-art-panel.jpg",     "Wall Hanging Clay Art Panel",             lambda c: wall_panel(c),           T),
    ("p-mini-vases.jpg",         "Set of 3 Mini Display Vases",             lambda c: vase(c),                 G),
    ("p-wind-chime.jpg",         "Terracotta Wind Chime",                   lambda c: wind_chime(c),           T),
    ("p-candle-stand.jpg",       "Clay Candle Stand Pair",                  lambda c: candle_stand(c),         G),
    ("p-planter-painted.jpg",    "Handpainted Planters",                    lambda c: planter(c),              BL),
    ("p-table-fountain.jpg",     "Terracotta Table Fountain",               lambda c: fountain(c),             BL),
    ("p-urli-bowl.jpg",          "Rustic Clay Urli Bowl",                   lambda c: urli(c),                 T),
    ("p-photo-frame.jpg",        "Clay Photo Frame A4",                     lambda c: photo_frame(c),          T),
    ("p-panchmukhi-lamp.jpg",    "Panchmukhi Temple Clay Oil Lamp",         lambda c: diya_set(c,4),           G),
    ("p-dhaga-pot.jpg",          "Kumhar Wheel-Thrown Dhaga Pot",           lambda c: jar(c,"tall"),           T),
    ("p-doli-jar.jpg",           "Heritage Storage Doli Jar",               lambda c: jar(c,"tall"),           B),
    ("p-gullak.jpg",             "Handmade Clay Gullak Piggy Bank",         lambda c: gullak(c),               T),
    ("p-sakda-pot.jpg",          "Traditional Sakda Pot",                   lambda c: jar(c,"narrow"),         T),
    ("p-chulah.jpg",             "Village Style Chulah Miniature",          lambda c: chulah(c),               T),
    ("p-kalash-wedding.jpg",     "Wedding Kalash Set",                      lambda c: kalash(c),               G),
    ("p-nativity-art.jpg",       "Clay Nativity Art Set",                   lambda c: nativity(c),             T),
    ("p-martaban-jar.jpg",       "Long Neck Martaban Jar",                  lambda c: jar(c,"narrow"),         B),
    ("p-havan-kund.jpg",         "Ritual Havan Kund",                       lambda c: havan_kund(c),           T),
]

if __name__ == "__main__":
    created = 0
    for fname, name, shape_fn, palette in PRODUCTS:
        try:
            body = shape_fn(palette)
            svg = wrap(body, name, palette)
            # Save as .jpg extension but SVG content (browsers render it fine)
            out_path = os.path.join(OUT, fname.replace(".jpg", ".svg"))
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(svg)
            created += 1
            print(f"  OK  {fname}")
        except Exception as e:
            print(f"  ERR {fname}: {e}")
    print(f"\nGenerated {created} images in {OUT}")
