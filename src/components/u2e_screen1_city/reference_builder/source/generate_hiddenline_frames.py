from pathlib import Path
import json, math, argparse
import numpy as np
from numba import njit
from PIL import Image
from u2e_scene import U2EScene, project, clip_line_near, clip_polygon_near

ROOT = Path(__file__).resolve().parent.parent
SCENE = ROOT / 'reference' / 'original_u2e_subset' / 'SecondReality-master' / 'VISU' / 'C' / 'SCENE'
BUILD = ROOT / 'build'; BUILD.mkdir(parents=True, exist_ok=True)
DIAG = ROOT / 'diagnostics'; DIAG.mkdir(parents=True, exist_ok=True)
W, H = 256, 192
NEAR = 512.0
DIAG_FRAMES = {0, 120, 240, 360, 480, 600, 900, 1200, 1500, 1800}
CLASS_RGB = {
    0: (0, 0, 0),
    1: (65, 70, 180),      # dark blue
    2: (120, 118, 241),    # light blue
    3: (101, 219, 239),    # cyan
    4: (0, 0, 0),          # reserved; ship remains black wireframe cutout
}


def face_class(poly3):
    """Single SCREEN1 color class per filled face. Prioritize shape readability.
    3 = top/bright, 2 = side/mid, 1 = front/far/dark.
    Apply only a mild far-distance darkening so orientation remains readable.
    """
    if len(poly3) < 3:
        return 2
    v0 = np.asarray(poly3[0], dtype=np.float64)
    v1 = np.asarray(poly3[1], dtype=np.float64)
    v2 = np.asarray(poly3[2], dtype=np.float64)
    n = np.cross(v1 - v0, v2 - v0)
    ax = np.abs(n)
    if ax[1] >= ax[0] and ax[1] >= ax[2]:
        cls = 3  # top/bottom surfaces brightest
    elif ax[0] >= ax[2]:
        cls = 2  # lateral side surfaces mid
    else:
        cls = 1  # front/back surfaces darkest
    zavg = float(np.mean([p[2] for p in poly3]))
    if zavg > 32000 and cls > 1:
        cls -= 1
    return cls


@njit(cache=True)
def _raster_triangle_fill_numba(qbuf, classbuf, x0,y0,q0,x1,y1,q1,x2,y2,q2,cls):
    minx = max(0, int(math.floor(min(x0,x1,x2))))
    maxx = min(W-1, int(math.ceil(max(x0,x1,x2))))
    miny = max(0, int(math.floor(min(y0,y1,y2))))
    maxy = min(H-1, int(math.ceil(max(y0,y1,y2))))
    if minx > maxx or miny > maxy:
        return 0
    den = (y1-y2)*(x0-x2) + (x2-x1)*(y0-y2)
    if abs(den) < 1e-9:
        return 0
    filled = 0
    for y in range(miny, maxy+1):
        py = y + 0.5
        for x in range(minx, maxx+1):
            px = x + 0.5
            a = ((y1-y2)*(px-x2) + (x2-x1)*(py-y2)) / den
            b = ((y2-y0)*(px-x2) + (x0-x2)*(py-y2)) / den
            c = 1.0 - a - b
            if a >= -1e-7 and b >= -1e-7 and c >= -1e-7:
                q = a*q0 + b*q1 + c*q2
                if q > qbuf[y,x]:
                    qbuf[y,x] = q
                    classbuf[y,x] = cls
                filled += 1
    return filled


def raster_face_fill(qbuf, classbuf, poly3, fx, fy, cls):
    clipped = clip_polygon_near(poly3, NEAR)
    if len(clipped) < 3:
        return 0
    p2 = []
    for p in clipped:
        x,y = project(p, fx, fy)
        p2.append((x,y,1.0/p[2]))
    filled = 0
    for i in range(1, len(p2)-1):
        filled += _raster_triangle_fill_numba(qbuf, classbuf,
                   p2[0][0],p2[0][1],p2[0][2],
                   p2[i][0],p2[i][1],p2[i][2],
                   p2[i+1][0],p2[i+1][1],p2[i+1][2], cls)
    return filled


def clip_screen_line(x0,y0,q0,x1,y1,q1):
    dx=x1-x0; dy=y1-y0
    t0=0.0; t1=1.0
    for p,q in ((-dx,x0),(dx,(W-1)-x0),(-dy,y0),(dy,(H-1)-y0)):
        if abs(p)<1e-12:
            if q<0: return None
            continue
        r=q/p
        if p<0:
            if r>t1: return None
            if r>t0: t0=r
        else:
            if r<t0: return None
            if r<t1: t1=r
    if t1<t0: return None
    return (x0+dx*t0,y0+dy*t0,q0+(q1-q0)*t0,
            x0+dx*t1,y0+dy*t1,q1+(q0-q1)*(1.0-t1))


def erase_visible_line(classbuf, rawmask, edgemask, qbuf, a3, b3, fx, fy):
    c = clip_line_near(a3, b3, NEAR)
    if c is None:
        return 0, 0
    a,b = c
    x0,y0 = project(a, fx, fy); x1,y1 = project(b, fx, fy)
    if max(x0,x1) < 0 or min(x0,x1) >= W or max(y0,y1) < 0 or min(y0,y1) >= H:
        return 0, 0
    q0,q1 = 1.0/a[2], 1.0/b[2]
    cs = clip_screen_line(x0,y0,q0,x1,y1,q1)
    if cs is None:
        return 0,0
    x0,y0,q0,x1,y1,q1 = cs
    dx,dy = x1-x0,y1-y0
    steps = max(1, int(math.ceil(max(abs(dx),abs(dy)))))
    cand = vis = 0
    for s in range(steps+1):
        t = s/steps
        x = int(round(x0 + dx*t)); y = int(round(y0 + dy*t))
        if not (0 <= x < W and 0 <= y < H):
            continue
        cand += 1; rawmask[y,x] = 1
        q = q0 + (q1-q0)*t
        bias = max(2.5e-7, abs(q)*0.006)
        y0n=max(0,y-1); y1n=min(H,y+2); x0n=max(0,x-1); x1n=min(W,x+2)
        near_q = float(np.max(qbuf[y0n:y1n, x0n:x1n]))
        if near_q == 0.0 or q + bias >= near_q:
            classbuf[y,x] = 0   # black separator line in the filled city
            edgemask[y,x] = 1
            vis += 1
    return cand, vis


def draw_ship_wireframe(classbuf, a3, b3, fx, fy):
    c = clip_line_near(a3, b3, NEAR)
    if c is None:
        return
    a,b = c
    x0,y0 = project(a,fx,fy); x1,y1 = project(b,fx,fy)
    q0,q1 = 1.0/a[2], 1.0/b[2]
    cs = clip_screen_line(x0,y0,q0,x1,y1,q1)
    if cs is None:
        return
    x0,y0,q0,x1,y1,q1 = cs
    dx,dy = x1-x0,y1-y0; steps = max(1,int(math.ceil(max(abs(dx),abs(dy)))))
    for s in range(steps+1):
        t = s/steps
        x = int(round(x0+dx*t)); y = int(round(y0+dy*t))
        if 0<=x<W and 0<=y<H:
            classbuf[y,x] = 0


def make_patterns(classmask):
    arr = (classmask != 0).astype(np.uint8)
    tiles = arr.reshape(24,8,32,8).transpose(0,2,1,3).reshape(768,8,8)
    rows = np.packbits(tiles,axis=2,bitorder='big').reshape(768,8)
    return [int.from_bytes(r.tobytes(),'big') for r in rows]


def make_tile_classes(classmask):
    tiles = classmask.reshape(24,8,32,8).transpose(0,2,1,3).reshape(768,8,8)
    out = []
    for tile in tiles:
        nz = tile[tile != 0]
        if nz.size == 0:
            out.append(0)
        else:
            vals, cnts = np.unique(nz, return_counts=True)
            # prefer majority class; on tie prefer brighter for ship/edges to remain visible
            best = vals[np.argmax(cnts * 8 + vals)]
            out.append(int(best))
    return out


def save_diag(fi, raw, edge, classmask, qbuf):
    a=np.zeros((H,W,3),dtype=np.uint8); a[raw!=0]=[0,220,255]
    Image.fromarray(a).save(DIAG/f'f{fi:04d}_raw_edges.png')
    b=np.zeros((H,W,3),dtype=np.uint8)
    for cls,rgbv in CLASS_RGB.items():
        if cls:
            b[classmask==cls]=rgbv
    Image.fromarray(b).save(DIAG/f'f{fi:04d}_solidfill.png')
    c=np.zeros((H,W,3),dtype=np.uint8); c[edge!=0]=[255,255,255]
    Image.fromarray(c).save(DIAG/f'f{fi:04d}_visible_edges.png')
    if qbuf.max() > 0:
        d=np.zeros((H,W),dtype=np.uint8); nz=qbuf>0; q=qbuf[nz]
        lo,hi=np.percentile(q,[2,98]) if q.size>1 else (q.min(),q.max())
        if hi<=lo: hi=lo+1e-9
        d[nz]=np.clip((qbuf[nz]-lo)/(hi-lo)*255,0,255).astype(np.uint8)
    else:
        d=np.zeros((H,W),dtype=np.uint8)
    Image.fromarray(d).save(DIAG/f'f{fi:04d}_depth.png')


ap=argparse.ArgumentParser()
ap.add_argument('--start',type=int,default=0,help='first displayed frame (0..600)')
ap.add_argument('--end',type=int,default=601,help='exclusive displayed frame')
ap.add_argument('--tag',default='',help='optional output tag')
args=ap.parse_args()
if not (0 <= args.start < args.end <= 601):
    raise SystemExit('range must satisfy 0 <= start < end <= 601')

scene = U2EScene(SCENE)
patterns=[]; classes=[]; unique=[]
candidate_pixels=visible_pixels=0
fill_pixels=0
source_frames=0
pixel_class_counts={1:0,2:0,3:0,4:0}
tile_class_counts={1:0,2:0,3:0,4:0}
while True:
    fr=scene.next_frame()
    if fr is None: break
    fi=fr['index']; fx=fr['fx']; fy=fr['fy']
    source_frames += 1
    if fi % 3 != 0:
        continue
    di=fi//3
    if di < args.start:
        continue
    if di >= args.end:
        break
    qbuf=np.zeros((H,W),dtype=np.float64)
    classbuf=np.ones((H,W),dtype=np.uint8)
    # Fill visible city faces first.
    for obj,tv in fr['objects']:
        if obj['name']=='s01':
            continue
        for face in obj['faces']:
            poly = [tv[i] for i in face]
            cls = face_class(poly)
            fill_pixels += raster_face_fill(qbuf, classbuf, poly, fx, fy, cls)
    # Then cut visible separator edges back to black for shape readability.
    raw=np.zeros((H,W),dtype=np.uint8)
    edgemask=np.zeros((H,W),dtype=np.uint8)
    for obj,tv in fr['objects']:
        if obj['name']=='s01':
            continue
        for ia,ib in obj['edges']:
            c,v = erase_visible_line(classbuf, raw, edgemask, qbuf, tv[ia], tv[ib], fx, fy)
            candidate_pixels += c
            visible_pixels += v
    # Ship remains black wireframe cutout over both city and sky.
    for obj,tv in fr['objects']:
        if obj['name']!='s01':
            continue
        for ia,ib in obj['edges']:
            draw_ship_wireframe(classbuf, tv[ia], tv[ib], fx, fy)
    pats = make_patterns(classbuf)
    tcls = make_tile_classes(classbuf)
    patterns.append(pats); classes.append(tcls); unique.append(len(set(pats)))
    for cls in range(1,5):
        pixel_class_counts[cls] += int(np.count_nonzero(classbuf==cls))
        tile_class_counts[cls] += int(sum(1 for x in tcls if x==cls))
    if fi in DIAG_FRAMES:
        save_diag(fi, raw, edgemask, classbuf, qbuf)
    if len(patterns) % 100 == 0:
        print('rendered_display',len(patterns),'source',source_frames,'unique',unique[-1])

suffix = args.tag or ('' if (args.start==0 and args.end==601) else f'_{args.start:03d}_{args.end:03d}')
np.save(BUILD/f'raw_patterns{suffix or "_all"}.npy',np.array(patterns,dtype=np.uint64))
np.save(BUILD/f'raw_classes{suffix or "_all"}.npy',np.array(classes,dtype=np.uint8))
stat={
 'display_range':[args.start,args.end],
 'source_frames_decoded':source_frames,
 'display_frames_rendered':len(patterns),
 'candidate_city_edge_samples':candidate_pixels,
 'visible_city_edge_samples':visible_pixels,
 'occlusion_removed_pct':100.0*(candidate_pixels-visible_pixels)/candidate_pixels if candidate_pixels else 0.0,
 'filled_candidate_pixels':fill_pixels,
 'unique_patterns_min':min(unique), 'unique_patterns_max':max(unique), 'unique_patterns_avg':sum(unique)/len(unique),
 'mono_fit_source_frames':sum(u<=256 for u in unique),
 'pixel_class_counts':pixel_class_counts,
 'tile_class_counts':tile_class_counts,
}
(BUILD/f'hiddenline_stats{suffix}.json').write_text(json.dumps(stat,indent=2)+'\n')
print(json.dumps(stat,indent=2))
