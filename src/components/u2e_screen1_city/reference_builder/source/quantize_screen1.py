from pathlib import Path
import numpy as np, collections, json
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
raw=np.load(B/'raw_patterns_all.npy')
classes=np.load(B/'raw_classes_all.npy')
assert raw.shape==classes.shape==(601,768)
# Standard MSX/TMS9918 foreground/background colour bytes. Background is black (1).
COLOR_BYTES={1:0x41, 2:0x51, 3:0x71, 4:0xE1}
RGB={0:(0,0,0),1:(0,0,0),4:(89,85,224),5:(128,118,241),7:(101,219,239),14:(204,204,204),15:(255,255,255)}
CLASS_WEIGHT={1:1,2:1,3:1,4:2}
GROUPS=32
payload=bytearray(); reports=[]; preview_ids={0,40,80,120,160,200,300,400,500,600}
P=ROOT/'quant_preview';P.mkdir(exist_ok=True)

def dist(src,dst):
    return 4*(src & ~dst).bit_count() + (dst & ~src).bit_count()

def pattobytes(p):return int(p).to_bytes(8,'big')

def exact_groups_needed(cnts, blank_cls):
    n=0
    for cls,cnt in cnts.items():
        slots=len(cnt)+(1 if cls==blank_cls else 0)
        n += max(1,(slots+7)//8)
    return n

def allocate_groups(cnts, blank_cls):
    active=sorted(cnts)
    groups={c:1 for c in active}
    if not active:
        return {1:GROUPS}
    ordered={c:[n for _,n in cnts[c].most_common()] for c in active}
    left=GROUPS-len(active)
    while left>0:
        best=None; best_gain=-1
        for c in active:
            cap=groups[c]*8-(1 if c==blank_cls else 0)
            vals=ordered[c][cap:cap+8]
            gain=sum(vals)*CLASS_WEIGHT.get(c,1)
            if gain>best_gain:
                best_gain=gain;best=c
        if best_gain<=0:
            groups[blank_cls]+=left
            break
        groups[best]+=1;left-=1
    return groups

def decode_frame(dic,names,colors):
    arr=np.zeros((192,256,3),dtype=np.uint8)
    for ti,idx in enumerate(names):
        p=dic[idx]; cb=colors[idx//8]; fg=(cb>>4)&15; bg=cb&15
        y=(ti//32)*8;x=(ti%32)*8;bb=pattobytes(p)
        for r,b in enumerate(bb):
            for bit in range(8):
                ci=fg if b&(0x80>>bit) else bg
                arr[y+r,x+bit]=RGB.get(ci,(0,0,0))
    return arr

for fi,(fr,clfr) in enumerate(zip(raw,classes)):
    cnts={}
    for p,c in zip(fr,clfr):
        p=int(p); c=int(c)
        if p==0: continue
        if c not in COLOR_BYTES: raise SystemExit(f'frame {fi}: nonblank pattern has invalid class {c}')
        cnts.setdefault(c,collections.Counter())[p]+=1
    active=sorted(cnts) or [1]
    blank_cls=1 if 1 in active else active[0]
    groups=allocate_groups(cnts,blank_cls)
    # Make all 32 groups explicit, preserving class-contiguous allocation.
    used=sum(groups.values())
    if used<GROUPS: groups[blank_cls]=groups.get(blank_cls,0)+(GROUPS-used)
    if sum(groups.values())!=GROUPS: raise SystemExit((fi,groups))
    dic=[]; color_table=[]; selected_by_class={}; indices_by_class={}; blank_idx=None
    for c in sorted(groups):
        slots=groups[c]*8
        selected=[]
        if c==blank_cls:
            selected.append(0)
        if c in cnts:
            for p,_n in cnts[c].most_common():
                if len(selected)>=slots: break
                if p not in selected: selected.append(p)
        selected += [0]*(slots-len(selected))
        base=len(dic)
        if c==blank_cls: blank_idx=base
        dic.extend(selected)
        color_table.extend([COLOR_BYTES.get(c,COLOR_BYTES[blank_cls])]*groups[c])
        selected_nonzero=[p for p in selected if p!=0]
        selected_by_class[c]=selected_nonzero
        im={}
        for j,p in enumerate(selected):
            if p not in im: im[p]=base+j
        indices_by_class[c]=im
    assert len(dic)==256 and len(color_table)==32 and blank_idx is not None
    names=bytearray(); miss=extra=srcpix=exacttiles=0
    class_approx={str(c):0 for c in range(1,5)}
    for p,c in zip(fr,clfr):
        p=int(p);c=int(c)
        if p==0:
            names.append(blank_idx); exacttiles+=1; continue
        exact=indices_by_class[c]
        if p in exact:
            idx=exact[p];q=p;exacttiles+=1
        else:
            candidates=selected_by_class[c]
            if not candidates: raise SystemExit(f'frame {fi}: no candidates for active class {c}')
            q=min(candidates,key=lambda x:dist(p,x));idx=exact[q];class_approx[str(c)]+=1
        names.append(idx)
        miss+=(p & ~q).bit_count();extra+=(q & ~p).bit_count();srcpix+=p.bit_count()
    # Strict hardware legality check: every nonblank tile's pattern index must point to its class colour group.
    legal=True
    for p,c,idx in zip(fr,clfr,names):
        if int(p)==0: continue
        if color_table[idx//8] != COLOR_BYTES[int(c)]:
            legal=False;break
    if not legal: raise SystemExit(f'frame {fi}: illegal SCREEN1 colour group mapping')
    payload += b''.join(pattobytes(p) for p in dic)+bytes(names)+bytes(color_table)
    rep={'frame':fi,'source_frame':fi*3,'active_classes':active,'groups':{str(k):v for k,v in groups.items()},'exact_groups_needed':exact_groups_needed(cnts,blank_cls),'exact_tiles':exacttiles,'missing':miss,'extra':extra,'srcpix':srcpix,'class_approx_tiles':class_approx,'legal_grouping':legal}
    reports.append(rep)
    if fi in preview_ids:
        arr=decode_frame(dic,names,color_table);Image.fromarray(arr).save(P/f'f{fi:03d}_src{fi*3:04d}.png')
    if fi%100==0:print('q',fi,'groups',groups,'pres',100*(srcpix-miss)/srcpix if srcpix else 100)

FS=2048+768+32
(B/'dynamic20_payload.bin').write_bytes(payload)
tiles=len(reports)*768;src=sum(r['srcpix'] for r in reports);miss=sum(r['missing'] for r in reports);extra=sum(r['extra'] for r in reports);exact=sum(r['exact_tiles'] for r in reports)
out={'frames':len(reports),'fps':20,'duration_s':len(reports)/20,'logical_frame_bytes':FS,'payload_bytes':len(payload),'frames_exact_colour_fit':sum(r['exact_groups_needed']<=32 for r in reports),'max_groups_needed_exact':max(r['exact_groups_needed'] for r in reports),'exact_tile_pct':100*exact/tiles,'lit_preserved_pct':100*(src-miss)/src,'extra_vs_source_pct':100*extra/src,'legal_grouping_frames':sum(bool(r['legal_grouping']) for r in reports),'palette':{'far':'MSX 4 dark blue','mid':'MSX 5 light blue','near':'MSX 7 cyan','ship_tile':'none (black cutout wireframe)','background':'dark-blue sky via class 1 fill with black cutout lines'},'depth_thresholds_z':{'near_lt':8000,'mid_lt':24000,'far_ge':24000},'group_usage_avg':{str(c):sum(r['groups'].get(str(c),0) for r in reports)/len(reports) for c in range(1,5)}}
(B/'dynamic20_report.json').write_text(json.dumps(out,indent=2)+'\n')
(B/'frame_quant_reports.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(out,indent=2))
