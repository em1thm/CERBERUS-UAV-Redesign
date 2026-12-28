"""Rebuild a proposed arm interface and check it against the reduced STEP file."""
import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq

HERE = Path(__file__).resolve().parent


def load_parts():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'interfaces.step'
        path.write_bytes(gzip.decompress((HERE/'interfaces.step.gz').read_bytes()))
        parts = cq.importers.importStep(str(path)).val().Solids()
    if len(parts) != 33 or abs(parts[0].BoundingBox().zmin - 66) > 0.01:
        raise ValueError("Unexpected part count or order")
    return parts


def cylinder(r, x, length):
    return cq.Solid.makeCylinder(r, length, (x, 0, 67), (1, 0, 0))


def design():
    # Nominal mating diameter. Fit allowance and retention remain open.
    tube = cylinder(11,112,338).cut(cylinder(10,111,340))
    root = cylinder(14,112,30).fuse(cq.Solid.makeBox(32,24,6,(88,-12,69)))
    root = root.cut(cylinder(11,112,31)).clean()
    tip = cylinder(14,430,20).fuse(cq.Solid.makeBox(32,18,8,(430,-9,79)))
    tip = tip.cut(cylinder(11,429,22)).clean()
    for p in (tube, root, tip):
        if not p.isValid() or len(p.Solids()) != 1:
            raise ValueError('Invalid socket or tube')
    return tube, root, tip


def overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


def evaluate(parts, proposed):
    plate = parts[0]
    for n in range(8):
        post = parts[n+1]
        old, stand, mount = parts[9+3*n:12+3*n]
        tube, root, tip = [s.rotate((0,0,0),(0,0,1),45*n) for s in proposed]
        if abs(old.Volume()-23882.387)>0.01 or abs(mount.BoundingBox().zmin-87)>1e-4:
            raise ValueError('Unexpected source geometry')
        previous = [overlap(old,b) for b in (plate,post,stand)]
        # Compare against the retained local plate, post and motor pad.
        pairs = [(tube,root),(tube,tip),(root,tip)]
        pairs += [(a,b) for a in (tube,root,tip) for b in (plate,post,mount)]
        new = sum(overlap(a,b) for a,b in pairs)
        gap = max(a.distance(b) for a,b in ((plate,root),(root,tube),(tube,tip),(tip,mount)))
        if min(previous)<1 or new>1e-4 or gap>1e-5:
            raise ValueError((n,previous,new,gap))
        yield [n+1,*[round(x,5) for x in previous],round(new,6),round(gap,6)]


if __name__ == '__main__':
    proposed = design()
    rows = list(evaluate(load_parts(),proposed))
    with (HERE/'fit.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['arm','old_tube_plate_mm3','old_tube_post_mm3','old_tube_stand_mm3',
                    'new_local_overlap_mm3','max_mating_gap_mm'])
        w.writerows(rows)
    assembly=cq.Assembly(name='Arm_interface_study')
    for item,label in zip(proposed,('Tube','Root_sleeve','Tip_sleeve')):
        assembly.add(item,name=label)
        print(label,round(item.Volume(),3),'mm3')
    assembly.export(str(HERE/'arm_trial.step'))
    print(*rows,sep='\n')
