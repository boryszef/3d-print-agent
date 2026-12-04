"""Stackable paint tray for Vallejo dropper bottles.

Two round tiers, centres aligned:
- upper tier: seven bottles, one in the middle and six in a ring;
- lower tier: a larger disc under it holding twelve bottles in a ring around the upper tier.
Every compartment is a plain round hole.

Three vertical holes for M6 threaded rods go through the upper tier (and the pocket roof under
it), in the gaps between every second pair of ring compartments. In a stack they line up, so rods
with nuts can hold the trays at any spacing.

The lower tier is hollow underneath: a pocket open at the bottom, matching the upper tier with a
small clearance, so identical trays stack with the upper tier of one inside the pocket of the next.
The pocket roof needs support when printing.
"""

from math import cos, radians, sin

from build123d import Align, Cylinder, GeomType, Pos, Rot, chamfer

# --- bottle (measured) ---
VALLEJO_DIAMETER = 25.0
VALLEJO_BODY_HEIGHT = 45.0

# --- tray ---
BOTTLE_SPACING = 2.0  # wall between neighbouring holes and between a hole and the outside
HOLE_CLEARANCE = 0.5
FLOOR_THICKNESS = 2.0
LOWER_COUNT = 12  # bottles in the lower ring
STACK_CLEARANCE = 0.2  # gap per side between an upper tier and the pocket it stacks into
EDGE_CHAMFER = 1.0  # 45 deg chamfer on the outer edges and the pocket mouth
ROD_DIAMETER = 6.0  # M6 threaded rod through stacked trays
ROD_CLEARANCE = 0.6  # diametral clearance for the rod holes

hole_diameter = VALLEJO_DIAMETER + HOLE_CLEARANCE
hole_radius = hole_diameter / 2
tier_height = VALLEJO_BODY_HEIGHT / 2
hole_depth = tier_height - FLOOR_THICKNESS
centre_on_floor = (Align.CENTER, Align.CENTER, Align.MIN)

hole = Cylinder(hole_radius, hole_depth + 1, align=centre_on_floor)


def ring(radius, count):
    """Holes evenly spaced on a circle."""
    return [
        Rot(0, 0, 360 / count * i) * Pos(radius, 0, FLOOR_THICKNESS) * hole for i in range(count)
    ]


# --- upper tier: 1 + 6 bottles ---
# Six holes 60 deg apart: neighbours are as far apart as the ring radius.
upper_ring = hole_diameter + BOTTLE_SPACING
upper_radius = upper_ring + hole_radius + BOTTLE_SPACING  # wall outside the ring holes

upper = Cylinder(upper_radius, tier_height, align=centre_on_floor)
upper -= Pos(0, 0, FLOOR_THICKNESS) * hole
for cutter in ring(upper_ring, 6):
    upper -= cutter

# --- lower tier: LOWER_COUNT bottles in a ring around the upper tier ---
# The ring is as small as it can be while the holes keep BOTTLE_SPACING from the upper tier
# (so it doesn't overhang them) and from each other.
lower_ring = max(
    upper_radius + BOTTLE_SPACING + hole_radius,
    (hole_diameter + BOTTLE_SPACING) / (2 * sin(radians(180 / LOWER_COUNT))),
)
lower_radius = lower_ring + hole_radius + BOTTLE_SPACING

lower = Cylinder(lower_radius, tier_height, align=centre_on_floor)
for cutter in ring(lower_ring, LOWER_COUNT):
    lower -= cutter
# Pocket for the upper tier of the tray below. It stops FLOOR_THICKNESS short of the top so a
# solid layer carries this tray's upper tier; a stacked tray rests on the rim of the upper tier
# below it, sitting FLOOR_THICKNESS higher than the lower tiers would allow.
pocket_radius = upper_radius + STACK_CLEARANCE
lower -= Pos(0, 0, -1) * Cylinder(
    pocket_radius, tier_height - FLOOR_THICKNESS + 1, align=centre_on_floor
)

tray = lower + Pos(0, 0, tier_height) * upper

# Chamfer the round outer edges, given as (radius, height): bottom and top of the lower tier, top
# of the upper tier, and the mouth of the pocket underneath (a lead-in when stacking). The inner
# corner where the upper tier meets the lower one stays sharp.
chamfered = [
    (lower_radius, 0),
    (lower_radius, tier_height),
    (upper_radius, 2 * tier_height),
    (pocket_radius, 0),
]
edges = [
    e
    for e in tray.edges().filter_by(GeomType.CIRCLE)
    if any(abs(e.radius - r) < 1e-3 and abs(e.center().Z - z) < 1e-3 for r, z in chamfered)
]
assert len(edges) == len(chamfered), f"expected {len(chamfered)} edges, found {len(edges)}"
tray = chamfer(edges, length=EDGE_CHAMFER)

# --- rod holes ---
# In the gap between two neighbouring ring holes (at 60*i + 30 deg), placed where the rod hole is
# equally far from the outer wall and from both ring holes: on that line, at distance r from
# the centre, the outer wall is upper_radius - r away and each ring hole centre is
# sqrt(r^2 + upper_ring^2 - 2*r*upper_ring*cos30) away; setting
# upper_radius - r = that - hole_radius gives r.
k = upper_radius + hole_radius
rod_ring = (k**2 - upper_ring**2) / (2 * (k - upper_ring * cos(radians(30))))
rod_radius = (ROD_DIAMETER + ROD_CLEARANCE) / 2
assert upper_radius - rod_ring - rod_radius >= 1.2, "wall around the rod holes too thin"
assert rod_ring + rod_radius < pocket_radius, "rod holes must open into the pocket"

rod_hole = Cylinder(rod_radius, 2 * tier_height + 2, align=centre_on_floor)
for i in range(3):
    # every second gap: 30, 150 and 270 deg
    tray -= Rot(0, 0, 120 * i + 30) * Pos(rod_ring, 0, -1) * rod_hole

result = tray
