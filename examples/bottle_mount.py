"""Small guinea-pig drinking-bottle holder clamped to a square-mesh cage.

The bottle and its cap have the same diameter, so there is no shoulder to rest on: the bottle
stands on the closed floor of a cup. The drinking tube leaves the cap bottom at 45 deg, so a slot
as wide as the tube runs from just past the bottle axis (rounded there, where the tube sleeve
starts on the cap) through the floor and the whole front wall, on the side away from the cage:
the bottle is lowered in from the top with the tube sliding down the slot, and the slot keeps
the tube pointing straight away from the cage (the bottle can't rotate).

Two parts joined by two M5 screws, the mesh sandwiched between them:
- outer plate: flat plate with round counterbores for the screw heads (printed lying flat);
- inner part:  plate with hexagonal nut traps plus the cup (printed upright, floor on the bed).

Cage mesh: square holes NET_HOLE x NET_HOLE. The screws sit two mesh pitches apart, so each
goes through its own hole with one more hole between them: the plates clamp two vertical bars.
The plates are a wall thickness taller than a hole on each side, so wherever the screws sit
in their holes, the plates also overlap at least one horizontal bar.

Coordinates of the inner part: cage-facing plate face at y = 0, bottle side towards +y.
Set PART to "inner", "outer" or "both" (both laid out side by side for one print job).
"""

from math import sqrt

from build123d import (
    Align,
    Axis,
    Box,
    Cylinder,
    GeomType,
    Pos,
    RegularPolygon,
    Rot,
    chamfer,
    extrude,
)

PART = "both"

# --- bottle (measured) ---
BOTTLE_D = 41.0  # bottle body diameter
CAP_D = 41.0  # cap diameter (cap height 18 mm, sits in the cup below the bottle body)
TUBE_D = 10.5  # drinking tube diameter (55 mm long, leaves the cap bottom at 45 deg)
TUBE_REACH = 28.0  # from the front edge of the cap to the far end of the tube sleeve

# --- hardware: M5 round-head screws and hex nuts ---
SCREW_D = 5.0
SCREW_L = 30.0  # screw length under the head
HEAD_D = 10.0  # screw head diameter
HEAD_H = 4.0  # screw head height
NUT_AF = 8.0  # nut width across flats
NUT_H = 5.0  # nut height

# --- cage: welded square mesh ---
NET_HOLE = 40.0  # clear size of one mesh hole
BAR_D = 1.5  # mesh wire diameter

# --- holder ---
INNER_T = 12.0  # inner plate thickness (cage face to nut-side face)
WALL = 4.0  # wall thickness around the bottle, floor thickness, ledge width

# --- tolerances ---
FIT = 1.0  # diametral clearance for bottle and cap
HOLE_FIT = 0.4  # diametral clearance for the screw holes
HEX_FIT = 0.3  # across-flats clearance for the nut pockets
HEAD_FIT = 0.6  # diametral clearance for the screw head counterbores
TUBE_FIT = 1.5  # clearance across the tube slot

# --- derived ---
NET_PITCH = NET_HOLE + BAR_D
CAGE_GAP = 2 * BAR_D  # clamped thickness at a wire crossing
HEIGHT = NET_HOLE + 2 * WALL  # plates always overlap a horizontal bar

POCKET_R = (max(BOTTLE_D, CAP_D) + FIT) / 2
TUBE_SLOT_W = TUBE_D + TUBE_FIT
# centre of the slot's rounded end, measured from the bottle axis towards the cage
TUBE_SLOT_BACK = TUBE_REACH - CAP_D / 2 + TUBE_FIT / 2 - TUBE_SLOT_W / 2

BODY_R = POCKET_R + WALL  # outer radius of the cup
BOTTLE_Y = WALL + POCKET_R  # bottle axis distance from the cage-side face

OUTER_T = HEAD_H + WALL  # outer plate thickness (head counterbore + wall)

HEX_AF = NUT_AF + HEX_FIT
HEX_AC = HEX_AF * 2 / sqrt(3)  # across corners
HEAD_R = (HEAD_D + HEAD_FIT) / 2
SCREW_X = NET_PITCH  # screws in holes two pitches apart: ±SCREW_X
CORNER_CHAMFER = WALL / 2  # 45 deg chamfer on the plate ends, side away from the cage
# a full wall between the widest recess (head or nut) and the chamfered plate end
PLATE_W = 2 * (SCREW_X + max(HEAD_R, HEX_AC / 2) + WALL + CORNER_CHAMFER)

assert INNER_T >= NUT_H + WALL, "inner plate too thin for the nut trap"
assert (OUTER_T - HEAD_H) + CAGE_GAP + INNER_T <= SCREW_L, "screws too short for this stack"
assert SCREW_X - HEX_AC / 2 >= BODY_R + WALL / 2, "nut traps run into the cup"

EDGE_CHAMFER = 0.4  # top and bottom edges (elephant-foot relief at the bottom)
LEAD_IN = 1.5  # chamfer on the cup rim


def hex_prism_y(af, length):
    """Hexagonal prism along Y, centred at the origin, a corner pointing up (+Z)."""
    hexagon = RegularPolygon(af / 2, 6, major_radius=False, rotation=90)
    return Rot(90, 0, 0) * extrude(hexagon, amount=length / 2, both=True)


def screw_hole_y(length):
    return Rot(90, 0, 0) * Cylinder((SCREW_D + HOLE_FIT) / 2, length)


def inner_part():
    base = (Align.CENTER, Align.MIN, Align.MIN)
    up = (Align.CENTER, Align.CENTER, Align.MIN)
    plate = Box(PLATE_W, INNER_T, HEIGHT, align=base)
    # plate end edges on the bottle side (away from the cage)
    plate = chamfer(plate.edges().filter_by(Axis.Z).group_by(Axis.Y)[-1], length=CORNER_CHAMFER)
    body = Box(2 * BODY_R, BOTTLE_Y, HEIGHT, align=base)
    body += Pos(0, BOTTLE_Y, 0) * Cylinder(BODY_R, HEIGHT, align=up)
    part = plate + body

    # cup above the closed floor
    part -= Pos(0, BOTTLE_Y, WALL) * Cylinder(POCKET_R, HEIGHT, align=up)

    # tube slot: rounded end just behind the bottle axis, out through the floor and the wall
    # away from the cage, full height
    slot_y = BOTTLE_Y - TUBE_SLOT_BACK
    part -= Pos(0, slot_y, -1) * Cylinder(TUBE_SLOT_W / 2, HEIGHT + 2, align=up)
    part -= Pos(0, slot_y, -1) * Box(
        TUBE_SLOT_W, BODY_R + TUBE_SLOT_BACK + 1, HEIGHT + 2, align=base
    )

    # screw holes and nut traps (nut pockets open on the bottle side)
    for x in (-SCREW_X, SCREW_X):
        part -= Pos(x, INNER_T / 2, HEIGHT / 2) * screw_hole_y(INNER_T + 2)
        part -= Pos(x, INNER_T - NUT_H / 2 + 0.5, HEIGHT / 2) * hex_prism_y(HEX_AF, NUT_H + 1)

    top = part.edges().group_by(Axis.Z)[-1]
    is_rim = [e.geom_type == GeomType.CIRCLE and abs(e.radius - POCKET_R) < 0.01 for e in top]
    part = chamfer([e for e, r in zip(top, is_rim, strict=True) if not r], length=EDGE_CHAMFER)
    rim = [
        e
        for e in part.edges().group_by(Axis.Z)[-1]
        if e.geom_type == GeomType.CIRCLE and abs(e.radius - POCKET_R) < 0.01
    ]
    part = chamfer(rim, length=LEAD_IN)
    part = chamfer(part.edges().group_by(Axis.Z)[0], length=EDGE_CHAMFER)
    return part


def outer_part():
    """Flat plate, printed lying on its cage-side face; head recesses on top."""
    plate = Box(PLATE_W, HEIGHT, OUTER_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # same edges as on the inner part when assembled: plate ends, side away from the cage (top)
    plate = chamfer(plate.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], length=CORNER_CHAMFER)
    for x in (-SCREW_X, SCREW_X):
        plate -= Pos(x, 0, OUTER_T / 2) * Cylinder((SCREW_D + HOLE_FIT) / 2, OUTER_T + 2)
        head = Cylinder(HEAD_R, HEAD_H + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
        plate -= Pos(x, 0, OUTER_T - HEAD_H) * head
    # top long edges to match the bottom (the ends already carry the corner chamfer)
    plate = chamfer(plate.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], length=EDGE_CHAMFER)
    return chamfer(plate.edges().group_by(Axis.Z)[0], length=EDGE_CHAMFER)


if PART == "inner":
    result = inner_part()
elif PART == "outer":
    result = outer_part()
else:
    result = inner_part() + Pos(0, -(HEIGHT / 2 + 10), 0) * outer_part()
