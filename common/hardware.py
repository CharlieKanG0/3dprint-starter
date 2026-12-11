"""Standard hardware dimensions: counterbored bolts, heat-set inserts, disc magnets.

Clearance-hole and counterbore values are the usual ISO medium-fit numbers
for ISO 4762 socket-head cap screws (ISO 273 clearance class "medium",
counterbore diameter = nominal head diameter + ~1mm, counterbore depth =
nominal head height with no extra margin -- the screw head sits flush with
the counterbore floor).

Heat-set insert hole dimensions vary meaningfully by brand and length --
treat HEATSET as a starting point and confirm against the specific insert's
datasheet before cutting a part you intend to actually use. Update the
table with what you measure works.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CounterboreSpec:
    clearance_dia: float  # through-hole diameter for the bolt shank
    counterbore_dia: float  # recess diameter, clears the screw head
    counterbore_depth: float  # recess depth


COUNTERBORE: dict[str, CounterboreSpec] = {
    "M3": CounterboreSpec(clearance_dia=3.4, counterbore_dia=6.5, counterbore_depth=3.0),
    "M4": CounterboreSpec(clearance_dia=4.5, counterbore_dia=8.0, counterbore_depth=4.0),
    "M5": CounterboreSpec(clearance_dia=5.5, counterbore_dia=9.5, counterbore_depth=5.0),
    "M6": CounterboreSpec(clearance_dia=6.6, counterbore_dia=11.0, counterbore_depth=6.0),
    "M8": CounterboreSpec(clearance_dia=9.0, counterbore_dia=14.0, counterbore_depth=8.0),
}


@dataclass(frozen=True)
class HexNutSpec:
    across_flats: float  # wrench size, nominal
    thickness: float  # standard (non-nyloc) nut height


# ISO 4032 regular hex nuts. Pocket these with FIT["slip"] added to each side
# of the across-flats so the nut drops in but can't spin.
HEX_NUT: dict[str, HexNutSpec] = {
    "M5": HexNutSpec(across_flats=8.0, thickness=4.7),
    "M6": HexNutSpec(across_flats=10.0, thickness=5.2),
    "M8": HexNutSpec(across_flats=13.0, thickness=6.8),
    "M10": HexNutSpec(across_flats=16.0, thickness=8.4),
}

# ISO 10511 nyloc (prevailing-torque) nuts: same across-flats, taller.
NYLOC_NUT: dict[str, HexNutSpec] = {
    "M5": HexNutSpec(across_flats=8.0, thickness=5.0),
    "M6": HexNutSpec(across_flats=10.0, thickness=6.0),
    "M8": HexNutSpec(across_flats=13.0, thickness=8.0),
    "M10": HexNutSpec(across_flats=16.0, thickness=10.0),
}


@dataclass(frozen=True)
class WasherSpec:
    inner_dia: float
    outer_dia: float
    thickness: float


# ISO 7089 standard flat washers.
FLAT_WASHER: dict[str, WasherSpec] = {
    "M6": WasherSpec(inner_dia=6.4, outer_dia=12.0, thickness=1.6),
    "M8": WasherSpec(inner_dia=8.4, outer_dia=16.0, thickness=1.6),
    "M10": WasherSpec(inner_dia=10.5, outer_dia=20.0, thickness=2.0),
}

# ISO 7093 / DIN 9021 wide load-spreading ("fender") washers -- preferred under
# bolts clamping onto ASA-CF / PETG-CF to keep bearing stress low and limit creep.
FENDER_WASHER: dict[str, WasherSpec] = {
    "M6": WasherSpec(inner_dia=6.4, outer_dia=18.0, thickness=1.6),
    "M8": WasherSpec(inner_dia=8.4, outer_dia=24.0, thickness=2.0),
    "M10": WasherSpec(inner_dia=10.5, outer_dia=30.0, thickness=2.5),
}

# DIN 127 B split spring washers, under a knob or nut that clamps plastic: they take up some of the
# creep. They slow loosening, they don't stop it -- pair them with a hard stop or a safety cord.
SPRING_WASHER: dict[str, WasherSpec] = {
    "M5": WasherSpec(inner_dia=5.1, outer_dia=9.2, thickness=1.2),
    "M6": WasherSpec(inner_dia=6.1, outer_dia=11.8, thickness=1.6),
    "M8": WasherSpec(inner_dia=8.1, outer_dia=14.8, thickness=2.0),
}

# ISO 4017 hex-head bolt heads, for a pocket that captures the head so the bolt
# can't spin (thickness = head height).
HEX_HEAD: dict[str, HexNutSpec] = {
    "M5": HexNutSpec(across_flats=8.0, thickness=3.5),
    "M6": HexNutSpec(across_flats=10.0, thickness=4.0),
    "M8": HexNutSpec(across_flats=13.0, thickness=5.3),
    "M10": HexNutSpec(across_flats=16.0, thickness=6.4),
    # ASME B18.2.1 hex cap screw, 1/4"-20 UNC (the camera / tripod thread): 7/16" A/F, 5/32" head.
    "1/4-20": HexNutSpec(across_flats=11.11, thickness=3.97),
}


@dataclass(frozen=True)
class HeatsetSpec:
    hole_dia: float
    hole_depth: float


HEATSET: dict[str, HeatsetSpec] = {
    "M3": HeatsetSpec(hole_dia=4.2, hole_depth=5.0),
    "M4": HeatsetSpec(hole_dia=5.6, hole_depth=6.0),
    "M5": HeatsetSpec(hole_dia=6.4, hole_depth=8.0),
    "M6": HeatsetSpec(hole_dia=8.1, hole_depth=9.5),
}


@dataclass(frozen=True)
class MagnetSpec:
    dia: float
    thickness: float  # magnetised through the thickness


# Axially magnetised N52 disc magnets, keyed "<dia>x<thickness>". Glue them into a FIT["slip"] pocket
# (CA glue); facing pairs must show opposite poles -- check before the glue sets.
DISC_MAGNET: dict[str, MagnetSpec] = {
    "6x3": MagnetSpec(dia=6.0, thickness=3.0),
    "8x3": MagnetSpec(dia=8.0, thickness=3.0),
    "10x3": MagnetSpec(dia=10.0, thickness=3.0),
}


@dataclass(frozen=True)
class SuctionCupSpec:
    dia: float  # cup diameter on the glass
    head_dia: float  # mushroom head on the stem
    head_t: float  # head thickness
    neck_dia: float  # stem between the cup and the head
    neck_len: float  # free neck length: the most a keyhole lip can be
    pressed: float  # glass to the base of the neck with the cup pressed flat (sets a part's gap to the glass)


# Mushroom-head suction cups (the cheap clear PVC kind sold in packs), keyed by cup diameter. ASSUMED 2026-12-01
# from typical listings -- they vary by seller: measure yours and correct the row. A part holds one by a keyhole:
# the head goes through the round end and slides along a neck-wide slot, behind a lip no thicker than neck_len.
SUCTION_CUP: dict[str, SuctionCupSpec] = {
    "30": SuctionCupSpec(dia=30.0, head_dia=7.5, head_t=2.5, neck_dia=4.0, neck_len=2.5, pressed=4.0),
    "40": SuctionCupSpec(dia=40.0, head_dia=9.0, head_t=3.0, neck_dia=5.0, neck_len=3.0, pressed=5.0),
}
