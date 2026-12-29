"""Make the offline player from rendered files. No network access or source images needed."""
import base64
import io
import json
from pathlib import Path

from PIL import Image

from align_mikasa import cell, clean
from atlas import CLOCK, pose_index
from interactions import grid
from reaction_assets import REACTIONS
from thought_action import CLOUD_SIZE, with_cloud

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def encode(frames):
    data = io.BytesIO()
    board = grid(frames)
    board.save(data, format="WEBP", lossless=True, method=2, exact=True)
    with Image.open(io.BytesIO(data.getvalue())) as check:
        if check.tobytes() != board.tobytes():
            raise ValueError("WebP round-trip changed the frame sheet")
    return "data:image/webp;base64," + base64.b64encode(data.getvalue()).decode("ascii")


def native_tracks(clips):
    meta = json.loads((ROOT / "pet" / "pet.json").read_bytes())
    filename = BUILD / "pets" / meta["id"] / meta["spritesheetPath"]
    rows = {c["row"]: [None] * c["count"] for c in clips if "row" in c}
    with Image.open(filename) as sheet:
        if sheet.n_frames != len(CLOCK):
            raise ValueError("Unexpected APNG clock")
        for index, tick in enumerate(CLOCK):
            sheet.seek(index)
            for row, sprites in rows.items():
                if row == 9:
                    if index == 0:
                        for i in range(16):
                            sprites[i] = cell(sheet, 9 + i // 8, i % 8)
                    continue
                i = pose_index(row, tick, len(sprites))
                if sprites[i] is None:
                    sprites[i] = cell(sheet, row, 0)
    for c in clips:
        if "row" in c:
            c["image"] = encode(rows[c["row"]])


def local_tracks(clips):
    assets = BUILD / "assets"
    version, t, n, s, tap, lunch = (assets / "action-counts.bin").read_bytes()
    if version != 7 or n != 4:
        raise ValueError("Expected v7 with four portrait variants")
    w, h = CLOUD_SIZE
    offsets = {"squatR": t, "squatL": t + s, "tapR": t + 2 * s,
               "tapL": t + 2 * s + tap, "lunch": t + 2 * s + 2 * tap}
    with Image.open(assets / "reactions.png") as extra:
        offset = 0
        for key, count in REACTIONS:
            clip = next(c for c in clips if c["id"] == key)
            if clip["count"] != count or not clip.get("extra"):
                raise ValueError("Unexpected reaction length for " + key)
            clip["image"] = encode([cell(extra, i // 8, i % 8) for i in range(offset, offset + count)])
            offset += count
    with Image.open(assets / "actions.png") as sheet, Image.open(assets / "clouds.png") as clouds:
        for c in clips:
            if not c.get("local") or c.get("extra"):
                continue
            key = c["id"]
            frames = []
            for i in range(c["count"]):
                if key.startswith("thought"):
                    v = int(key[-1])
                    tile = clouds.crop((v*w, i*h, (v+1)*w, (i+1)*h))
                    sprite = clean(with_cloud(cell(sheet, i//8, i%8), tile))
                else:
                    j = offsets[key] + i
                    sprite = cell(sheet, j//8, j%8)
                frames.append(sprite)
            c["image"] = encode(frames)


def main():
    clips = json.loads((ROOT / "preview" / "clips.json").read_bytes())
    native_tracks(clips)
    local_tracks(clips)
    if len(clips) != 31 or len({c["id"] for c in clips}) != 31 or not all(c.get("image") for c in clips):
        raise ValueError("Incomplete v7.2 preview")
    page = (ROOT / "preview" / "player.html.in").read_text("utf-8")
    payload = json.dumps(clips, ensure_ascii=False).replace("<", "\\u003c")
    output = BUILD / "preview.html"
    output.write_bytes(page.replace("__CLIP_DATA__", payload).encode("utf-8"))
    print(f"Verified {len(clips)} tracks. Wrote {output}")


if __name__ == "__main__":
    main()
