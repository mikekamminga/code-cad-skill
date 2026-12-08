"""How this design is shown: filaments, pictures, the film. Read by the product-render skill.
Every name here is optional. See the skill's references/presentation.md.
"""

BODY = []                    # names of the printed parts that make up the body
ACCENT = []                  # the parts a hand touches: knobs, clips, levers

FILAMENT = dict({p: "pla_matte:graphite" for p in BODY}, **{p: "pla:orange" for p in ACCENT})
FILAMENT["*"] = "pla_matte:graphite"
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
