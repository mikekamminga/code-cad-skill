"""How this design is shown: filaments, pictures, the film. Read by the product-render skill.
Every name here is optional. See the skill's references/presentation.md.
"""

BODY = []                    # names of the printed parts that make up the body
ACCENT = []                  # the parts a hand touches: knobs, clips, levers

FILAMENT = dict({p: "pla_matte:graphite" for p in BODY}, **{p: "pla:orange" for p in ACCENT})
FILAMENT["*"] = "pla_matte:graphite"
# a real spool instead: "bambu:PLA Matte/Charcoal"  (render.py filaments DIR PLA Matte lists the names)
# PRINT_LOOK = {"*": dict(layer=0.2, line=0.42, plate="textured"), "lid": dict(fuzzy=True)}   # how each part was sliced
BACKDROP = "paper"
COLOURWAYS = {
    "bone": {"*": "pla_matte:bone", "backdrop": "slate"},
}
KINDS = {}                   # stand-ins and hardware: {"board": "plain", "bolt": "steel_black"}

SHOTS = [
    dict(name="hero", az=-40, el=22, focal=85),
    dict(name="rear", az=140, el=20, focal=85),
    dict(name="exploded", az=-40, el=16, focal=85, explode=1.0),
]

FILM = [
    dict(seconds=5, shot="hero", orbit=360),
    dict(seconds=2, shot="exploded", explode=1.0),
    dict(seconds=3, shot="hero", assemble=True),
]

# --- further, all optional: see references/presentation.md ---
# SET = "oak"                                   # stand it on a worktop by a window: oak, concrete, walnut, slate
# PROPS = [dict(kind="towel", at=(-200, 150), turn=15), dict(kind="bowl", at=(220, 140)),
#          dict(kind="drops", at=(0, -120), spread=(150, 60))]          # mm, on the worktop, clear of the product
# FILMS = {"promo": dict(set="oak", fps=24, cuts=[
#     dict(start=dict(parts=["knob"], az=-80, el=8, focal=105, margin=2.4, fstop=5.6), seconds=2.2, orbit=14, push=0.9,
#          caption="One idea, five words."),
#     dict(start=dict(az=-38, el=12, focal=85), explode_start=1.0, assemble=True, seconds=2.6, caption="How it goes together."),
#     dict(start=dict(az=-50, el=13, focal=90, margin=1.6), seconds=3.2, orbit=16, push=0.96,
#          caption="Its name", sub="One line under it.", title=True, fade_out=0.6)])}
