"""Build v7 logical actions with a shared body track and four portrait strips."""
import hashlib
import json
from PIL import Image

from uniform_animation import CELL, cell
from align_mikasa import clean
from atlas import check_silhouettes

def grid(frames):
    board = Image.new("RGBA", (CELL[0]*8, CELL[1]*((len(frames)+7)//8)))
    for i, frame in enumerate(frames):
        board.paste(frame, (i%8*CELL[0], i//8*CELL[1]))
    return board


def build_helper(animation, destination):
    from squat_action import squat_frames
    from thought_action import CLOUD_SIZE, thought_layers, with_cloud
    from uniform_animation import pose
    from campus_actions import high_five, lunch_frames

    with Image.open(destination/"poses.png") as gazes:
        right=tuple(map(clean,high_five(animation,gazes,1)))
        left=tuple(map(clean,high_five(animation,gazes,-1)))
    lunch=tuple(map(clean,lunch_frames(animation)))
    tap,lunch_count=len(right),len(lunch)
    neutral=clean(pose(animation.rest))
    body,clouds=thought_layers(animation)
    body=tuple(map(clean,body))
    thoughts=tuple(tuple(clean(with_cloud(sprite,tile)) for sprite,tile in zip(body,row,strict=True))
                   for row in clouds)
    squats=tuple(tuple(map(clean,squat_frames(animation,d))) for d in (1,-1))
    report={}
    with Image.open(destination/"poses.png") as gazes:
        assert right[0].tobytes()==cell(gazes,6,4).tobytes()
        assert left[0].tobytes()==cell(gazes,7,4).tobytes()
    rows=(*thoughts,*squats,right,left,lunch)
    names=(*(f"thought-{k}" for k in range(len(thoughts))),"squat-right","squat-left","tap-right","tap-left","lunch")
    for name,frames in zip(names,rows,strict=True):
        assert frames[0].tobytes()==frames[-1].tobytes()
        if not name.startswith("tap-"):
            assert frames[0].tobytes()==neutral.tobytes(),name
        feet=(72,192,120,208) if name.startswith("squat") else (0,168,*CELL)
        assert len({f.crop(feet).tobytes() for f in frames})==1,name
        report[name]=dict(total=len(frames),unique=len({f.tobytes() for f in frames}),
                          **check_silhouettes(frames,name))
    for i in range(len(thoughts[0])):
        assert len({row[i].crop((62,0,*CELL)).tobytes() for row in thoughts})==1
    assert len({row[60].tobytes() for row in thoughts})==len(thoughts)
    # One set of 144 full body cels plus four small cloud strips. Rebuild
    # all variants from the saved layers and compare against the preview.
    full=tuple(image for row in (body,*squats,right,left,lunch) for image in row)
    width,height=CLOUD_SIZE
    tiles=Image.new("RGBA",(width*len(clouds),height*len(body)))
    for v,row in enumerate(clouds):
        for i,tile in enumerate(row):
            tiles.paste(tile,(width*v,height*i))
    tilefile=destination/"clouds.png"
    tiles.save(tilefile,compress_level=6)
    target=destination/"actions.png"
    grid(full).save(target,compress_level=5)
    with Image.open(target) as decoded:
        assert decoded.height <= 32767
        for i,sprite in enumerate(full):
            assert cell(decoded,i//8,i%8).tobytes()==sprite.tobytes(),i
    assert len({len(row) for row in thoughts})==len({len(row) for row in squats})==1
    with Image.open(tilefile) as result:
        for v,row in enumerate(thoughts):
            for i,expected in enumerate(row):
                tile=result.crop((v*width,i*height,(v+1)*width,(i+1)*height))
                assert clean(with_cloud(body[i],tile)).tobytes()==expected.tobytes(),(v,i)
    report.update(clouds=len(body)*len(clouds),cloud_sha256=hashlib.sha256(tilefile.read_bytes()).hexdigest())
    header=bytes((7,len(thoughts[0]),len(thoughts),len(squats[0]),tap,lunch_count))
    (destination/"action-counts.bin").write_bytes(header)
    report.update(tap_and_lunch_frames=2*tap+lunch_count,decoded=len(full),sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    (destination/"helper-check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report,flush=True)
    return thoughts, squats, right, left, lunch
