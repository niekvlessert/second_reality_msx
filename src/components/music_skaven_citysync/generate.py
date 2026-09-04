#!/usr/bin/env python3
"""Build the original Skaven module-0/normalized-order-14 city music for v0.74.

The v0.51-v0.53 pack relocated PCM to $2A0000. A standard Sunrise MoonSound
has 640 KiB wave RAM ($200000-$29FFFF), so that address is outside RAM and the
city stream was audibly silent even though its register stream was running.

v0.54 keeps the original S3M/order/timing, decimates source PCM 2:1 (matching
the historical MUSIC0 asset's approximate sample density), scales C2SPD/loops
and Oxx offsets accordingly, and installs the resulting body at $200600.
The safe prefix is preloaded while Purple Motion is still playing; the small
tail that overlaps Purple Motion's live PCM is copied only after PM is muted at
the city transition. No generated ROM is patched.
"""
from pathlib import Path
from dataclasses import replace
import hashlib, json, shutil, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MUSIC=ROOT/'src/components/music'
sys.path.insert(0,str(MUSIC))
import s3m2opl4 as conv

OUT=ROOT/'build/music_skaven_citysync'
B=8192
START_ORDER=14
MAX_SECONDS=146.88
LOOP_TICK=7152
END_TICK=7344
RAM_HEADER_BASE=0x200000
RAM_SAMPLE_BASE=0x200600
MOONSOUND_RAM_END=0x2A0000              # exclusive: standard 640 KiB
PM_SAMPLE_START=0x21D46A                # live 2nd_pm PCM starts here
EARLY_BYTES=((PM_SAMPLE_START-RAM_SAMPLE_BASE)//256)*256
EARLY_BLOCKS=EARLY_BYTES//256
PCM_BANKS=list(range(394,411))           # 17 banks, compact 2:1 PCM body
HEADER_BANK=411
STREAM_BANKS=list(range(427,433))        # six blank source-owned banks
assert EARLY_BYTES==118272 and EARLY_BLOCKS==462

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True)

orig=conv.parse_s3m(MUSIC/'2nd_reality.s3m')
resampled={}
for n,s in orig.samples.items():
    data=s.data[::2]
    lb=s.loop_begin//2
    le=min(len(data),s.loop_end//2)
    resampled[n]=replace(
        s, length=len(data), loop_begin=lb, loop_end=le,
        c2spd=max(1,s.c2spd//2), data=data,
    )
mod=replace(orig,samples=resampled)

class HalfRateWaveBank(conv.WaveBank):
    # S3M Oxx is expressed in original source-sample coordinates. Since every
    # sample is decimated 2:1, map the offset to the matching new coordinate.
    def get(self,instrument:int,offset:int)->int:
        return super().get(instrument,max(0,offset)//2)

compiler=conv.Compiler(mod,START_ORDER,None,MAX_SECONDS)
compiler.bank=HalfRateWaveBank(mod)
duration=compiler.compile()
ram,waves=compiler.bank.build()
# v2.88: stop exactly at the end of order 35 and expose a packed-stream loop
# pointer for the beginning of that same order. Compiler-state analysis proves
# the channel/register state at order35 start (tick 7152) equals the state at
# order36 start (tick 7344), so replaying this 192-tick phrase is seamless.
if len(compiler.records)!=END_TICK:
    raise SystemExit(('unexpected loop build tick count',len(compiler.records),END_TICK))
def pack_stream_loop(records, tempo, loop_tick, frame_hz=60):
    import struct
    data=bytearray(); zero_run=0; write_count=0; max_writes=0; nonempty=0; loop_data_off=None
    def flush_zero():
        nonlocal zero_run
        while zero_run:
            n=min(128,zero_run); data.append(0x80|(n-1)); zero_run-=n
    for ti,writes in enumerate(records):
        if ti==loop_tick:
            flush_zero(); loop_data_off=len(data)
        if not writes:
            zero_run+=1; continue
        flush_zero(); nonempty+=1; max_writes=max(max_writes,len(writes)); write_count+=len(writes)
        if len(writes)>127: raise SystemExit(('too many writes',ti,len(writes)))
        data.append(len(writes))
        for reg,val in writes: data += bytes((reg&255,val&255))
    flush_zero(); data.append(0)
    if loop_data_off is None: raise SystemExit('loop tick not reached')
    h=bytearray(16); h[:4]=b'SRM1'; h[4]=1; h[5]=frame_hz; h[6:8]=struct.pack('<H',tempo)
    h[8:12]=struct.pack('<I',len(records)); h[12:16]=struct.pack('<I',len(data))
    stats={'ticks':len(records),'opl4_register_writes':write_count,'nonempty_ticks':nonempty,
           'max_writes_per_tick':max_writes,'stream_payload_bytes':len(data),'stream_total_bytes':len(h)+len(data),
           'average_writes_per_tick':write_count/max(1,len(records)),'tick_hz':tempo/2.5}
    return bytes(h+data),stats,16+loop_data_off
stream,stats,loop_file_offset=pack_stream_loop(compiler.records,compiler.tempo,LOOP_TICK,60)
loop_bank=STREAM_BANKS[0]+(loop_file_offset//B)
loop_ptr=0x4000+(loop_file_offset%B)
if loop_bank not in STREAM_BANKS: raise SystemExit(('loop pointer outside stream banks',loop_bank,hex(loop_ptr)))
cpu=conv.estimate_z80(stats)
if len(ram)<0x600 or stream[:4]!=b'SRM1': raise SystemExit('bad compiler output')
headers=ram[:0x600]
body=ram[0x600:]
if len(body)>len(PCM_BANKS)*B: raise SystemExit(('PCM bank pool too small',len(body)))
if len(stream)>len(STREAM_BANKS)*B: raise SystemExit(('stream bank pool too small',len(stream)))
if RAM_SAMPLE_BASE+len(body)>MOONSOUND_RAM_END: raise SystemExit('compact PCM exceeds standard 640 KiB MoonSound RAM')
if len(body)<=EARLY_BYTES: raise SystemExit('expected a small post-mute tail for this layout')
tail_bytes=len(body)-EARLY_BYTES
if tail_bytes>=20*1024: raise SystemExit(('unexpectedly large city-switch tail',tail_bytes))

# Every compiler-generated wave address must live in installed 640 KiB RAM.
for w in waves:
    a=int(w['start_address'])
    if not (RAM_SAMPLE_BASE <= a < RAM_SAMPLE_BASE+len(body) < MOONSOUND_RAM_END):
        raise SystemExit(('wave outside compact RAM image',w))

pcm_padded=body+b'\xff'*(len(PCM_BANKS)*B-len(body))
for i,b in enumerate(PCM_BANKS):
    (OUT/f'bank_{b:04d}.bin').write_bytes(pcm_padded[i*B:(i+1)*B])
(OUT/f'bank_{HEADER_BANK:04d}.bin').write_bytes(headers+b'\xff'*(B-len(headers)))
stream_padded=stream+b'\xff'*(len(STREAM_BANKS)*B-len(stream))
for i,b in enumerate(STREAM_BANKS):
    (OUT/f'bank_{b:04d}.bin').write_bytes(stream_padded[i*B:(i+1)*B])
(OUT/'pcm_payload.bin').write_bytes(body)
(OUT/'wave_headers.bin').write_bytes(headers)
(OUT/'music_order18.srm').write_bytes(stream)

manifest={
 'format':'Second Reality v0.74 Skaven normalized-order14 MoonSound 640KiB pack v1',
 'source':'src/components/music/2nd_reality.s3m',
 'source_sha256':hashlib.sha256((MUSIC/'2nd_reality.s3m').read_bytes()).hexdigest(),
 'compiler':'src/components/music/s3m2opl4.py','start_order':START_ORDER,
 'max_seconds':MAX_SECONDS,'compiled_seconds':duration,'compiled_tempo':compiler.tempo,
 'tick_hz':stats['tick_hz'],'stream_ticks':stats['ticks'],'wave_count':len(waves),
 'resample':{'method':'2:1 decimation data[::2]','ratio':2,'c2spd_divisor':2,
             'loop_coordinate_divisor':2,'s3m_Oxx_offset_divisor':2,
             'reason':'fit original order18 PCM into standard 640 KiB MoonSound while matching legacy MUSIC0 sample density'},
 'moonsound_standard_ram_bytes':640*1024,'moonsound_ram_start':RAM_HEADER_BASE,
 'moonsound_ram_end_exclusive':MOONSOUND_RAM_END,
 'pcm_ram_base':RAM_SAMPLE_BASE,'pcm_ram_end_exclusive':RAM_SAMPLE_BASE+len(body),
 'pm_sample_start':PM_SAMPLE_START,
 'pcm_bytes':len(body),'pcm_padded_bytes':len(pcm_padded),'pcm_banks':PCM_BANKS,
 'early_preload_bytes':EARLY_BYTES,'early_preload_blocks_256':EARLY_BLOCKS,
 'early_preload_end_exclusive':RAM_SAMPLE_BASE+EARLY_BYTES,
 'tail_bytes':tail_bytes,'tail_ram_start':RAM_SAMPLE_BASE+EARLY_BYTES,
 'tail_rom_body_offset':EARLY_BYTES,
 'header_bank':HEADER_BANK,'header_bytes':len(headers),
 'stream_banks':STREAM_BANKS,'stream_bytes':len(stream),
 'stream_mapper_high':STREAM_BANKS[0]>>8,'stream_mapper_low':STREAM_BANKS[0]&255,
 'stream_pointer':'0x4010','stream_loop':{'loop_tick':LOOP_TICK,'end_tick':END_TICK,'phrase_ticks':END_TICK-LOOP_TICK,'phrase_seconds':(END_TICK-LOOP_TICK)/stats['tick_hz'],'file_offset':loop_file_offset,'bank':loop_bank,'bank_low':loop_bank&255,'pointer':hex(loop_ptr),'proof':'compiler channel/register state identical at order35 row0 and order36 row0'},'stream_stats':stats,'cpu_model':cpu,
 'waves':waves,
 'pcm_sha256':hashlib.sha256(body).hexdigest(),
 'header_sha256':hashlib.sha256(headers).hexdigest(),
 'stream_sha256':hashlib.sha256(stream).hexdigest(),
 'bank_sha256':{str(b):hashlib.sha256((OUT/f'bank_{b:04d}.bin').read_bytes()).hexdigest()
                for b in (*PCM_BANKS,HEADER_BANK,*STREAM_BANKS)},
 'original_transition':'MAIN/U2.ASM: restartmus module 0, order 18 immediately before U2E.EXE',
 'v053_root_cause':'PCM base $2A0000 was exactly beyond standard 640 KiB MoonSound RAM ($200000-$29FFFF)'
}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:manifest[k] for k in ('start_order','compiled_seconds','pcm_bytes','early_preload_blocks_256','tail_bytes','pcm_ram_end_exclusive','header_bank','stream_banks','stream_bytes')},indent=2))
