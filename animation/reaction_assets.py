"""Build the tray action atlas and local native-pose templates from source cels."""
import cv2
import numpy as np
from PIL import Image

from align_mikasa import CELL, cell
from interactions import grid
from reactions import sequences


# The order and lengths are shared with ActionPlayback.Begin in src/Actions.cs.
REACTIONS = (("angry", 68), ("gloom", 92), ("fold", 100), ("sigh", 116),
             ("calm", 48), ("chin", 84))


def build_reactions(model, rows, looks, legacy_failure, destination):
    clips = sequences(model)
    neutral = rows[0][0]
    shoes = neutral.crop((0, 168, *CELL)).tobytes()
    frames = []
    for key, count in REACTIONS:
        track = clips[key]
        if len(track) != count or not all(f.tobytes() == neutral.tobytes() for f in (track[0], track[-1])):
            raise ValueError(f"{key} does not start and end at rest")
        for i, image in enumerate(track):
            x0, y0, x1, y1 = image.getbbox()
            if x0 < 3 or y0 < 6 or x1 > 189 or y1 > 205 or image.crop((0, 168, *CELL)).tobytes() != shoes:
                raise ValueError(f"{key} frame {i} has a clipped edge or shifted foot")
        frames.extend(track)
    frames.extend(rows[5])
    if len(frames) != 540:
        raise ValueError("Unexpected reaction atlas size")
    path = destination / "reactions.png"
    grid(frames).save(path, compress_level=4)
    with Image.open(path) as sheet:
        for i, image in enumerate(frames):
            if cell(sheet, i // 8, i % 8).tobytes() != image.tobytes():
                raise ValueError(f"Reaction {i} changed during encoding")

    # Activity order is defined in src/Reactions.cs. Match both failure
    # drawings so a cached previous sheet can still be recognised.
    groups = (rows[0], rows[4], looks, rows[3], rows[6], rows[7], rows[8],
              (*legacy_failure, *rows[5]))
    mask = np.zeros((CELL[1], CELL[0]), np.uint8)
    table = destination / "recognition.bin"
    with table.open("wb") as stream:
        for kind, group in enumerate(groups, 1):
            for image in group:
                stream.write(bytes([kind]))
                stream.write(np.asarray(image.crop((76, 52, 116, 132)))[:, :, :3].tobytes())
                if kind != 7:  # Always leave the native completion salute in control.
                    mask |= np.asarray(image)[:, :, 3]
    if table.stat().st_size != 528 * (1 + 40 * 80 * 3):
        raise ValueError("Unexpected recognition table length")
    area = cv2.dilate((mask > 0).astype("uint8") * 255, np.ones((3, 3), np.uint8))
    Image.fromarray(area).save(destination / "coverage.png")
    print("Verified 540 reaction frames and 528 pose templates", flush=True)
