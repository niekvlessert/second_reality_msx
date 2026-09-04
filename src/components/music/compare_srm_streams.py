#!/usr/bin/env python3
from __future__ import annotations
import argparse, csv, json, math, struct
from pathlib import Path

PERIOD_CLOCK = 3546895.0

def parse(path: Path):
    b=path.read_bytes()
    if b[:4]!=b'SRM1': raise ValueError(path)
    ticks=struct.unpack_from('<I',b,8)[0]; size=struct.unpack_from('<I',b,12)[0]
    p=16; end=16+size; out=[]
    while p<end:
        n=b[p];p+=1
        if n==0: break
        if n&0x80:
            out.extend([[]]*((n&0x7f)+1))
        else:
            rec=[]
            for _ in range(n):
                rec.append((b[p],b[p+1]));p+=2
            out.append(rec)
    if len(out)!=ticks: raise ValueError(f'{path}: decoded {len(out)} != {ticks}')
    return b,out

def pitch_state(records):
    # Store last low/high regs per 24 PCM channels and frequency after each tick.
    lo=[0]*24; hi=[0]*24
    states=[]
    for rec in records:
        for r,v in rec:
            if 0x20<=r<0x38: lo[r-0x20]=v
            elif 0x38<=r<0x50: hi[r-0x38]=v
        row=[]
        for ch in range(24):
            fnum=((hi[ch]&7)<<7)|((lo[ch]>>1)&0x7f)
            octn=(hi[ch]>>4)&0xf
            if octn&8: octn-=16
            freq=44100.0*(1.0+fnum/1024.0)*(2.0**(octn-1))
            row.append((lo[ch],hi[ch],fnum,octn,freq))
        states.append(row)
    return states

def cents(a,b):
    if a<=0 or b<=0:return 0.0
    return 1200*math.log2(b/a)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('old',type=Path);ap.add_argument('new',type=Path);ap.add_argument('--json',type=Path,required=True);ap.add_argument('--csv',type=Path,required=True)
    a=ap.parse_args(); ob,old=parse(a.old); nb,new=parse(a.new)
    os=pitch_state(old); ns=pitch_state(new)
    changed_ticks=[]; pitch_changed=[]
    city_start,city_end=17196,18732
    channel_counts={str(ch):0 for ch in range(8)}
    city_channel_counts={str(ch):0 for ch in range(8)}
    max_abs={str(ch):0.0 for ch in range(8)}
    city_max_abs={str(ch):0.0 for ch in range(8)}
    csvrows=[]
    for t,(ro,rn) in enumerate(zip(old,new)):
        if ro!=rn: changed_ticks.append(t)
        for ch in range(8):
            po,pn=os[t][ch],ns[t][ch]
            if po[:2]!=pn[:2]:
                pitch_changed.append((t,ch))
                channel_counts[str(ch)]+=1
                c=cents(po[4],pn[4]);max_abs[str(ch)]=max(max_abs[str(ch)],abs(c))
                if city_start<=t<city_end:
                    city_channel_counts[str(ch)]+=1;city_max_abs[str(ch)]=max(city_max_abs[str(ch)],abs(c))
                    rel=t-city_start; order=93+rel//384; within=rel%384; row=within//6; tick=within%6
                    csvrows.append({
                        'global_tick':t,'order':order,'pattern':68+(order-93),'row':row,'tick_in_row':tick,'channel':ch,
                        'old_reg20':f'{po[0]:02X}','old_reg38':f'{po[1]:02X}','old_fnum':po[2],'old_octave':po[3],'old_hz':f'{po[4]:.6f}',
                        'new_reg20':f'{pn[0]:02X}','new_reg38':f'{pn[1]:02X}','new_fnum':pn[2],'new_octave':pn[3],'new_hz':f'{pn[4]:.6f}',
                        'new_minus_old_cents':f'{c:.6f}',
                    })
    report={
      'old_bytes':len(ob),'new_bytes':len(nb),'ticks':len(old),
      'changed_tick_records':len(changed_ticks),
      'unchanged_tick_records':len(old)-len(changed_ticks),
      'first_changed_tick':min(changed_ticks),'last_changed_tick':max(changed_ticks),
      'pitch_state_changed_tick_channel_pairs':len(pitch_changed),
      'pitch_state_changed_ticks_per_channel':channel_counts,
      'max_absolute_pitch_difference_cents_per_channel':max_abs,
      'city_range':{'start_tick_inclusive':city_start,'end_tick_exclusive':city_end,'orders':'93-96','patterns':'68-71','ticks':city_end-city_start},
      'city_changed_tick_records':sum(1 for t in changed_ticks if city_start<=t<city_end),
      'city_pitch_changed_tick_channel_pairs':len(csvrows),
      'city_pitch_changed_ticks_per_channel':city_channel_counts,
      'city_max_absolute_pitch_difference_cents_per_channel':city_max_abs,
      'note':'Pitch-state comparison uses the persistent YMF278B FNUM/octave register state after each tracker tick. Record byte differences can also include shifted compact encoding and repeated writes.'
    }
    a.json.write_text(json.dumps(report,indent=2)+'\n')
    with a.csv.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(csvrows[0].keys()) if csvrows else ['global_tick']);w.writeheader();w.writerows(csvrows)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
