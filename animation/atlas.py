"""Encode native Codex V3 animation and verify each decoded frame."""
import io
import struct
import zlib

import numpy as np
from PIL import Image, ImageChops

from uniform_animation import FRAME_COUNT, FRAME_MS, PERIODS, SCALE, UniformMotion, pose
from align_mikasa import CELL, cell, center_between, clean


ATLAS_SIZE = (1536, 3536)
ACTION_ROWS = (*range(9), *range(11, 17))
MOTION_COUNTS = (PERIODS[0], 144, 144, *PERIODS[3:], *((24,)*6))
RUN_ROWS = frozenset((1, 2, *range(11, 17)))
RUN_FRAMES = 24
RUN_CYCLE_MS = 640
ATLAS_CYCLE_MS = FRAME_COUNT*FRAME_MS
PREVIEW_TICK_MS = 20
PREVIEW_FRAMES = ATLAS_CYCLE_MS//PREVIEW_TICK_MS
LABELS = ("歪头 · 眨眼", "向右小跑", "向左小跑", "抬手打招呼", "蓄力雀跃",
          "吃惊冒汗", "蹭围巾 · 合掌", "托腮 · 翻书", "抵胸 · 敬礼",
          "向上小跑", "向下小跑", "向右上小跑", "向左上小跑",
          "向右下小跑", "向左下小跑")
# Start the preview on meaningful poses while leaving the install texture
# aligned to one clock across all columns.
PREVIEW_PHASES = (40, 10, 22, 12, 15, 12, 56, 16, 63, 6, 18, 9, 21, 10, 22)


def animation_clock():
    """Merge 26/27 ms run events with the unchanged 40 ms action clock."""
    if ATLAS_CYCLE_MS % RUN_CYCLE_MS or ATLAS_CYCLE_MS % PREVIEW_TICK_MS:
        raise ValueError("The run, action and preview clocks must meet at the atlas loop")
    run_events = {round(i*RUN_CYCLE_MS/RUN_FRAMES): i
                  for i in range(ATLAS_CYCLE_MS//RUN_CYCLE_MS*RUN_FRAMES)}
    starts = sorted(set(range(0, ATLAS_CYCLE_MS, FRAME_MS)) | run_events.keys())
    running = 0
    clock = []
    for time, following in zip(starts, (*starts[1:], ATLAS_CYCLE_MS), strict=True):
        running = run_events.get(time, running)
        duration = following-time
        if duration < 13:
            raise ValueError(f"Animation tick is too short for consistent browser playback: {duration}")
        clock.append((time//FRAME_MS, running, duration))
    return tuple(clock)


CLOCK = animation_clock()


def pose_index(atlas_row, frame, count):
    regular, running, _ = frame
    return (running if atlas_row in RUN_ROWS else regular)%count


def read_source(source_path):
    with Image.open(source_path) as source:
        if source.size != (1536, 2288) or source.mode != "RGBA" or source.n_frames != 1:
            raise ValueError("Expected a 1536x2288 RGBA V2 atlas")
        return source.copy()


def frames_from(animation):
    from reactions import blink_run, failure
    reference = Image.new("RGBA", animation.atlas.size)
    reference.paste(clean(pose(animation.rest)), (6*CELL[0], 0))
    for i in range(16):
        reference.paste(clean(animation.gaze(i)), (i%8*CELL[0], (9+i//8)*CELL[1]))
    rows = [tuple(map(clean, frames)) for frames in animation.rows()]
    legacy_failure = rows[5]
    rows[5] = tuple(failure(sprite, i) for i, sprite in enumerate(legacy_failure))
    for index in (1, 2):
        stride = rows[index]
        rows[index] = tuple(blink_run(stride[i % RUN_FRAMES], i, index == 2)
                            for i in range(MOTION_COUNTS[index]))
    return reference, rows, legacy_failure


def check_silhouettes(frames, name):
    margins, crowns = [], []
    for i, sprite in enumerate(frames):
        alpha = sprite.getchannel("A")
        bounds = alpha.getbbox()
        if (not bounds or bounds[0] < 3 or bounds[1] < 6 or
                bounds[2] > CELL[0]-3 or bounds[3] > CELL[1]-3):
            raise ValueError(f"Sprite outside cell margin: {name}/{i}: {bounds}")
        margins.append((bounds[1], CELL[1]-bounds[3]))
        # A small empty border alone will not catch a cropped, flat crown.
        widths = (np.asarray(alpha) >= 128).sum(axis=1)
        crown = int(widths[widths > 0][0])
        if not 0 < crown < 24:
            raise ValueError(f"Flattened crown: {name}/{i}: {crown}px")
        crowns.append(crown)
    return {"min_top_px": min(m[0] for m in margins),
            "min_bottom_px": min(m[1] for m in margins),
            "max_crown_row_px": max(crowns)}


def check_rows(rows, source):
    baseline = cell(source, 0, 6)
    feet = (0, 168, *CELL)
    shoes = baseline.crop(feet).tobytes()
    report = []
    planted = 0
    for row, (poses, expected) in enumerate(zip(rows, MOTION_COUNTS, strict=True)):
        distinct = len({sprite.tobytes() for sprite in poses})
        horizontal = ACTION_ROWS[row] in (1, 2)
        minimum = RUN_FRAMES + 5 if horizontal else expected - 2
        if horizontal:
            changed = [i for i in range(expected)
                       if poses[i].tobytes() != poses[i % RUN_FRAMES].tobytes()]
            if changed != [61, 62, 63, 64, 65]:
                raise ValueError("Expected one five-frame blink per six strides")
        if len(poses) != expected or distinct < minimum or (not horizontal and FRAME_COUNT % expected):
            raise ValueError(f"{LABELS[row]}: expected {expected} frames, got {len(poses)} ({distinct} distinct)")
        item = {"state": LABELS[row], "atlas_row": ACTION_ROWS[row],
                "frames_per_cycle": expected, "distinct_frames": distinct,
                "cycle_ms": RUN_CYCLE_MS * (expected // RUN_FRAMES) if ACTION_ROWS[row] in RUN_ROWS else expected*FRAME_MS,
                **check_silhouettes(poses, LABELS[row])}
        if row in (0, 3, 5, 6, 7, 8):
            for index, sprite in enumerate(poses):
                if sprite.crop(feet).tobytes() != shoes:
                    raise ValueError(f"Foot registration changed in row {row}, frame {index}")
                planted += 1
        elif row != 4:
            centers = [center_between(frame, 30, 60) for frame in poses]
            item["head_drift_px"] = max(centers)-min(centers)
            if item["head_drift_px"] > 3:
                raise ValueError(f"Running head drifts in row {row}")
        report.append(item)
    if any(s.tobytes() != baseline.tobytes() for s in (rows[0][0], rows[4][0], rows[4][-1])):
        raise ValueError("The idle, takeoff and landing drawings must match the neutral pose")
    looks = [cell(source, 9+i//8, i%8) for i in range(16)]
    if any(s.crop(feet).tobytes() != shoes for s in looks):
        raise ValueError("Gaze changed the planted feet")
    return {"states": report, "action_frames": sum(map(len, rows)),
            "scale": SCALE, "planted_action_frames": planted,
            "neutral_takeoff_landing_match": True,
            "gaze": {"planted_frames": len(looks), **check_silhouettes(looks, "gaze")}}


def atlas_frame(source, rows, frame):
    board = Image.new("RGBA", ATLAS_SIZE)
    board.paste(source.crop((0, 9*208, 1536, 11*208)), (0, 9*208))
    board.paste(cell(source, 0, 6), (6*192, 0))
    for row, frames in zip(ACTION_ROWS, rows, strict=True):
        sprite = frames[pose_index(row, frame, len(frames))]
        # Changing columns still selects the same pose. The APNG clock
        # controls in-between frames independently of the client's grid.
        for col in range(4):
            board.paste(sprite, (col*CELL[0], row*CELL[1]))
    return board


def changed_region(rows, before, after):
    bounds = []
    for row, poses in zip(ACTION_ROWS, rows, strict=True):
        a, b = (pose_index(row, frame, len(poses)) for frame in (before, after))
        if a == b:
            continue
        rect = ImageChops.difference(poses[a], poses[b]).getbbox(alpha_only=False)
        if rect is not None:
            x0, y0, x1, y1 = rect
            bounds.append((x0, y0+row*CELL[1], x1+3*CELL[0], y1+row*CELL[1]))
    if not bounds:
        return (0, 0, 1, 1)
    return (min(r[0] for r in bounds), min(r[1] for r in bounds),
            max(r[2] for r in bounds), max(r[3] for r in bounds))


def export_atlas(source, rows, output):
    def chunk(kind, payload):
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

    def static_png(frame):
        stream = io.BytesIO()
        frame.save(stream, format="PNG", compress_level=6)
        data = stream.getvalue()
        position = 8
        header = None
        image_data = bytearray()
        while position < len(data):
            length = struct.unpack_from(">I", data, position)[0]
            kind = data[position+4:position+8]
            payload = data[position+8:position+8+length]
            if kind == b"IHDR":
                header = payload
            elif kind == b"IDAT":
                image_data.extend(payload)
            elif kind == b"IEND":
                break
            position += 12 + length
        if header is None or not image_data:
            raise ValueError("Static PNG encoding did not return image data")
        return header, bytes(image_data)

    with output.open("wb") as destination:
        destination.write(b"\x89PNG\r\n\x1a\n")
        destination.write(chunk(b"IHDR", struct.pack(">II", *ATLAS_SIZE) + b"\x08\x06\x00\x00\x00"))
        destination.write(chunk(b"acTL", struct.pack(">II", len(CLOCK), 0)))
        sequence = 0
        for index, tick in enumerate(CLOCK):
            frame = atlas_frame(source, rows, tick)
            x, y = 0, 0
            # SOURCE clears the previous pose, including transparent areas.
            if index:
                rect = changed_region(rows, CLOCK[index-1], tick)
                x, y = rect[:2]
                frame = frame.crop(rect)
            header, image_data = static_png(frame)
            if header != struct.pack(">II", *frame.size) + b"\x08\x06\x00\x00\x00":
                raise ValueError("Static frame format changed during APNG encoding")
            control = struct.pack(">IIIIIHHBB", sequence, *frame.size, x, y, tick[2], 1000, 0, 0)
            destination.write(chunk(b"fcTL", control))
            sequence += 1
            if index == 0:
                destination.write(chunk(b"IDAT", image_data))
            else:
                destination.write(chunk(b"fdAT", struct.pack(">I", sequence) + image_data))
                sequence += 1
        destination.write(chunk(b"IEND", b""))


def decoded_frame_report(atlas_path, source, rows):
    with Image.open(atlas_path) as atlas:
        if (atlas.format != "PNG" or atlas.mode != "RGBA" or atlas.size != ATLAS_SIZE
                or atlas.n_frames != len(CLOCK) or atlas.info.get("loop") != 0):
            raise ValueError("Encoded atlas did not retain the expected RGBA animation")
        for i, tick in enumerate(CLOCK):
            atlas.seek(i)
            if atlas.info["duration"] != tick[2]:
                raise ValueError(f"Encoded frame {i} changed duration")
            # Full atlas equality also verifies empty cells, neutral gaze
            # and all sixteen look directions on every decoded frame.
            if atlas.tobytes() != atlas_frame(source, rows, tick).tobytes():
                raise ValueError(f"Encoded atlas frame {i} changed a pixel or a cell")
    return {"encoded_frames": len(CLOCK), "regular_frame_ms": FRAME_MS,
            "run_frames": RUN_FRAMES, "run_cycle_ms": RUN_CYCLE_MS,
            "apng_tick_ms": sorted({tick[2] for tick in CLOCK}), "bytes": atlas_path.stat().st_size}
