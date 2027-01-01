"""Expressions every character shares (bible section 4). Each actor's own `mood`, lids and brows still show through:
Gaz's `damp` keeps him half asleep even in a panic."""
EXPR = dict(
    neutral={}, mild_smile=dict(smile=.55), genuine_laugh=dict(open=.85, smile=.9, width=1.15, lid=.55, low=.35, brow_in=.3, brow_out=.5),
    suppressed_laugh=dict(press=.9, smile=.55, puff=.9, lid=.30, low=.3, brow_in=.6, gx=.35), suspicion=dict(lid=.38, low=.35, furrow=.6, brow_l=.9, press=.3, gx=-.55, side=-.3),
    confusion=dict(open=.14, width=.8, brow_l=1.1, furrow=.45, lid_r=.25, side=.35, gy=.25), annoyance=dict(lid=.30, furrow=1., brow_out=-.1, smile=-.5, press=.5),
    shock=dict(open=.9, width=.72, pucker=.2, lid=-.42, brow_in=1., brow_out=1.), embarrassment=dict(open=.10, teeth=1, width=1.4, smile=.35, smile_l=-.3, brow_in=1.1, brow_out=-.1, gx=.6, gy=-.35, lid=.12),
    panic=dict(open=.75, width=1.35, down=.5, lid=-.45, brow_in=1.3, brow_out=.1, furrow=.3), smugness=dict(smile_l=.9, smile=.1, lid=.38, brow_r=.8, brow_out=.2, gx=-.3), defeat=dict(smile=-.7, lid=.50, brow_in=.9, brow_out=-.35, gy=-.5, down=.2))


def express(face, name):
    c = face.c; k = c.get("damp", 1.); p = {a: (b if a in ("width", "teeth") or b > 0 and a in ("smile", "puff", "smile_l") else b * k) for a, b in EXPR[name].items()}
    if k < 1 and p.get("lid", 0) < 0: p["lid"] *= .5
    face.set(**p)
