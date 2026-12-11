"""Back-of-envelope strength checks for printed parts: is a wall, arm or plate strong enough?

A printed part is weakest ACROSS its layers (the bond between one layer and the next), often half as
strong as along them, and car interiors get hot enough to soften PETG/ASA. So a check names the load,
the simple beam it acts on, and which way the stress runs relative to the layers:

    from common.strength import bending_stress, check_safety

    s = bending_stress(force=20, lever=45, width=78, thickness=10)        # N, mm -> MPa
    check_safety("plate, phone pulled off", s, "PETG-CF", across_layers=True)

`bending_stress` is the textbook cantilever: a rectangular section of `width` x `thickness`, the load
`lever` mm from where it is held (6 F L / (b t^2)). A wall held on three edges is far stiffer than that;
`strip_stress` is a simple estimate for it (a strip at the free edge, fixed at both ends, load spread
over a strip as tall as half its span). `tube_bending_stress` covers a round socket or post bent at
its root. For a knob-clamped toothed joint, `clamp_from_torque` gives the clamp force and
`teeth_slip_torque` what the teeth hold before they ride over. These are estimates to catch a part that is clearly too thin,
not a substitute for a test print; print the part and load it by hand before trusting it in a car.

Strengths below are ASSUMED ballpark values for 0.4 mm / 0.2 mm FDM prints at 100% wall contact,
from typical filament datasheets (Bambu, Polymaker, Prusament) rounded DOWN. Check your spool's TDS and
fold better numbers in here, not into a part.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PrintedStrength:
    in_layer: float  # MPa, tensile, along the printed layers
    across_layers: float  # MPa, tensile, across the layer bond (Z for a part printed flat)
    softens_c: float  # deg C, roughly where it starts to sag under load (HDT, ASSUMED)
    density: float = 1.1  # g/cm^3, solid (typical datasheet)


MATERIALS: dict[str, PrintedStrength] = {
    "PETG": PrintedStrength(in_layer=40.0, across_layers=20.0, softens_c=70.0, density=1.27),
    "PETG-CF": PrintedStrength(in_layer=45.0, across_layers=15.0, softens_c=75.0, density=1.25),
    "ASA": PrintedStrength(in_layer=35.0, across_layers=18.0, softens_c=90.0, density=1.07),
    "ASA-CF": PrintedStrength(in_layer=40.0, across_layers=15.0, softens_c=95.0, density=1.09),
}

# Printed plastic creeps, has voids, and a parked car can reach 60+ C inside: keep 4x below the
# room-temperature strength by default.
DEFAULT_SAFETY = 4.0
OVERBUILT = 3.0  # a section this many times past the factor it needs is carrying weight it doesn't use


def bending_stress(force: float, lever: float, width: float, thickness: float) -> float:
    """Peak bending stress (MPa) in a rectangular cantilever: `force` N at `lever` mm from the support,
    section `width` x `thickness` mm, bent about its thin direction."""
    assert width > 0 and thickness > 0 and lever >= 0
    return 6.0 * force * lever / (width * thickness**2)


def tube_bending_stress(moment: float, od: float, bore: float = 0.0) -> float:
    """Peak bending stress (MPa) in a round tube (or rod, bore=0) of outer diameter `od` mm, bent by
    `moment` N.mm: M / Z with Z = pi (od^4 - bore^4) / (32 od). A socket, post or boss at its root."""
    assert od > bore >= 0
    return moment * 32.0 * od / (3.141592653589793 * (od**4 - bore**4))


def strip_stress(force: float, span: float, thickness: float) -> float:
    """Peak bending stress (MPa) in a wall held on three edges, pushed at the middle of its free edge:
    a strip along the free edge, fixed at both ends (`span` mm apart), as tall as span/2."""
    assert span > 0 and thickness > 0
    moment = force * span / 8.0  # fixed-fixed beam, point load at mid-span
    return 6.0 * moment / ((span / 2.0) * thickness**2)


def check_safety(name: str, stress: float, material: str, across_layers: bool, need: float = DEFAULT_SAFETY) -> float:
    """Print and assert the safety factor (strength / stress) for one load case; returns it."""
    m = MATERIALS[material]
    strength = m.across_layers if across_layers else m.in_layer
    sf = strength / stress if stress > 0 else float("inf")
    way = "across layers" if across_layers else "along layers"
    heavy = ", overbuilt: slim it or say what sizes it" if sf > OVERBUILT * need else ""
    print(f"strength: {name}: {stress:.1f} MPa {way} vs {strength:.0f} -> safety factor {sf:.1f} (need {need:.0f}{heavy})")
    assert sf >= need, f"{name}: safety factor {sf:.1f} < {need} -- thicken it or change the load path"
    return sf


def weigh(volumes: dict[str, float], material: str) -> float:
    """Print what each printed body (name -> mm^3) weighs if solid, and the total; returns total grams.
    An upper bound: infill makes the real print lighter."""
    grams = {k: v / 1000.0 * MATERIALS[material].density for k, v in volumes.items()}
    total = sum(grams.values())
    print(f"weight ({material}, solid): " + ", ".join(f"{k} {g:.0f} g" for k, g in grams.items()) + f" = {total:.0f} g")
    return total


def clamp_from_torque(torque_nm: float, bolt_d: float, nut_factor: float = 0.2) -> float:
    """Clamp force (N) a bolt or knob gives at `torque_nm` (N*m): F = T / (K d), K ~0.2 for dry steel.
    Hand-turned star knobs: ~1.5 N*m on a 32 mm knob is a firm twist, 2.5 a hard one."""
    return torque_nm * 1000.0 / (nut_factor * bolt_d)


def teeth_slip_torque(clamp_n: float, r_mean: float, mu: float = 0.3, flank_deg: float = 45.0) -> float:
    """Torque (N*m) a clamped face-tooth joint (common/face_teeth.py, 45 deg flanks) holds before it
    rides over a tooth: T = F r_mean tan(flank + atan(mu))."""
    import math
    return clamp_n * r_mean / 1000.0 * math.tan(math.radians(flank_deg) + math.atan(mu))
