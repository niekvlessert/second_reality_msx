from pathlib import Path
import json, math, collections
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
SRC=B/'dynamic20_payload.bin'
raw=SRC.read_bytes(); FS=2848; N=601
assert len(raw)==FS*N

# SCREEN1 record: 256*8 pattern bytes, 768 names, 32 colour-group bytes.
def parse_frame(buf):
    pats=[bytes(buf[i*8:(i+1)*8]) for i in range(256)]
    names=list(buf[2048:2816]); cols=list(buf[2816:2848])
    return pats,names,cols

def pack_frame(pats,names,cols):
    assert len(pats)==256 and len(names)==768 and len(cols)==32
    return b''.join(pats)+bytes(names)+bytes(cols)

def desired_tiles(frame):
    pats,names,cols=parse_frame(frame)
    return [(pats[idx], cols[idx//8]) for idx in names]

def byteeq(a,b):
    return sum(x==y for x,y in zip(a,b))

frames=[raw[i*FS:(i+1)*FS] for i in range(N)]
desired=[desired_tiles(f) for f in frames]
out=[None]*N
out[0]=frames[0]; out[1]=frames[1]
reports=[]

for parity in (0,1):
    prev_idx=parity
    prev_pats,prev_names,prev_cols=parse_frame(out[prev_idx])
    for fi in range(parity+2,N,2):
        want=desired[fi]
        # Current exact rendered patterns required per colour byte.
        req=collections.defaultdict(set)
        tile_positions=collections.defaultdict(list)
        for ti,(p,c) in enumerate(want):
            req[c].add(p); tile_positions[(c,p)].append(ti)
        req_groups={c:math.ceil(len(ps)/8) for c,ps in req.items()}
        # Preserve previous group colours unless a colour lacks capacity.
        new_cols=prev_cols[:]
        counts=collections.Counter(new_cols)
        # Any colours not needed have required floor 0.
        for target in sorted(req_groups, key=lambda c:req_groups[c]-counts[c], reverse=True):
            while counts[target] < req_groups[target]:
                candidates=[]
                for g,c in enumerate(new_cols):
                    if c==target: continue
                    if counts[c] <= req_groups.get(c,0): continue
                    slots=range(g*8,g*8+8)
                    # Cost of losing this group's currently reusable dictionary state.
                    reusable=sum(prev_pats[s] in req.get(c,set()) for s in slots)
                    referenced=sum(1 for n in prev_names if n//8==g)
                    # Bonus if target already has useful pattern bytes in this group.
                    targetmatch=sum(prev_pats[s] in req[target] for s in slots)
                    score=(reusable*100 + referenced) - targetmatch*40
                    candidates.append((score,g,c))
                if not candidates:
                    raise RuntimeError(f'frame {fi}: cannot allocate colour {target:#x}, counts={counts}, req={req_groups}')
                _,g,oldc=min(candidates)
                new_cols[g]=target; counts[oldc]-=1; counts[target]+=1
        new_pats=prev_pats[:]
        # For each active colour, retain every previous slot that already holds a required pattern.
        for c,patterns in req.items():
            slots=[s for g,gc in enumerate(new_cols) if gc==c for s in range(g*8,g*8+8)]
            present_slots=collections.defaultdict(list)
            for s in slots:
                if new_pats[s] in patterns:
                    present_slots[new_pats[s]].append(s)
            present=set(present_slots)
            missing=list(patterns-present)
            # Keep one existing copy of each required pattern. Additional duplicate copies
            # are useful for name-table stability only when capacity remains after all
            # missing unique patterns have a slot.
            protected=set()
            duplicate_candidates=[]
            for ptn,ss in present_slots.items():
                pos=tile_positions[(c,ptn)]
                pc=collections.Counter(prev_names[t] for t in pos)
                ranked=sorted(ss,key=lambda s:(pc.get(s,0),byteeq(prev_pats[s],ptn),-s),reverse=True)
                protected.add(ranked[0])
                for s2 in ranked[1:]: duplicate_candidates.append((pc.get(s2,0),s2))
            spare_after_unique=len(slots)-len(patterns)
            for _benefit,s2 in sorted(duplicate_candidates,reverse=True)[:spare_after_unique]:
                protected.add(s2)
            free=[s for s in slots if s not in protected]
            if len(free)<len(missing):
                raise RuntimeError((fi,c,len(patterns),len(slots),len(free),len(missing)))
            # Fast greedy assignment. Process frequent patterns first, favouring a slot
            # that preserves current tile name indices; pattern-byte similarity breaks ties.
            missing.sort(key=lambda p:len(tile_positions[(c,p)]), reverse=True)
            for ptn in missing:
                pos=tile_positions[(c,ptn)]
                pc=collections.Counter(prev_names[t] for t in pos)
                best_s=max(free,key=lambda s:(pc.get(s,0)*64 + byteeq(prev_pats[s],ptn), pc.get(s,0), byteeq(prev_pats[s],ptn), -s))
                new_pats[best_s]=ptn
                free.remove(best_s)
        # Build slot lookup after all replacements. Extra unused slots deliberately keep old data.
        lookup=collections.defaultdict(list)
        for s,p in enumerate(new_pats): lookup[(new_cols[s//8],p)].append(s)
        new_names=[]; kept_names=0
        for ti,(p,c) in enumerate(want):
            old=prev_names[ti]
            if new_cols[old//8]==c and new_pats[old]==p:
                idx=old; kept_names+=1
            else:
                opts=lookup[(c,p)]
                if not opts: raise RuntimeError(f'frame {fi} missing lookup')
                # Stable canonical fallback: most common previous name among tiles requiring this signature,
                # if valid; otherwise lowest matching slot.
                pc=collections.Counter(prev_names[t] for t in tile_positions[(c,p)])
                valid=[(pc.get(s,0),-s,s) for s in opts]
                idx=max(valid)[2]
            new_names.append(idx)
        packed=pack_frame(new_pats,new_names,new_cols)
        # Lossless representation validation: same exact rendered pattern+colour for every tile.
        if desired_tiles(packed)!=want:
            raise RuntimeError(f'frame {fi}: rendered tile signature mismatch')
        # Useful delta diagnostics against previous same-parity stabilized representation.
        pp=pack_frame(prev_pats,prev_names,prev_cols)
        diffs=sum(a!=b for a,b in zip(pp,packed))
        pdiff=sum(a!=b for a,b in zip(pp[:2048],packed[:2048]))
        ndiff=sum(a!=b for a,b in zip(pp[2048:2816],packed[2048:2816]))
        cdiff=sum(a!=b for a,b in zip(pp[2816:],packed[2816:]))
        reports.append({'frame':fi,'parity':parity,'byte_diffs_n2':diffs,'pattern_byte_diffs':pdiff,'name_byte_diffs':ndiff,'color_byte_diffs':cdiff,'kept_name_tiles':kept_names,'required_groups':{str(k):v for k,v in req_groups.items()},'group_counts':{str(k):v for k,v in counts.items()}})
        out[fi]=packed
        if fi % 100 < 2: print('stable',fi,'diffs',diffs,'kept_names',kept_names,flush=True)
        prev_idx=fi; prev_pats,prev_names,prev_cols=new_pats,new_names,new_cols

assert all(x is not None for x in out)
stable=b''.join(out)
(B/'dynamic20_payload_stable.bin').write_bytes(stable)
# Full exact visual comparison across 601 frames.
for i in range(N):
    if desired_tiles(out[i])!=desired[i]: raise RuntimeError(i)
summary={
 'frames':N,'bytes':len(stable),'visual_tile_signatures_exact':N,
 'representation':'same exact SCREEN1 rendered tile patterns/colors; dictionary/group/index layout stabilized per parity',
 'avg_n2_byte_diffs':sum(r['byte_diffs_n2'] for r in reports)/len(reports),
 'avg_pattern_byte_diffs':sum(r['pattern_byte_diffs'] for r in reports)/len(reports),
 'avg_name_byte_diffs':sum(r['name_byte_diffs'] for r in reports)/len(reports),
 'avg_color_byte_diffs':sum(r['color_byte_diffs'] for r in reports)/len(reports),
 'avg_kept_name_tiles':sum(r['kept_name_tiles'] for r in reports)/len(reports),
}
(B/'stable_dict_report.json').write_text(json.dumps(summary,indent=2)+'\n')
(B/'stable_dict_frames.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(summary,indent=2))
