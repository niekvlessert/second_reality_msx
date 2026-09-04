from pathlib import Path
import subprocess, numpy as np
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
src=(B/'dynamic20_payload_stable.bin') if (B/'dynamic20_payload_stable.bin').exists() else (B/'dynamic20_payload.bin')
payload=src.read_bytes(); FS=2848; N=601
assert len(payload)==FS*N
out=str(ROOT/'output'/'SECOND_REALITY_SCREEN1_CITY_V2M_STABLEDICT_PAYLOAD_EXACT.mp4')
# Approximation of standard MSX1 default palette for exact colour-index presentation.
PAL={0:(0,0,0),1:(0,0,0),2:(62,184,73),3:(116,208,125),4:(89,85,224),5:(128,118,241),6:(185,94,81),7:(101,219,239),8:(219,101,89),9:(255,137,125),10:(204,195,94),11:(222,208,135),12:(58,162,65),13:(183,102,181),14:(204,204,204),15:(255,255,255)}
cmd=['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s','256x192','-r','20','-i','-','-vf','scale=1024:768:flags=neighbor','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
for fi in range(N):
 f=payload[fi*FS:(fi+1)*FS]; pats=f[:2048]; names=f[2048:2816]; colors=f[2816:2848]
 arr=np.zeros((192,256,3),dtype=np.uint8)
 for ti,idx in enumerate(names):
  pat=pats[idx*8:idx*8+8]; cb=colors[idx//8]; fg=(cb>>4)&15; bg=cb&15
  y=(ti//32)*8; x=(ti%32)*8
  for r,b in enumerate(pat):
   for bit in range(8):
    arr[y+r,x+bit]=PAL[fg if b&(0x80>>bit) else bg]
 p.stdin.write(arr.tobytes())
p.stdin.close(); err=p.stderr.read().decode('utf-8','replace'); rc=p.wait()
if rc: raise SystemExit(err[-5000:])
print(out)
