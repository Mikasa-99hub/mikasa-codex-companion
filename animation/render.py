"""Offline builder for the native animation and Windows companion resources."""
import argparse
import json
from pathlib import Path
import shutil

import atlas
from align_mikasa import cell
from interactions import build_helper
from reaction_assets import build_reactions
from poses import generate
from uniform_animation import UniformMotion

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "inputs"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("pet", "helper"), help="Render a single target")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Keep validation enabled. Run without -O.")
    source = INPUTS / "uniform-spritesheet.webp"
    if not source.is_file():
        parser.error("Missing inputs/uniform-spritesheet.webp. See README.md for the input contract.")
    output = ROOT / "build"
    manifest = ROOT / "pet" / "pet.json"
    meta = json.loads(manifest.read_bytes())
    pet = output / "pets" / meta["id"]
    assets = output / "assets"
    if args.only != "pet":
        for name in ("eren-faces.png", "tray.ico", "scarf.ico"):
            if not (INPUTS / name).is_file():
                parser.error(f"Missing inputs/{name}. See README.md.")
    for target, skip in ((pet, "helper"), (assets, "pet")):
        if args.only != skip and target.exists():
            parser.error(f"Move the previous output before building again: {target}")
    print("Preparing native poses and checking registration", flush=True)
    model = UniformMotion(atlas.read_source(source))
    reference, rows, legacy_failure = atlas.frames_from(model)
    atlas.check_rows(rows, reference)
    if args.only != "helper":
        print("Rendering Codex V3 atlas", flush=True)
        pet.mkdir(parents=True)
        target = pet / meta["spritesheetPath"]
        atlas.export_atlas(reference, rows, target)
        print(atlas.decoded_frame_report(target, reference, rows), flush=True)
        shutil.copyfile(manifest, pet / manifest.name)
    if args.only != "pet":
        print("Rendering companion sheets", flush=True)
        looks = [cell(reference, 9 + i // 8, i % 8) for i in range(16)]
        generate(assets, rows[0], looks)
        build_reactions(model, rows, looks, legacy_failure, assets)
        build_helper(model, assets)
        for name in ("tray.ico", "scarf.ico"):
            shutil.copyfile(INPUTS / name, assets / name)


if __name__ == "__main__":
    main()
