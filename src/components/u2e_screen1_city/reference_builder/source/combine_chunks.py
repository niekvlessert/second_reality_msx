from pathlib import Path
import json, numpy as np
ROOT=Path(__file__).resolve().parent.parent; B=ROOT/'build'
ranges=[(0,150),(150,300),(300,450),(450,601)]
ps=[]; cs=[]; stats=[]
for a,b in ranges:
    suf=f'_{a:03d}_{b:03d}'
    ps.append(np.load(B/f'raw_patterns{suf}.npy')); cs.append(np.load(B/f'raw_classes{suf}.npy'))
    stats.append(json.loads((B/f'hiddenline_stats{suf}.json').read_text()))
p=np.concatenate(ps); c=np.concatenate(cs)
assert p.shape==(601,768),p.shape
assert c.shape==(601,768),c.shape
np.save(B/'raw_patterns_all.npy',p); np.save(B/'raw_classes_all.npy',c)
cand=sum(x['candidate_city_edge_samples'] for x in stats); vis=sum(x['visible_city_edge_samples'] for x in stats)
u=[len(set(map(int,fr))) for fr in p]
pix={str(i):sum(int(x['pixel_class_counts'][str(i)] if str(i) in x['pixel_class_counts'] else x['pixel_class_counts'][i]) for x in stats) for i in range(1,5)}
tiles={str(i):sum(int(x['tile_class_counts'][str(i)] if str(i) in x['tile_class_counts'] else x['tile_class_counts'][i]) for x in stats) for i in range(1,5)}
out={'source_frames':1801,'display_frames':601,'candidate_city_edge_samples':cand,'visible_city_edge_samples':vis,'occlusion_removed_pct':100*(cand-vis)/cand,'unique_patterns_min':min(u),'unique_patterns_max':max(u),'unique_patterns_avg':sum(u)/len(u),'mono_fit_frames':sum(x<=256 for x in u),'pixel_class_counts':pix,'tile_class_counts':tiles,'mode':'solidfill faces + black visible separators + white ship wireframe'}
(B/'hiddenline_stats.json').write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2))
