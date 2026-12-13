"""Pre-flight checker for Bambu Studio / OrcaSlicer .3mf project files.

Inspects a saved .3mf project before printing: lists every object on the plate
(source file, filament slot/material, per-object support override, real mesh size),
summarises slicer settings, and flags common print-killing traps (same-material
0 mm support weld, PLA on a hot PETG/ASA bed, Bambu Studio's global-support-off
PLA fallback, merged multi-part imports, and bed/height limits).

Usage:
    ./venv/bin/python scripts/check_3mf.py path/to/project.3mf
    ./venv/bin/python scripts/check_3mf.py <part_name>          # newest .3mf in parts/<part_name>/
"""

from __future__ import annotations

import json
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common import printer  # noqa: E402

NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

PLATE_TEMP_KEYS = {
    "Textured PEI Plate": "textured_plate_temp",
    "High Temp Plate": "hot_plate_temp",
    "Smooth PEI Plate / High Temp Plate": "hot_plate_temp",
    "Engineering Plate": "eng_plate_temp",
    "Cool Plate": "cool_plate_temp",
    "Bambu Cool Plate SuperTack": "supertack_plate_temp",
}


@dataclass
class FilamentSlot:
    slot: int  # 1-based slot index (matches slicer UI)
    ftype: str
    colour: str
    preset: str
    bed_temp: float | None
    vitrification: float | None


@dataclass
class PlateObject:
    obj_id: str
    name: str
    extruder: int  # 1-based filament slot
    source_files: list[str]
    overrides: dict[str, str]
    bbox: tuple[float, float, float] | None  # (dx, dy, dz) in mm


def _as_float(val, default: float | None = None) -> float | None:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _as_int(val, default: int = 0) -> int:
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _as_list(val) -> list:
    if isinstance(val, list):
        return val
    return [val] if val is not None else []


def _resolve_target(arg: str) -> Path:
    p = Path(arg)
    if p.is_file():
        return p
    part_dir = ROOT / "parts" / arg
    if part_dir.is_dir():
        cands = sorted(part_dir.glob("*.3mf"), key=lambda f: f.stat().st_mtime, reverse=True)
        if cands:
            return cands[0]
        sys.exit(f"no .3mf files found in {part_dir}")
    sys.exit(f"file or part not found: {arg}")


def _mul_3mf(a: list[float], b: list[float]) -> list[float]:
    """Compose two 3MF row-vector 4x3 transforms: apply `a`, then `b`."""
    # Row-major 4x3: rows 0..2 are linear 3x3, row 3 is translation.
    out = [0.0] * 12
    for r in range(3):
        for c in range(3):
            out[r * 3 + c] = (
                a[r * 3 + 0] * b[0 * 3 + c]
                + a[r * 3 + 1] * b[1 * 3 + c]
                + a[r * 3 + 2] * b[2 * 3 + c]
            )
    for c in range(3):
        out[9 + c] = a[9] * b[0 * 3 + c] + a[10] * b[1 * 3 + c] + a[11] * b[2 * 3 + c] + b[9 + c]
    return out


def _parse_xform(s: str | None) -> list[float]:
    if not s:
        return [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
    vals = [float(v) for v in s.split()]
    return vals if len(vals) == 12 else [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0]


def _mesh_verts(z: zipfile.ZipFile) -> dict[str, list[tuple[float, float, float]]]:
    """Map '<model_path>#<object_id>' -> list of (x, y, z) vertices."""
    out: dict[str, list[tuple[float, float, float]]] = {}
    for mn in sorted(n for n in z.namelist() if n.endswith(".model")):
        try:
            root = ET.fromstring(z.read(mn))
        except ET.ParseError:
            continue
        for obj in root.findall(".//m:object", NS_3MF):
            verts = obj.findall(".//m:vertex", NS_3MF)
            if not verts:
                continue
            pts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in verts]
            out[f"{mn}#{obj.attrib.get('id', '')}"] = pts
            out.setdefault(obj.attrib.get("id", ""), pts)
    return out


def _bbox_of(pts: list[tuple[float, float, float]], xform: list[float] | None = None) -> tuple[float, float, float] | None:
    if not pts:
        return None
    if xform is None:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
    else:
        m = xform
        xs = [x * m[0] + y * m[3] + z * m[6] + m[9] for x, y, z in pts]
        ys = [x * m[1] + y * m[4] + z * m[7] + m[10] for x, y, z in pts]
        zs = [x * m[2] + y * m[5] + z * m[8] + m[11] for x, y, z in pts]
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def _read_filaments(cfg: dict) -> list[FilamentSlot]:
    types = _as_list(cfg.get("filament_type"))
    colours = _as_list(cfg.get("filament_colour"))
    presets = _as_list(cfg.get("filament_settings_id"))
    plate = str(cfg.get("curr_bed_type", "Textured PEI Plate"))
    temp_key = PLATE_TEMP_KEYS.get(plate, "textured_plate_temp")
    temps = _as_list(cfg.get(temp_key) or cfg.get("textured_plate_temp"))
    vits = _as_list(cfg.get("temperature_vitrification"))
    n = max(len(types), len(colours), len(presets))
    slots: list[FilamentSlot] = []
    for i in range(n):
        slots.append(
            FilamentSlot(
                slot=i + 1,
                ftype=str(types[i]) if i < len(types) else "?",
                colour=str(colours[i]) if i < len(colours) else "",
                preset=str(presets[i]) if i < len(presets) else "",
                bed_temp=_as_float(temps[i]) if i < len(temps) else None,
                vitrification=_as_float(vits[i]) if i < len(vits) else None,
            )
        )
    return slots


def _read_objects(z: zipfile.ZipFile, verts_map: dict[str, list[tuple[float, float, float]]]) -> list[PlateObject]:
    # Collect <build><item> transforms and <component> links from 3D/3dmodel.model
    item_xforms: dict[str, list[float]] = {}
    comp_refs: dict[str, list[tuple[str, list[float]]]] = {}
    if "3D/3dmodel.model" in z.namelist():
        mroot = ET.fromstring(z.read("3D/3dmodel.model"))
        p_ns = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"
        for it in mroot.findall(".//m:build/m:item", NS_3MF):
            item_xforms[it.attrib.get("objectid", "")] = _parse_xform(it.attrib.get("transform"))
        for obj in mroot.findall(".//m:object", NS_3MF):
            oid = obj.attrib.get("id", "")
            refs = []
            for c in obj.findall(".//m:component", NS_3MF):
                cpath = c.attrib.get(p_ns, "3D/3dmodel.model").lstrip("/")
                cid = c.attrib.get("objectid", "")
                refs.append((f"{cpath}#{cid}", _parse_xform(c.attrib.get("transform"))))
            if refs:
                comp_refs[oid] = refs

    def placed_bbox(oid: str) -> tuple[float, float, float] | None:
        ix = item_xforms.get(oid)
        if oid in comp_refs:
            all_pts: list[tuple[float, float, float]] = []
            for key, cx in comp_refs[oid]:
                pts = verts_map.get(key) or []
                m = _mul_3mf(cx, ix) if ix else cx
                all_pts.extend(
                    (x * m[0] + y * m[3] + z * m[6] + m[9],
                     x * m[1] + y * m[4] + z * m[7] + m[10],
                     x * m[2] + y * m[5] + z * m[8] + m[11])
                    for x, y, z in pts
                )
            return _bbox_of(all_pts)
        pts = verts_map.get(f"3D/3dmodel.model#{oid}") or verts_map.get(oid) or []
        return _bbox_of(pts, ix)

    if "Metadata/model_settings.config" not in z.namelist():
        objs: list[PlateObject] = []
        if "3D/3dmodel.model" in z.namelist():
            root = ET.fromstring(z.read("3D/3dmodel.model"))
            for obj in root.findall(".//m:object", NS_3MF):
                oid = obj.attrib.get("id", "?")
                name = obj.attrib.get("name", f"object_{oid}")
                objs.append(PlateObject(oid, name, 0, [name], {}, placed_bbox(oid)))
        return objs

    root = ET.fromstring(z.read("Metadata/model_settings.config"))
    out: list[PlateObject] = []
    for obj in root.findall("object"):
        oid = obj.attrib.get("id", "?")
        metas = {m.attrib["key"]: m.attrib.get("value", "") for m in obj.findall("metadata") if "key" in m.attrib}
        name = metas.pop("name", f"object_{oid}")
        ext = _as_int(metas.pop("extruder", 1), 1)
        sources: list[str] = []
        for pt in obj.findall("part"):
            pmetas = {m.attrib["key"]: m.attrib.get("value", "") for m in pt.findall("metadata") if "key" in m.attrib}
            sources.append(pmetas.get("source_file") or pmetas.get("name") or "?")
        out.append(PlateObject(oid, name, ext, sources, metas, placed_bbox(oid)))
    return out


def _slot_by_id(slots: list[FilamentSlot], idx: int) -> FilamentSlot | None:
    return slots[idx - 1] if 1 <= idx <= len(slots) else None


def _is_low_temp(slot: FilamentSlot | None) -> bool:
    if not slot:
        return False
    if slot.ftype.upper().startswith("PLA"):
        return True
    return slot.vitrification is not None and slot.vitrification <= 50.0


def check_3mf(path: Path) -> tuple[list[str], list[str]]:
    """Inspect `path`, print summary, and return `(warnings, notes)`."""
    if not zipfile.is_zipfile(path):
        sys.exit(f"not a valid .3mf (zip) archive: {path}")

    mtime = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(path.stat().st_mtime))
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        verts_map = _mesh_verts(z)
        objects = _read_objects(z, verts_map)

        print(f"3MF: {path}  (saved {mtime})")
        if "Metadata/project_settings.config" not in names:
            print("Type: geometry-only .3mf (no Bambu Studio / OrcaSlicer project settings)")
            for o in objects:
                sz = f"{o.bbox[0]:.1f} x {o.bbox[1]:.1f} x {o.bbox[2]:.1f} mm" if o.bbox else "?"
                print(f"  - {o.name} | {sz}")
            return [], ["geometry-only .3mf (uses your own slicer profile when opened)"]

        cfg = json.loads(z.read("Metadata/project_settings.config"))

    slots = _read_filaments(cfg)
    plate = str(cfg.get("curr_bed_type", "?"))
    walls = cfg.get("wall_loops", "?")
    infill = f"{cfg.get('sparse_infill_density', '?')} {cfg.get('sparse_infill_pattern', '?')}"
    brim = cfg.get("brim_type", "?")
    prime_tower = bool(_as_int(cfg.get("enable_prime_tower", 0)))

    global_sup = bool(_as_int(cfg.get("enable_support", 0)))
    sup_type = cfg.get("support_type", "?")
    sup_style = cfg.get("support_style", "?")
    sup_angle = _as_float(cfg.get("support_threshold_angle"), 0.0)
    sup_base_slot = _as_int(cfg.get("support_filament", 0))
    sup_iface_slot = _as_int(cfg.get("support_interface_filament", 0))
    top_z = _as_float(cfg.get("support_top_z_distance"), 0.0) or 0.0
    bot_z = _as_float(cfg.get("support_bottom_z_distance"), 0.0) or 0.0
    top_iface_n = _as_int(cfg.get("support_interface_top_layers", 0))
    bot_iface_n = _as_int(cfg.get("support_interface_bottom_layers", 0))
    iface_sp = _as_float(cfg.get("support_interface_spacing"), 0.0) or 0.0
    xy_dist = _as_float(cfg.get("support_object_xy_distance"), 0.0) or 0.0
    base_sp = _as_float(cfg.get("support_base_pattern_spacing"), 0.0) or 0.0

    # Determine which objects actually have supports enabled
    sup_objects = []
    for o in objects:
        if "enable_support" in o.overrides:
            if _as_int(o.overrides["enable_support"]):
                sup_objects.append(o)
        elif global_sup:
            sup_objects.append(o)
    any_sup = bool(sup_objects)

    # Determine actually used filament slots
    used_slot_ids: set[int] = {o.extruder for o in objects if o.extruder > 0}
    if any_sup:
        if sup_base_slot > 0:
            used_slot_ids.add(sup_base_slot)
        if sup_iface_slot > 0 and (top_iface_n > 0 or bot_iface_n > 0):
            used_slot_ids.add(sup_iface_slot)

    used_temps = [
        s.bed_temp for sid in used_slot_ids if (s := _slot_by_id(slots, sid)) and s.bed_temp is not None
    ]
    eff_bed_temp = max(used_temps) if used_temps else None

    print(
        f"Plate: {plate}"
        + (f" ({eff_bed_temp:.0f} C effective)" if eff_bed_temp is not None else "")
        + f" | Walls: {walls} | Infill: {infill} | Brim: {brim} | Prime tower: {'ON' if prime_tower else 'OFF'}"
    )

    base_label = (
        f"Slot {sup_base_slot} ({_slot_by_id(slots, sup_base_slot).ftype})"
        if sup_base_slot > 0 and _slot_by_id(slots, sup_base_slot)
        else "Default (part)"
    )
    iface_label = (
        f"Slot {sup_iface_slot} ({_slot_by_id(slots, sup_iface_slot).ftype})"
        if sup_iface_slot > 0 and _slot_by_id(slots, sup_iface_slot)
        else "Default (part)"
    )
    print(
        f"Support: global={'ON' if global_sup else 'OFF'} (active on {len(sup_objects)}/{len(objects)} objects) | "
        f"{sup_type} / {sup_style} / {sup_angle:g} deg"
    )
    if any_sup:
        print(
            f"  Base: {base_label} | Interface: {iface_label} (top={top_iface_n}, bot={bot_iface_n}) | "
            f"Z top/bot={top_z:g}/{bot_z:g} mm | iface spacing={iface_sp:g} mm | XY={xy_dist:g} mm | base spacing={base_sp:g} mm"
        )

    print("Filaments used:")
    for sid in sorted(used_slot_ids):
        s = _slot_by_id(slots, sid)
        if s:
            bt = f"{s.bed_temp:.0f} C" if s.bed_temp is not None else "?"
            vt = f"softens {s.vitrification:.0f} C" if s.vitrification is not None else ""
            print(f"  Slot {s.slot}: {s.ftype:<7} {s.colour:<8} bed {bt:<5} {vt}  ({s.preset})")

    # Part count summary by source file
    all_sources = [sf for o in objects for sf in o.source_files]
    counts = Counter(all_sources)
    print(f"Parts ({len(all_sources)} total across {len(objects)} object(s)):")
    for sf, cnt in counts.most_common():
        print(f"  {cnt}x  {sf}")

    print("Objects:")
    for idx, o in enumerate(objects, 1):
        s = _slot_by_id(slots, o.extruder)
        slot_txt = f"Slot {o.extruder} ({s.ftype} {s.colour})" if s else f"Slot {o.extruder}"
        sup_flag = (
            f"support={'ON' if _as_int(o.overrides['enable_support']) else 'OFF'}*"
            if "enable_support" in o.overrides
            else f"support={'ON' if global_sup else 'OFF'}"
        )
        sz = f"{o.bbox[0]:.1f}x{o.bbox[1]:.1f}x{o.bbox[2]:.1f} mm" if o.bbox else "?"
        src = o.source_files[0] if len(o.source_files) == 1 else f"{len(o.source_files)} merged parts"
        print(f"  {idx:>2}. {o.name:<28} | {src:<38} | {slot_txt:<22} | {sup_flag:<12} | {sz}")

    # --- Automated pre-flight hazard checks ---
    warnings: list[str] = []
    notes: list[str] = []

    # 1. Merged multi-part imports
    for o in objects:
        if len(o.source_files) > 1:
            warnings.append(
                f"Object '{o.name}' merges {len(o.source_files)} parts into one object -- "
                "right-click -> Split -> To Objects so each part can be configured cleanly."
            )

    # 2. Bambu Studio quirk: global support OFF + per-object support ON + global PLA interface override
    if not global_sup and sup_objects and (sup_iface_slot > 0 or sup_base_slot > 0):
        warnings.append(
            "Global Support is OFF while per-object supports are ON with a global Support Base/Interface filament -- "
            "Bambu Studio can ignore the global support filament override and fall back to the part's own filament! "
            "Leave Global Support ON and disable supports per-object on unsupported parts, then check Preview -> Filament."
        )

    # 3. Same-material 0 mm Z-distance weld trap
    if any_sup:
        for o in sup_objects:
            part_slot = _slot_by_id(slots, o.extruder)
            eff_iface = _slot_by_id(slots, sup_iface_slot) if sup_iface_slot > 0 else part_slot
            eff_base = _slot_by_id(slots, sup_base_slot) if sup_base_slot > 0 else part_slot
            same_top = eff_iface and part_slot and eff_iface.ftype == part_slot.ftype
            same_bot = (
                (eff_iface if bot_iface_n > 0 else eff_base)
                and part_slot
                and (eff_iface if bot_iface_n > 0 else eff_base).ftype == part_slot.ftype
            )
            obj_top_z = _as_float(o.overrides.get("support_top_z_distance"), top_z)
            obj_bot_z = _as_float(o.overrides.get("support_bottom_z_distance"), bot_z)
            if same_top and (obj_top_z is not None and obj_top_z < 0.12):
                warnings.append(
                    f"Same-material support ({part_slot.ftype} on {part_slot.ftype}) with Top Z distance = "
                    f"{obj_top_z:g} mm on '{o.name}' -- will WELD solid! Use ~0.20-0.22 mm Z distance."
                )
                break
            if same_bot and (obj_bot_z is not None and obj_bot_z < 0.12):
                warnings.append(
                    f"Same-material support ({part_slot.ftype} on {part_slot.ftype}) with Bottom Z distance = "
                    f"{obj_bot_z:g} mm on '{o.name}' -- will WELD solid! Use ~0.20-0.22 mm Z distance."
                )
                break
        # Same-material dense 0 mm interface spacing
        if sup_iface_slot == 0 and (top_iface_n > 0 or bot_iface_n > 0) and iface_sp < 0.2:
            warnings.append(
                f"Same-material support with Interface spacing = {iface_sp:g} mm -- solid interface bonds tightly; "
                "use >= 0.4-0.5 mm spacing for clean snap-off."
            )

    # 4. Low-temp support filament (PLA) paired with hot PETG/ASA bed
    if any_sup and eff_bed_temp is not None:
        base_s = _slot_by_id(slots, sup_base_slot) if sup_base_slot > 0 else None
        iface_s = _slot_by_id(slots, sup_iface_slot) if sup_iface_slot > 0 else None
        if _is_low_temp(base_s) and eff_bed_temp > 65.0:
            warnings.append(
                f"Support Base uses {base_s.ftype} on a {eff_bed_temp:.0f} C bed (softens ~{base_s.vitrification or 45:.0f} C) -- "
                "PLA on a hot PEI bed stays gummy and peels off! Set Support Base = Default (part material) and use PLA on Interface only."
            )
        if (_is_low_temp(base_s) or _is_low_temp(iface_s)) and eff_bed_temp > 72.0:
            warnings.append(
                f"Bed temp is {eff_bed_temp:.0f} C with PLA loaded -- risk of 'chamber too hot' warning & PLA heat-creep; "
                "drop bed temp to <= 70 C and crack the lid/door."
            )
        part_types = {_slot_by_id(slots, o.extruder).ftype for o in sup_objects if _slot_by_id(slots, o.extruder)}
        if _is_low_temp(iface_s) and bot_iface_n > 0 and any(t != iface_s.ftype for t in part_types):
            notes.append(
                f"Bottom support interface uses {iface_s.ftype} ({bot_iface_n} layers) under {'/'.join(sorted(part_types))} -- "
                "narrow supports starting on top of a part can detach/curl off slippery PLA; consider Bottom interface layers = 0 + Bottom Z = 0.22 mm."
            )

    # 5. Multiple part filament slots (catch accidental wrong color/material)
    part_slots = {o.extruder for o in objects if o.extruder > 0}
    if len(part_slots) > 1:
        notes.append(f"Objects are assigned to multiple filament slots: {sorted(part_slots)} -- confirm intentional.")

    # 6. Bed fit against common/printer.py
    dual_active = len(used_slot_ids) > 1 and hasattr(printer, "BED_DUAL_NOZZLE")
    bed_x, bed_y = printer.BED_DUAL_NOZZLE if dual_active else printer.BED
    for o in objects:
        if not o.bbox:
            continue
        dx, dy, dz = o.bbox
        if dz > printer.MAX_Z:
            warnings.append(f"Object '{o.name}' height {dz:.1f} mm exceeds {printer.NAME} MAX_Z ({printer.MAX_Z} mm).")
        if dx > bed_x + 0.5 or dy > bed_y + 0.5:
            warnings.append(
                f"Object '{o.name}' placed footprint ({dx:.1f} x {dy:.1f} mm) exceeds {printer.NAME} "
                f"{'dual-nozzle ' if dual_active else ''}bed ({bed_x:g} x {bed_y:g} mm)."
            )

    print()
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  [!] {w}")
    else:
        print("OK: no pre-flight slicer hazards detected.")
    for n in notes:
        print(f"  [i] {n}")
    return warnings, notes


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    target = _resolve_target(sys.argv[1])
    warnings, _ = check_3mf(target)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
