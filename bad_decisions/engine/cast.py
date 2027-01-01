"""The five original adults (Visual Prompt Bible C01-C05): every number that makes them who they are. One source of truth.
torso = half-width / front / back at 7 heights (crotch ... base of the neck); metres."""
CAST = {
 "finn": dict(age=26, h=1.78, sh=.168, hip=.078, arm_r=.047, skin="#E8B592", lip="#C37A68", blush="#D9755C", iris="#5E86A0", iris2="#A9C4CC", brow_col="#4E2E1D", hair="#5B3521", lash="#33201A", style="finn",
    skull=.144, jaw=.114, chin=.062, chin_z=-.182, cheek=.85, mouth_z=-.116, mouth_w=.37, eye=(.060, -.112, .010), re=.045, lid_up=.66, slant=.02, stubble="#6B4636",
    nose=dict(w=.0225, l=.046, z=-.048, bridge=.0135), brow=dict(w=.0100, arch=.012, dz=.007), ear=1.05,
    torso=[[.118, .125, .128, .140, .150, .120, .075], [.088, .092, .092, .098, .098, .078, .055], [.098, .096, .085, .090, .096, .080, .060]],
    top=dict(col="#4F6C8C", collar="#F1DCC2", collar_w=.034, collar_open=.62, rib="#3F5874", ribs=1, puff=.018, open=[.20, .24, .30, .36, .46], fold=.010, sheen=.3, rough=.5, bump=.15, flare=.010, slv=.006, edge="#D9CDB8", pockets=(.26, .95, (.012, .016, .085)), hem=-.01),
    inner=dict(col="#A9532F", crew=1), legs=dict(col="#33363D", r=[.082, .070, .058, .050, .044], cuff=-.004), shoe=dict(col="#ECE7DC", sole="#56708C", lace="#F4EFE4")),
 "gaz": dict(age=29, h=1.77, sh=.200, hip=.096, arm_r=.060, skin="#8E5A3C", lip="#7B4334", blush="#9A4B35", blush_k=.22, iris="#4A2C1A", iris2="#8A5A30", brow_col="#17100D", hair="#17110F", lash="#120C0A", style="gaz",
    skull=.158, jaw=.136, chin=.070, chin_z=-.172, cheek=1.0, mouth_z=-.110, mouth_w=.38, eye=(.063, -.114, .008), re=.0435, lid_up=.42, lid_lo=-.55, slant=.0, neck_r=.062, neck=.060, hand=1.12,
    nose=dict(w=.029, l=.040, z=-.046, bridge=.0165), brow=dict(w=.0135, arch=.002, drop=.003, x0=.017, x1=.112), ear=1.0,
    torso=[[.150, .162, .172, .182, .186, .150, .090], [.115, .130, .142, .138, .122, .092, .065], [.118, .118, .108, .112, .116, .098, .070]],
    top=dict(col="#3E5A3E", collar="#3A553A", collar_w=.036, collar_open=.66, puff=.006, grow=.018, open=[.50, .48, .46, .48, .56], fold=.011, buttons=5, button="#D8C39A", flare=.012, slv=.008, hem=-.10, bump=.45, bs=300, rough=.85, pockets=(.68, .62, (.085, .010, .085))),
    inner=dict(col="#EFE6D2", crew=1), legs=dict(col="#4A3350", r=[.104, .096, .086, .084, .082], cuff=-.022, fold=.010, bs=300), shoe=dict(col="#B5814C", sole="#3A2A20", lace="#E5C48A", w=.052, high=.135, rough=.7, toe=.041, sole_h=.42), watch=("#1D1F24", "#0B0C10")),
 "nia": dict(age=27, h=1.71, sh=.152, hip=.084, arm_r=.043, skin="#6E3F28", lip="#7E3B36", lip_k=.9, blush="#8A3B2A", blush_k=.25, iris="#3A2114", iris2="#7A4A26", brow_col="#120C0A", hair="#15100F", lash="#0C0808", lash_w=.0036, flick=.010, style="nia",
    skull=.140, jaw=.098, chin=.040, chin_z=-.172, cheek=1.05, cheek_z=-.030, cheek_x=.086, mouth_z=-.108, mouth_w=.35, lip_up=.0075, lip_lo=.0100, eye=(.060, -.110, .010), re=.0465, lid_up=.66, slant=.13, neck_r=.043, neck=.085, hand=.90,
    nose=dict(w=.0205, l=.034, z=-.044, bridge=.0115), brow=dict(w=.0078, arch=.018, dz=.015, drop=.012), ear=.88,
    torso=[[.140, .148, .112, .122, .138, .110, .066], [.092, .098, .078, .104, .106, .072, .050], [.112, .108, .078, .082, .088, .074, .056]],
    top=dict(col="#DFA64A", collar="#C98F38", collar_w=.030, collar_open=.58, puff=.010, grow=.014, open=[.42, .42, .44, .48, .54], fold=.008, buttons=4, button="#8C6A3A", hem=.155, flare=.006, slv=.004, bump=.4, bs=360, rough=.8, ribs=0, pockets=(.74, .70, (.070, .010, .066))),
    inner=dict(col="#70516D", crew=1), legs=dict(col="#24242B", r=[.094, .076, .058, .046, .040], waist=.155, fold=.006, belt="#15120F"), shoe=dict(col="#1E1E22", sole="#F1E6D0", lace="#F1E6D0", w=.041, len=.125)),
 "mo": dict(age=30, h=1.88, sh=.166, hip=.076, arm_r=.042, arm=1.0, leg=.485, skin="#BE8A5F", lip="#A5654C", blush="#B5623F", blush_k=.25, iris="#4B3A20", iris2="#9A7A3C", brow_col="#171210", hair="#1B1513", lash="#15100E", style="mo",
    skull=.134, jaw=.088, chin=.036, chin_z=-.190, cheek=.95, cheek_z=-.034, cheek_x=.084, mouth_z=-.122, mouth_w=.40, eye=(.056, -.108, .014), re=.0455, lid_up=.78, lid_lo=-.66, slant=-.03, neck_r=.042, neck=.100,
    nose=dict(w=.0215, l=.060, z=-.064, bridge=.0125, h=1.05), brow=dict(w=.0095, arch=.020, drop=.012, notch=1), ear=1.12,
    torso=[[.116, .120, .112, .122, .138, .112, .070], [.082, .084, .082, .088, .088, .070, .050], [.092, .090, .078, .082, .088, .074, .054]],
    top=dict(col="#B04F36", collar="#9C4430", collar_w=.024, collar_open=.64, puff=.004, grow=.013, open=[.30, .32, .36, .42, .54], fold=.007, rib="#9C4430", ribs=1, edge="#E8C77A", hem=-.03, bump=.9, bs=170, rough=.9, sheen=.4),
    inner=dict(col="#F1E3C8", stripe="#7C8FA3", crew=1, crew_col="#F1E3C8", sc=10), legs=dict(col="#8C8460", r=[.078, .064, .054, .050, .047], cuff=-.002, belt="#4A3424"), shoe=dict(col="#27324C", sole="#E9E1D0", lace="#E9E1D0", len=.140), bag="#D6A03C"),
 "ruth": dict(age=43, h=1.67, sh=.160, hip=.092, arm_r=.049, skin="#EFC3A4", lip="#B25A55", lip_k=.85, blush="#DB7F6C", iris="#5B7A4E", iris2="#B0A45A", brow_col="#6B2F1E", hair="#7A2F1F", lash="#3A1E18", lash_w=.0030, style="ruth",
    skull=.150, jaw=.118, chin=.056, chin_z=-.170, cheek=1.15, mouth_z=-.108, mouth_w=.35, lip_up=.0055, lip_lo=.0072, eye=(.060, -.110, .010), re=.0425, lid_up=.52, lid_lo=-.58, slant=.03, neck_r=.047, neck=.072, hand=.94, freckles="#B5714C", lines="#B0705A",
    nose=dict(w=.0205, l=.038, z=-.046, bridge=.0120), brow=dict(w=.0080, arch=.012, drop=.008), ear=.92, glasses="#8A4B22",
    torso=[[.158, .166, .142, .148, .156, .122, .072], [.108, .116, .108, .128, .124, .082, .054], [.122, .120, .098, .100, .104, .086, .060]],
    top=dict(col="#34363E", collar="#2C2E35", collar_w=.026, collar_open=.72, puff=.004, grow=.013, open=[.28, .26, .28, .40, .58], fold=.006, buttons=4, button="#14151A", hem=-.10, bump=.35, bs=420, rough=.82),
    inner=dict(col="#2F7F83", crew=1, crew_col="#2A7074"), legs=dict(col="#23252D", r=[.100, .084, .068, .060, .056], cuff=-.012, fold=.005), shoe=dict(col="#6E2433", sole="#2A1418", laces=0, w=.041, len=.122, high=.070, rough=.3, toe=.032), watch=("#5A3A26", "#E9DDBF")),
}

# ---- cartoon pass (owner, 2027-01-01: "more stylised, colourful and exaggerated ... not realistic human heads")
def _up(k, sub=None, **v):
    for a, b in v.items(): CAST[k][a] = {**CAST[k][a], **b} if isinstance(b, dict) and isinstance(CAST[k].get(a), dict) else b


_up("finn", skin="#FFBE94", blush="#FF7A5C", blush_k=.45, lip="#D9705E", hair="#8A4522", brow_col="#6B3218", skull=.138, jaw=.120, chin=.074, chin_z=-.205, mouth_z=-.128, mouth_w=.46, eye=(.0600, -.104, .020), re=.0590, iris="#2F8FC4", iris2="#8ED6F0",
    nose=dict(w=.0300, l=.070, z=-.052, bridge=.0150), brow=dict(w=.0135, arch=.014, dz=.012), ear=1.35, hand=1.18, hs=1.28, cheek=.8, h=1.74,
    top=dict(col="#3E78B5", rib="#2B5A8E", collar="#FFE6BE"), inner=dict(col="#D8552B"), legs=dict(col="#2C3142"), shoe=dict(col="#F7F1E4", sole="#3E78B5"), stance=dict(lean=-2, twist=6, head=(2, -4, 5), hips=(.010, 0, -.010), sway=2), mood=dict(smile=.30, smile_l=.35, brow_l=.45, brow_in=.2))
_up("gaz", skin="#A8663C", blush="#C4553A", lip="#8C4636", hair="#21140F", brow_col="#1C110D", skull=.166, jaw=.160, chin=.090, chin_z=-.180, mouth_z=-.116, mouth_w=.48, eye=(.0640, -.108, .012), re=.0600, iris="#7A4A1E", iris2="#C98A3A", bloodshot=1., circles="#5A2F3A", circ_k=.62, lid0=.52, lid_up=.60, lid_lo=-.42, slant=-.10,
    nose=dict(w=.0400, l=.052, z=-.050, bridge=.0190, h=.85), brow=dict(w=.0170, arch=.004, drop=.014), ear=1.2, hand=1.32, hs=1.30, h=1.72, neck=.045, stubble=None,
    torso=[[.155, .176, .192, .194, .186, .150, .092], [.125, .152, .168, .150, .124, .092, .065], [.120, .120, .110, .112, .116, .098, .070]],
    top=dict(closed=1, col="#3FA34D", rib="#2F8540", bag=.030, hem=-.085), inner=dict(col="#F4E9CF", crew=0), legs=dict(col="#5B3A78"), shoe=dict(col="#D9974E", laces=3), stance=dict(bend=17, lean=3, hips=(-.012, -.03, -.022), sway=-3, head=(-9, 5, -7), shrug=-.35, curl=.24), mood=dict(smile=.22, smile_r=.22, brow_out=-.3, brow_in=.25))
_up("nia", skin="#8A4B2B", blush="#C04A34", lip="#A63F48", hair="#1D1214", skull=.140, jaw=.092, chin=.040, chin_z=-.180, mouth_z=-.116, mouth_w=.44, eye=(.0610, -.102, .014), re=.0610, iris="#6B3A18", iris2="#D08A3A", lid_up=.58, slant=.20, flick=.018, lash_w=.0052, lid0=.10,
    nose=dict(w=.0260, l=.044, z=-.046, bridge=.0120), brow=dict(w=.0110, arch=.022, dz=.022, drop=.010), ear=1.0, hand=1.05, hs=1.28, h=1.68, top=dict(col="#FFB52E", collar="#F09A1A"), inner=dict(col="#8E3F8C"), legs=dict(col="#262A3C"), stance=dict(hips=(.026, 0, -.006), sway=5, head=(2, -8, -5), R=(-.235, -.04, 1.02), Rp=(-1, .5, .0), Rh=((.5, -.5, -.6), (1, .2, .2)), curlR=.35), mood=dict(smile_l=.45, brow_l=.9, lid_r=.12, press=.2))
_up("mo", skin="#DB9A62", blush="#E0643C", lip="#B8614A", hair="#2A1A18", brow_col="#22150F", skull=.126, jaw=.088, chin=.040, chin_z=-.222, mouth_z=-.140, mouth_w=.48, eye=(.0570, -.098, .030), re=.0580, iris="#5A7A2A", iris2="#B8C85A", iris_r=.34, lid_up=.95, lid_lo=-.74,
    nose=dict(w=.0290, l=.098, z=-.072, bridge=.0140, h=1.1), brow=dict(w=.0125, arch=.026, drop=.016), ear=1.5, hand=1.22, hs=1.24, h=1.92, top=dict(col="#E0492E", rib="#B93520", collar="#B93520"), inner=dict(col="#FFF0CF", stripe="#3E8FB0"), legs=dict(col="#A89A56"), shoe=dict(col="#233A78"), bag="#FFB52E", stance=dict(lean=5, shrug=.7, head=(4, 6, 4), L=(.10, -.20, 1.16), R=(-.07, -.21, 1.12), Lh=((-.8, -.3, .3), (0, .3, -1)), Rh=((.8, -.3, .35), (0, .3, -1)), curl=.5), mood=dict(brow_in=.9, brow_out=.1, lid=-.15, smile=.25, teeth=1, open=.14, width=1.15))
_up("ruth", skin="#FFCBA6", blush="#FF8068", blush_k=.45, lip="#D0405A", hair="#B5391F", brow_col="#8F2C18", skull=.156, jaw=.136, chin=.072, chin_z=-.172, mouth_z=-.116, mouth_w=.42, eye=(.0640, -.104, .012), re=.0530, iris="#3E9A5A", iris2="#B6D86A", lid0=.20, freckles="#D9774A", freck=1,
    nose=dict(w=.0270, l=.048, z=-.048, bridge=.0130), brow=dict(w=.0110, arch=.016, drop=.010, dz=.008), ear=1.05, hand=1.10, hs=1.30, h=1.62, glasses="#C4622A", top=dict(col="#3A4160", collar="#2E3450", button="#FFB52E"), inner=dict(col="#14A39A", crew_col="#0F8A82"), legs=dict(col="#2A2E44"), shoe=dict(col="#A3243F"), stance=dict(head=(4, 5, 3), L=(-.10, -.20, 1.00), R=(.09, -.225, .96), Lp=(.9, .5, -.3), Rp=(-.9, .5, -.3), Lh=((-1, -.15, .1), (0, 1, 0)), Rh=((1, -.15, .25), (0, 1, 0)), curl=.25), mood=dict(press=.5, smile=-.25, brow_r=.5, brow_l=-.1))
# second pass: lips almost skin-coloured on the men, bigger sculptural noses, smoother cloth, clown-sized shoes
for _k, _c in CAST.items():
    _c["legs"]["fold"] = .004; _c["top"]["fold"] = .0055; _c["shoe"]["len"] = _c["shoe"].get("len", .135) * 1.16; _c["shoe"]["w"] = _c["shoe"].get("w", .046) * 1.18
for _k in ("finn", "gaz", "mo"): CAST[_k].update(lip_k=.38, lip_up=.0026, lip_lo=.0042)
_up("finn", nose=dict(w=.0360, l=.088, z=-.050, bridge=.0165)); _up("mo", nose=dict(w=.0330, l=.125, z=-.078)); _up("nia", nose=dict(w=.0290, l=.052), cheek=.9); _up("ruth", nose=dict(w=.0310, l=.060)); _up("gaz", nose=dict(w=.0470, l=.066), hair_r=.85); _up("nia", hair_r=.8)
CAST["gaz"]["legs"]["cuff"] = .004
CAST["gaz"]["beard"] = [-.090, -.094, -.112, -.112, -.082, .0]
CAST["finn"].update(lip_k=.6, lip_lo=.0052); CAST["mo"]["top"]["grow"] = .020; CAST["ruth"]["top"]["grow"] = .018
CAST["nia"]["stance"].update(R=(-.185, -.055, .885), Rp=(-1, .55, .1), Rh=((.55, -.75, -.35), (.8, .5, .1)), curlR=.15)
CAST["ruth"]["stance"].update(L=(-.045, -.215, .985), R=(.050, -.180, .945), Lh=((-1, .10, .12), (0, 1, 0)), Rh=((1, .15, .12), (0, 1, 0)), curl=.12)
CAST["mo"]["legs"].pop("belt", 0); CAST["nia"]["waist"] = .155
CAST["gaz"]["damp"] = .55        # nothing really reaches him
CAST["gaz"]["stance"].update(bend=23, lean=5, hips=(-.012, -.055, -.026), head=(-15, 5, -8))
CAST["gaz"]["beard"] = [-.090, -.094, -.114, -.118, -.092, -.01]
CAST["nia"]["brow"].update(arch=.014, dz=.010); CAST["nia"]["mood"]["brow_l"] = .6; CAST["mo"]["brow"].update(arch=.018)
CAST["gaz"]["shoe"]["high"] = .100
