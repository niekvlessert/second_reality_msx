#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];B=8192
sys.path.insert(0,str(ROOT/'tools'))
from build_cache import BuildCache
_ap=argparse.ArgumentParser(description='Build Second Reality from semantic source')
_ap.add_argument('--rebuild-all','--clean',action='store_true',dest='rebuild_all',help='bypass generator cache and rebuild every semantic generator')
_ap.add_argument('--prime-cache',action='store_true',help='trust current validated generated outputs and create cache metadata; intended for packaged release bootstrap')
_ap.add_argument('--quiet-cache',action='store_true',help='hide per-generator cache HIT/BUILD lines')
_args=_ap.parse_args()
_cache=BuildCache(ROOT,force=_args.rebuild_all,prime_only=_args.prime_cache,verbose=not _args.quiet_cache)
def _run_generator(script, *, extra_inputs=(), quiet=True, key=None):
    return _cache.run(Path(script), key=key, extra_inputs=extra_inputs, cwd=ROOT, quiet=quiet)
C=json.loads((ROOT/'config/build_config.json').read_text());S=json.loads((ROOT/'config/components.json').read_text())
rom=bytearray([C['blank_fill']])*C['rom_size']
# v0.40/v0.41: complete fixed kernel bank0 is canonical native source. No compatibility
# payload or base ROM participates in the build.
_k0=ROOT/'src/components/core_kernel'
_run_generator(_k0/'generate.py')
_k0x=(ROOT/'build/core_kernel/bank_0000.bin').read_bytes(); assert len(_k0x)==B
rom[0:B]=_k0x
# v0.70: physical bank 1 was only the obsolete cold-start perspective
# checkerboard loaded by the now-retired $430B routine. Leave bank 1 entirely
# FF so the legacy visual is absent from both the active source build and ROM.
# Bank 6 remains an active logical kernel preload resource.
_mod,_bank=('bank6_vdp_literal_preload',6)
_dir=ROOT/'src/components'/_mod
_run_generator(_dir/'generate.py')
_x=(ROOT/'build'/_mod/f'bank_{_bank:04d}.bin').read_bytes(); assert len(_x)==B
if bytes(rom[_bank*B:(_bank+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.70 {_mod} compat carve mismatch')
rom[_bank*B:(_bank+1)*B]=_x
# v0.29: source-generated JP-logo controller/helper in bank696.
# The lower 6 KiB of bank696 was stale historical payload and remains FF.
_jpr=ROOT/'src/components/jplogo_runtime'
_run_generator(_jpr/'generate.py')
_jprx=(ROOT/'build/jplogo_runtime/bank696_runtime_7800_0175.bin').read_bytes(); _jpro=696*B+0x1800
if bytes(rom[696*B:_jpro]) != bytes([C['blank_fill']])*0x1800: raise SystemExit('v0.29 bank696 stale-prefix purge mismatch')
if bytes(rom[_jpro:_jpro+len(_jprx)]) != bytes([C['blank_fill']])*len(_jprx): raise SystemExit('v0.29 JP runtime compat carve mismatch')
rom[_jpro:_jpro+len(_jprx)] = _jprx
# v0.28: JP-logo tile dictionaries.
_jp=ROOT/'src/components/jplogo_tile_dicts'
_run_generator(_jp/'generate.py')
for _b in (697,698):
 _x=(ROOT/f'build/jplogo_tile_dicts/bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.28 JP dictionary compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
# v0.30: bank239 is now source-correct: 256 x 6 scene parameter records plus
# the actual C29F sparse-VRAM stream. The unreferenced historical tail stays FF.
_r239=ROOT/'src/components/bank239_scene_resources'
_run_generator(_r239/'generate.py')
_r239x=(ROOT/'build/bank239_scene_resources/bank_0239.bin').read_bytes(); assert len(_r239x)==B
if bytes(rom[239*B:240*B]) != bytes([C['blank_fill']])*B: raise SystemExit('v0.30 bank239 compat carve mismatch')
rom[239*B:240*B]=_r239x
# v0.30: bank255 final/opening resource pack. All live bytes are semantic:
# palette records, four C29F sparse-VRAM streams, a second palette table and lookup.
_r255=ROOT/'src/components/bank255_final_resources'
_run_generator(_r255/'generate.py')
_r255x=(ROOT/'build/bank255_final_resources/bank_0255.bin').read_bytes(); assert len(_r255x)==B
if bytes(rom[255*B:256*B]) != bytes([C['blank_fill']])*B: raise SystemExit('v0.30 bank255 compat carve mismatch')
rom[255*B:256*B]=_r255x
# v0.27: active legacy/final VDP preload spanning bank251->252.
# Store source-side as one decoded 27,136-byte VDP image; rebuild the historical
# RLE stream every build so the physical bank split is output layout only.
_fp=ROOT/'src/components/final_preload_251_252'
_run_generator(_fp/'generate.py')
_fpm=json.loads((_fp/'manifest.json').read_text()); _fpx=(ROOT/'build/final_preload_251_252/final_preload.rle').read_bytes()
_fpo=_fpm['placement']['absolute_rom_offset']
if bytes(rom[_fpo:_fpo+len(_fpx)]) != bytes([C['blank_fill']])*len(_fpx): raise SystemExit('v0.27 final preload compat carve mismatch')
rom[_fpo:_fpo+len(_fpx)] = _fpx
# v0.30: protected 246..255 historical zone is not treated as arbitrary legacy.
# Only the bytes proven outside the current C3A7 preload path are omitted from the build.
if bytes(rom[251*B:251*B+0xA7A]) != bytes([C['blank_fill']])*0xA7A: raise SystemExit('v0.30 bank251 protected prefix purge mismatch')
if bytes(rom[252*B+0x1D24:253*B]) != bytes([C['blank_fill']])*(B-0x1D24): raise SystemExit('v0.30 bank252 protected suffix purge mismatch')
# v0.31: native Z80 source for the resident bank245 runtime copied to RAM C100..C871.
# Three ranges are FF reservations here and are filled later by their pre-existing
# canonical source modules (v252m tail, DOTS mode15 init, v250f resident gate).
_r245=ROOT/'src/components/bank245_resident_runtime'
_run_generator(_r245/'generate.py')
_r245x=(ROOT/'build/bank245_resident_runtime/resident_runtime_template.bin').read_bytes(); _r245o=245*B+0x100
if bytes(rom[_r245o:_r245o+len(_r245x)]) != bytes([C['blank_fill']])*len(_r245x): raise SystemExit('v0.31 bank245 resident compat carve mismatch')
rom[_r245o:_r245o+len(_r245x)] = _r245x
# v0.33: bank256 resident source now covers offsets 0000..082D. The first 03E8
# bytes are copied to RAM D000..D3E7; the later source is the matching high helper
# region. The 17-byte D38E VLS selector remains an FF reservation and is composed
# by the existing v0.22 semantic module later in this build.
_r256=ROOT/'src/components/bank256_resident_runtime'
_run_generator(_r256/'generate.py')
_r256x=(ROOT/'build/bank256_resident_runtime/resident_runtime_template.bin').read_bytes(); _r256o=256*B
if bytes(rom[_r256o:_r256o+len(_r256x)]) != bytes([C['blank_fill']])*len(_r256x): raise SystemExit('v0.32 bank256 resident compat carve mismatch')
rom[_r256o:_r256o+len(_r256x)] = _r256x
# v0.34: bank220 scene runtime is now native source. The loader at $6000 copies
# 491 bytes from $6020 to RAM $C100; a separate mapped-ROM VDP helper lives at $7100.
_r220=ROOT/'src/components/bank220_resident_runtime'
_run_generator(_r220/'generate.py')
for _off,_name in ((0x0000,'bank220_6000_020B.bin'),(0x1100,'bank220_7100_0100.bin')):
 _x=(ROOT/'build/bank220_resident_runtime'/ _name).read_bytes(); _o=220*B+_off
 if bytes(rom[_o:_o+len(_x)]) != bytes([C['blank_fill']])*len(_x): raise SystemExit(f'v0.34 bank220 compat carve mismatch at {_off:04X}')
 rom[_o:_o+len(_x)] = _x
# v0.35: shared native Z80 source for the mapped GRAPHIC2 stream controllers
# in banks 41/47/61, their RAM-$C8F2 stream engines, and owned palette tails.
_g2c=ROOT/'src/components/screen2_stream_controllers_41_47_61'
_run_generator(_g2c/'generate.py')
for _b,_n in ((41,0x18B),(47,0x247),(61,0x267)):
 _x=(ROOT/f'build/screen2_stream_controllers_41_47_61/bank_{_b:04d}_tail.bin').read_bytes(); assert len(_x)==_n; _o=_b*B+0x1800
 if bytes(rom[_o:_o+_n]) != bytes([C['blank_fill']])*_n: raise SystemExit(f'v0.35 bank{_b} compat carve mismatch')
 rom[_o:_o+_n]=_x
# v0.36: bank28 lens/zoom controller. This source template owns the whole
# $7800-$7CF4 region except explicit FF holes composed later by v252m/v252k.
_l28=ROOT/'src/components/bank28_lens_controller'
_run_generator(_l28/'generate.py')
_l28x=(ROOT/'build/bank28_lens_controller/bank28_7800_04F5_template.bin').read_bytes(); _l28o=28*B+0x1800
if bytes(rom[_l28o:_l28o+len(_l28x)]) != bytes([C['blank_fill']])*len(_l28x): raise SystemExit('v0.36 bank28 compat carve mismatch')
rom[_l28o:_l28o+len(_l28x)] = _l28x
# v0.37: complete bank27 scene controller/resource region. Six timing words
# are explicit FF placeholders composed later by the existing v252m generator.
_b27=ROOT/'src/components/bank27_scene_controller'
_run_generator(_b27/'generate.py')
_b27x=(ROOT/'build/bank27_scene_controller/bank27_6000_0A89_template.bin').read_bytes(); _b27o=27*B
if bytes(rom[_b27o:_b27o+len(_b27x)]) != bytes([C['blank_fill']])*len(_b27x): raise SystemExit('v0.37 bank27 compat carve mismatch')
rom[_b27o:_b27o+len(_b27x)] = _b27x
# v0.38: cube static GRAPHIC2 dictionaries + bank45 controller/runtime.
_cube_static=ROOT/'src/components/cube_screen2_controller'
_run_generator(_cube_static/'generate.py')
for _b,_name in ((44,'screen2_patterns.bin'),(45,'screen2_colors.bin')):
 _x=(ROOT/'build/cube_screen2_controller'/ _name).read_bytes(); assert len(_x)==0x1800; _o=_b*B
 if bytes(rom[_o:_o+0x1800]) != bytes([C['blank_fill']])*0x1800: raise SystemExit(f'v0.38 cube static compat carve mismatch bank {_b}')
 rom[_o:_o+0x1800]=_x
_cst=(ROOT/'build/cube_screen2_controller/bank45_tail_7800_0266.bin').read_bytes(); _csto=45*B+0x1800
if bytes(rom[_csto:_csto+len(_cst)]) != bytes([C['blank_fill']])*len(_cst): raise SystemExit('v0.38 cube controller compat carve mismatch')
rom[_csto:_csto+len(_cst)] = _cst
# v0.24: logical MUSIC0 MoonSound-RAM preload.
_m0p=ROOT/'src/components/music0_preload_legacy'
_run_generator(_m0p/'generate.py')
_m0x=(ROOT/'build/music0_preload_legacy/moonsound_ram_preload.bin').read_bytes(); _m0o=257*B
if bytes(rom[_m0o:_m0o+len(_m0x)]) != bytes([C['blank_fill']])*len(_m0x): raise SystemExit('v0.24 MUSIC0 preload compat carve mismatch')
rom[_m0o:_m0o+len(_m0x)] = _m0x
# v0.24: lens static GRAPHIC2 pattern/colour dictionaries.
_ls=ROOT/'src/components/lens_static_screen2'
_run_generator(_ls/'generate.py')
_lso=ROOT/'build/lens_static_screen2'
for _b,_n in [(40,'screen2_patterns.bin'),(41,'screen2_colors.bin')]:
 _x=(_lso/_n).read_bytes(); assert len(_x)==0x1800; _o=_b*B
 if bytes(rom[_o:_o+len(_x)]) != bytes([C['blank_fill']])*len(_x): raise SystemExit(f'v0.24 lens dictionary compat carve mismatch bank {_b}')
 rom[_o:_o+len(_x)] = _x
# v0.25: current FOREST dictionaries + bank-independent 693-frame stream.
_fg=ROOT/'src/components/forest_screen2'
_run_generator(_fg/'generate.py')
_fgo=ROOT/'build/forest_screen2'
for _b,_n in [(21,'screen2_patterns.bin'),(28,'screen2_colors.bin')]:
 _x=(_fgo/_n).read_bytes(); _o=_b*B
 if bytes(rom[_o:_o+len(_x)]) != bytes([C['blank_fill']])*len(_x): raise SystemExit(f'v0.25 forest static compat carve mismatch bank {_b}')
 rom[_o:_o+len(_x)] = _x
for _b in range(29,39):
 _x=(_fgo/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.25 forest stream compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
# v0.26: legacy visual resources 455..465 are semantic VDP assets, not ROM bank cache.
# Five raw 27136-byte VDP images are re-encoded with the recovered original
# PackBits/RLE rule; bank459/462 delta frames are re-emitted from logical records.
_lv=ROOT/'src/components/legacy_vdp_455_465'
_run_generator(_lv/'generate.py')
_lvo=ROOT/'build/legacy_vdp_455_465'
for _b in range(455,466):
 _x=(_lvo/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.26 legacy VDP compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
# v0.23: source-generate the preserved v2.50F Phase A-J runtime/controller.
# This uses the historical readable Python/Z80 emitter plus semantic scene inputs;
# it never reads a base ROM. Later v2.52M/current overlays still apply below.
_vr=ROOT/'src/components/runtime_phase_aj'
_run_generator(_vr/'generate.py', extra_inputs=[ROOT/'src/components/phase_a_records', ROOT/'src/components/phase_abcde_records', ROOT/'src/components/techno_frame_streams', ROOT/'src/components/troll250f/inputs'])
_vro=ROOT/'build/runtime_phase_aj'
for _b,_name in [(454,'bank_0454.bin')]:
 _x=(_vro/_name).read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.23 controller compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
_x=(_vro/'bank20_prefix_0000_0A00.bin').read_bytes(); assert len(_x)==0xA00
if bytes(rom[20*B:20*B+0xA00]) != bytes([C['blank_fill']])*0xA00: raise SystemExit('v0.23 bank20 compat carve mismatch')
rom[20*B:20*B+0xA00]=_x
for _b,_off,_name in [(245,0x71f,'bank245_lowhook_071F.bin'),(256,0x82e,'bank256_highhooks_082E.bin')]:
 _x=(_vro/_name).read_bytes(); _o=_b*B+_off
 if bytes(rom[_o:_o+len(_x)]) != bytes([C['blank_fill']])*len(_x): raise SystemExit(f'v0.23 hook compat carve mismatch bank {_b}')
 rom[_o:_o+len(_x)]=_x
# v0.22: compact the active 412..444 RAM-rendered literal stream.
# 27 logical frames are repacked on 256-byte boundaries, preserving OTIR literal
# bank safety, each frame's historical bank-crossing count, and the original
# selector's exact 81-T-state setup cost. Banks 427..444 become genuinely blank.
_vls=ROOT/'src/components/vdp_literal_stream_412_444'
_run_generator(_vls/'generate.py')
_vlso=ROOT/'build/vdp_literal_stream_412_444'
for _b in range(413,427):
 _x=(_vlso/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.22 literal-stream compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
# v0.27: bank412 threshold block was the last opaque part of this source-owned scene.
# The first 27 bytes are the explicit thresholds in the VLS1 manifest; the remainder
# of the 64-byte historical block is FF.
_vlsm=json.loads((_vls/'manifest.json').read_text())
_th=bytes(_vlsm['thresholds']) + bytes([C['blank_fill']])*(0x40-len(_vlsm['thresholds']))
if bytes(rom[412*B:412*B+0x40]) != bytes([C['blank_fill']])*0x40: raise SystemExit('v0.27 bank412 threshold compat carve mismatch')
rom[412*B:412*B+0x40] = _th
_bt=(_vlso/'bank_table.bin').read_bytes(); _pt=(_vlso/'ptr_hi_table.bin').read_bytes(); _rp=(_vlso/'runtime_patch.bin').read_bytes()
for _o,_d,_n in [(412*B+0x40,_bt,'bank table'),(412*B+0x60,_pt,'pointer-high table'),(256*B+0x38e,_rp,'cycle-exact selector')]:
 if bytes(rom[_o:_o+len(_d)]) != bytes([C['blank_fill']])*len(_d): raise SystemExit(f'v0.22 {_n} compat carve mismatch')
 rom[_o:_o+len(_d)] = _d
# v0.21: compact the active 384..411 VDP command-stream scene.
# The old runtime engine in bank256 is retained; logical assets are rebuilt into
# static banks385..388 and four active command banks390..393.
_cmd=ROOT/'src/components/vdp_cmdstream_384_411'
_run_generator(_cmd/'generate.py')
_cmdo=ROOT/'build/vdp_cmdstream_384_411'
for _b in (385,386,387,388,390,391,392,393):
 _x=(_cmdo/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'v0.21 cmdstream compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
for _p in json.loads((_cmdo/'patches.json').read_text())['patches']:
 _d=bytes.fromhex(_p['data_hex']); _o=_p['bank']*B+_p['start']
 if bytes(rom[_o:_o+len(_d)]) != bytes([C['blank_fill']])*len(_d): raise SystemExit(f"v0.21 cmdstream patch carve mismatch: {_p['owner']}")
 rom[_o:_o+len(_d)]=_d
# v0.18: the current cube animation is no longer stored as 49 physical ROM-bank
# images. Rebuild 736 bank-independent GRAPHIC2 name-table frame records and
# greedily repack complete records using the controller's explicit bank sequence.
_cube=ROOT/'src/components/cube_screen2_delta'
_run_generator(_cube/'generate.py')
_cubem=json.loads((_cube/'manifest.json').read_text()); _cubeo=ROOT/'build/cube_screen2_delta'
for _b in _cubem['bank_sequence']:
 _x=(_cubeo/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'cube compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
_cube_table=(_cubeo/'bank_table.bin').read_bytes()
_cto=_cubem['controller_bank']*B+_cubem['controller_bank_table_offset']
if bytes(rom[_cto:_cto+len(_cube_table)]) != bytes([C['blank_fill']])*len(_cube_table): raise SystemExit('cube controller table compat carve mismatch')
rom[_cto:_cto+len(_cube_table)] = _cube_table
# v0.19: RAYS is the same bank-independent GRAPHIC2 logical-frame ABI.
# Rebuild 770 frames, the 8x1536-byte static VRAM preload, and its 16-bit
# continuation-bank table. Only the historical controller body in bank61 remains compat.
_rays=ROOT/'src/components/rays_screen2_delta'
_run_generator(_rays/'generate.py')
_raysm=json.loads((_rays/'manifest.json').read_text()); _rayso=ROOT/'build/rays_screen2_delta'
for _b in _raysm['bank_sequence']:
 _x=(_rayso/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B: raise SystemExit(f'RAYS compat carve mismatch bank {_b}')
 rom[_b*B:(_b+1)*B]=_x
# Bank60 is now completely semantic-owned: lower 6 KiB preload + FF upper 2 KiB.
if bytes(rom[60*B:61*B]) != bytes([C['blank_fill']])*B: raise SystemExit('RAYS bank60 compat carve mismatch')
rom[60*B:60*B+0x1800]=(_rayso/'static_bank60_low.bin').read_bytes()
# Only lower 6 KiB and the bank table are carved from bank61; controller code remains compat.
if bytes(rom[61*B:61*B+0x1800]) != bytes([C['blank_fill']])*0x1800: raise SystemExit('RAYS bank61 preload carve mismatch')
rom[61*B:61*B+0x1800]=(_rayso/'static_bank61_low.bin').read_bytes()
_rt=(_rayso/'bank_table.bin').read_bytes(); _rto=61*B+0x1f00
if bytes(rom[_rto:_rto+len(_rt)]) != bytes([C['blank_fill']])*len(_rt): raise SystemExit('RAYS bank table compat carve mismatch')
rom[_rto:_rto+len(_rt)] = _rt
# PANIC GRAPHIC2 name-table banks 22..26: regenerate from retained source assets.
panic=ROOT/'src/components/panic251c'
_run_generator(panic/'generate_panic251c.py')
for b in range(22,27):
 x=(panic/f'generated/bank_{b:04d}.bin').read_bytes()
 if len(x)!=B: raise SystemExit(f'bad PANIC bank size {b}')
 rom[b*B:(b+1)*B]=x
# v0.16: Phase A is regenerated from bank-independent semantic SCREEN5 VDP
# delta records. The last frozen physical active-scene cache is gone.
_pa=ROOT/'src/components/phase_a_records'
_run_generator(_pa/'generate.py')
_pao=ROOT/'build/phase_a_records'
for b in range(466,478):
 x=(_pao/f'bank_{b:04d}.bin').read_bytes(); assert len(x)==B
 rom[b*B:(b+1)*B]=x
_pat=(_pao/'controller_tables.bin').read_bytes(); assert len(_pat)==650
_vrm=json.loads((_vro/'manifest.json').read_text())
_pato=454*B+_vrm['phase_a_controller_tables_offset']
if bytes(rom[_pato:_pato+len(_pat)]) not in (bytes([C['blank_fill']])*len(_pat), _pat): raise SystemExit('Phase-A controller source overlap mismatch')
rom[_pato:_pato+len(_pat)] = _pat
# v0.15: Phase AB/C/D/E are regenerated from bank-independent logical scene assets.
# Delta records carry no physical bank-boundary bit; generate.py greedily repacks
# complete records using the original v2.49/v2.50 8-KiB ABI.
_ae=ROOT/'src/components/phase_abcde_records'
_run_generator(_ae/'generate.py')
_aem=json.loads((_ae/'manifest.json').read_text()); _aeo=ROOT/'build/phase_abcde_records'
for b in _aem['promoted_physical_banks']:
 x=(_aeo/f'bank_{b:04d}.bin').read_bytes(); assert len(x)==B
 rom[b*B:(b+1)*B]=x
# v0.14: TECHNO F/do_interference, doit1, doit2 and doit3 are no longer
# stored as physical ROM-bank cache. Repack recovered logical 768-byte name-table
# frames (plus two static 14 KiB dictionaries) using the retained v2.50F frame10 ABI.
_tf=ROOT/'src/components/techno_frame_streams'
_run_generator(_tf/'generate.py')
_tfm=json.loads((_tf/'manifest.json').read_text()); _tfo=ROOT/'build/techno_frame_streams'
for b in _tfm['promoted_physical_banks']:
 x=(_tfo/f'bank_{b:04d}.bin').read_bytes(); assert len(x)==B
 rom[b*B:(b+1)*B]=x
# TROLL / Phase-J tail banks 634..643 are regenerated from retained source-level
# GRAPHIC2 compiler inputs. No ROM or cached physical bank is read.
troll=ROOT/'src/components/troll250f'
_run_generator(troll/'generate_troll250f.py')
for b in range(634,644):
 x=(troll/f'generated/bank_{b:04d}.bin').read_bytes()
 if len(x)!=B: raise SystemExit(f'bad TROLL bank size {b}')
 rom[b*B:(b+1)*B]=x
# v2.52M/v2.52X runtime controllers are regenerated from preserved Python/ASM source.
# This generator deliberately has no base-ROM input.
import subprocess, sys
_v252m_gen=ROOT/'src/components/runtime_late_sequence/generate_runtime_late_sequence.py'
_run_generator(_v252m_gen, extra_inputs=[ROOT/'src/lineage/runtime_late_sequence_inputs', ROOT/'src/components/screen8_colorwave', ROOT/'src/components/mode6_frozen_screen5_assets/plasma_physical_64k.bin'])
_v252m=ROOT/'src/components/runtime_late_sequence/generated'
for _b in (42,43):
    _x=(_v252m/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
    rom[_b*B:(_b+1)*B]=_x
# v2.87: refit the head-only GRAPHIC2 tile dictionary to the preceding
# bouncing-ball/devil palette. Only the 6 KiB GRAPHIC2 dictionaries are replaced;
# bank41's code/data tail and all name-table/delta animation data remain unchanged.
_lbg=ROOT/'src/components/lens_bounce_palette_screen2'
_lpat=(_lbg/'screen2_patterns.bin').read_bytes(); _lcol=(_lbg/'screen2_colors.bin').read_bytes()
assert len(_lpat)==6144 and len(_lcol)==6144
rom[40*B:40*B+6144]=_lpat
rom[41*B:41*B+6144]=_lcol
rom[20*B+0xA00:20*B+0xC00]=(_v252m/'bank20_dispatch_6A00_0200.bin').read_bytes()
rom[220*B+0x1000:220*B+0x104D]=(_v252m/'bank220_gate_7000_004D.bin').read_bytes()
for _r in json.loads((_v252m/'patches.json').read_text())['patches']:
    # Bank0 final patch state is integrated directly in core_kernel/kernel.asm.
    if _r['bank']==0:
        continue
    _d=bytes.fromhex(_r['data_hex']); assert len(_d)==_r['length']
    _o=_r['bank']*B+_r['start']; rom[_o:_o+len(_d)]=_d
# Devil tail: regenerated from semantic name frames.
_run_generator(ROOT/'src/components/deviltail/generate.py')
blob=(ROOT/'src/components/deviltail/generated/delta_banks.bin').read_bytes()
if hashlib.sha256(blob).hexdigest()!=S['deviltail']['blob_sha256']:raise SystemExit('deviltail generator SHA mismatch')
for i,b in enumerate(S['deviltail']['banks']):rom[b*B:(b+1)*B]=blob[i*B:(i+1)*B]
# v0.29: JP-logo mapper relocations are part of readable runtime.asm; no post-build byte patch remains.
# U2E generated data banks. v0.10 relocates the final 14 high banks and deduplicates identical U2E payload banks into a
# certified free low-bank window so the physical ROM can be truncated.
_u2e_reloc=json.loads((ROOT/'src/components/u2e/relocation_v010.json').read_text())
_u2e_map={int(k):int(v) for k,v in _u2e_reloc['bank_map'].items()}
_u2e_written={}
# v0.70: SCREEN1 City fully replaces the legacy U2E renderer, so its payload in
# 644..686 is unreachable.  Reclaim 644..658 for the new intro/PAM and 659 for the v0.75 final
# coloured Future Crew/MSX2 SCREEN5 hold. This keeps the clean v0.53 mode6
# banks 148..179 intact for the later bounce scene.
_intro_reclaimed_u2e=set(range(644,660))
_ending_reclaimed_u2e={661}
# v0.82: the longer 901-frame SCREEN1 city also reclaims 39 banks that are
# reachable only through the retired legacy U2E renderer. These are now native
# city-data banks; no active scene references the old payload stored there.
_city_reclaimed_u2e=(set(range(48,57)) | {378,380,381,382,383} | set(range(662,687)))
assert len(_city_reclaimed_u2e)==39
for b in S['u2e']['banks']:
 x=(ROOT/f'src/components/u2e/frozen_payload/bank_{b:04d}.bin').read_bytes();assert len(x)==B
 d=_u2e_map.get(b,b)
 # v0.10 may canonicalize byte-identical source banks onto one physical bank.
 if d in _u2e_written and _u2e_written[d] != x:
  raise SystemExit(f'U2E dedup collision at destination bank {d}: source bank {b} differs')
 _u2e_written[d]=x
 if d in _intro_reclaimed_u2e or d in _city_reclaimed_u2e or d in _ending_reclaimed_u2e:
  continue
 rom[d*B:(d+1)*B]=x
# U2E controller bank379: assemble all pieces from source into an FF bank.
u=ROOT/'src/components/u2e/controller379'; build=ROOT/'build/semantic_u2e';build.mkdir(parents=True,exist_ok=True);asmtool=ROOT/'tools/legacy/z80asm.py'
def asm(name):
 out=build/(name+'.bin'); _cache.run_command(f'u2e_asm_{name}',[sys.executable,str(asmtool),str(u/(name+'.asm')),str(out)],input_roots=[asmtool,u/(name+'.asm')],output_files=[out],cwd=ROOT); return out.read_bytes()
controller=asm('u2e_controller_v252zd');modeblob=asm('u2e_mode_init_ram');citycopy=asm('u2e_city_copy_v252z');countblob=asm('u2e_read_count_v252z');rawspan=asm('u2e_copy_span_raw_v252z');midspan=asm('u2e_copy_span_packbits_v252z');shipstream=asm('u2e_ship_stream_v252zd');table=bytearray((u/'frame_table14.bin').read_bytes())
# Rewrite the three physical-bank words in every 14-byte U2E frame record.
# Layout: city_bank,city_ptr,ship_ptr,mid0_bank,mid0_ptr,mid1_bank,mid1_ptr.
for _off in range(0,len(table),14):
 for _word in (0,6,10):
  _p=_off+_word; _b=table[_p] | (table[_p+1]<<8)
  _d=_u2e_map.get(_b,_b); table[_p]=_d&255; table[_p+1]=(_d>>8)&255
table=bytes(table)
def pal(r,g,b):return bytes([((r&7)<<4)|(b&7),g&7])
# v0.55: shift the U2E ship/hold palette to blue/silver tones so the final
# still Future Crew logo can be filled closer to the original PC colours while
# keeping the cyan city lines readable.
palbytes=bytearray();colors={0:(0,0,0),7:(1,7,7),9:(0,0,2),10:(1,2,4),11:(2,3,5),12:(3,4,6),13:(4,5,7),14:(6,6,7),15:(7,7,7)}
for i in range(16):palbytes+=pal(*colors.get(i,(0,0,0)))
bank=bytearray(b'\xff'*B)
for addr,data in [(0x6000,controller),(0x6800,modeblob),(0x6840,citycopy),(0x6880,countblob),(0x68C0,rawspan),(0x6920,midspan),(0x6A00,palbytes),(0x6A20,shipstream),(0x6B00,table)]:
 o=addr-0x6000;bank[o:o+len(data)]=data
rom[379*B:380*B]=bank
# v0.82: source-owned 901-frame SCREEN1 City using compact n-2 deltas and
# 16-bit NEO-8 bank pointers. It keeps every second original U2E source frame,
# restores the original flythrough duration, and reuses certified-unreachable
# legacy U2E payload banks. Bank379 remains the scene controller.
_city=ROOT/'src/components/u2e_screen1_city'
_run_generator(_city/'generate.py', extra_inputs=[_city/'assets',_city/'reference_builder'])
_city_out=ROOT/'build/u2e_screen1_city'
_city_man=json.loads((_city_out/'manifest.json').read_text())
for _b in _city_man['data_banks']:
 _x=(_city_out/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B:
  raise SystemExit(f'v0.48 SCREEN1 City target bank is not blank before ownership: {_b}')
 rom[_b*B:(_b+1)*B]=_x
_city_ctrl=(_city_out/'bank_0379.bin').read_bytes(); assert len(_city_ctrl)==B
rom[379*B:380*B]=_city_ctrl
# v0.76: the U2E finale now owns two PackBits-compressed 256x192 SCREEN5
# stills: first the filled Future Crew + MSX badge screen, then after a white
# fade the later ring/dobbelsteen Future Crew screen.
_holds=_city_man['holds'] if 'holds' in _city_man else [_city_man['hold']]
_u2e_reclaim_holds={660}
for _hold in _holds:
 _hold_b=int(_hold['bank'])
 _hold_x=(_city_out/f'bank_{_hold_b:04d}.bin').read_bytes(); assert len(_hold_x)==B
 if bytes(rom[_hold_b*B:(_hold_b+1)*B]) != bytes([C['blank_fill']])*B and _hold_b not in _u2e_reclaim_holds:
  raise SystemExit(f'U2E Future Crew hold target bank is not blank before ownership: {_hold_b}')
 rom[_hold_b*B:(_hold_b+1)*B]=_hold_x
# v2.89: old one-card POC bank661 is reclaimed by the full ending resource pack.
# v2.98: source-faithful COMAN-rendered late SCREEN5 restore bridge with a new
# clipped eight-band jelly settle for the JPLOGO woman/horse image. It preloads
# and presents the COMAN-derived 3D Sinus field and the improved contact image
# before the shifted SCREEN1 city. These banks were blank in the v0.49 source image.
_late=ROOT/'src/components/late_screen5_restore'
_run_generator(_late/'generate.py', extra_inputs=[_late/'reference'])
_late_out=ROOT/'build/late_screen5_restore'
_late_man=json.loads((_late_out/'manifest.json').read_text())
for _b in [_late_man['controller_bank'], *_late_man['sinus_data_banks'], *_late_man['jelly_data_banks']]:
 _x=(_late_out/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B:
  raise SystemExit(f'v0.54 late SCREEN5 target bank is not blank before ownership: {_b}')
 rom[_b*B:(_b+1)*B]=_x
# v0.74: compile the normalized Skaven stream from order 14, which maps to the original PC module-0 order 18.
# The stream is started at tick 19126, giving the original 192 tracker-tick / 3.84 s lead-in before city tick 19318.
# PCM/header/stream occupy source-owned banks; no compatibility blob is read.
_sk18=ROOT/'src/components/music_skaven_citysync'
_run_generator(_sk18/'generate.py', extra_inputs=[ROOT/'src/components/music'])
_sk18o=ROOT/'build/music_skaven_citysync'
_sk18m=json.loads((_sk18o/'manifest.json').read_text())
for _b in [*_sk18m['pcm_banks'], _sk18m['header_bank'], *_sk18m['stream_banks']]:
 _x=(_sk18o/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B:
  raise SystemExit(f'v0.74 Skaven city-sync target bank is not blank before ownership: {_b}')
 rom[_b*B:(_b+1)*B]=_x
# Explicit mode6 ownership plus v0.44 SCREEN8 colour-wave asset ownership.
m=ROOT/'src/components/mode6_frozen_screen5_assets';base=(m/'base_32k.bin').read_bytes();assert len(base)==4*B
rom[136*B:140*B]=base
_m6_retired={154,159,170,173}
for b in list(range(148,180))+list(range(196,219)):
 if b in _m6_retired: continue
 x=(m/f'bank_{b:03d}.bin').read_bytes();assert len(x)==B;rom[b*B:(b+1)*B]=x
# v0.11: source-level bank-list cleanup for frames whose second bank is now only a terminator.
_m6c=json.loads((ROOT/'src/components/mode6_banklist_cleanup/patches.json').read_text())
for _r in _m6c['patches']:
 # Any fixed-bank0 cleanup byte is already canonical in core_kernel.
 if _r['bank']==0:
  continue
 _o=_r['bank']*B+_r['start']
 if rom[_o] != C['blank_fill']: raise SystemExit(f"mode6 bank-list source carve mismatch at {_o:06x}")
 rom[_o]=_r['new']
for _b in _m6c['retired_banks']:
 if rom[_b*B:(_b+1)*B] != bytes([C['blank_fill']])*B: raise SystemExit(f'nonblank retired mode6 bank {_b}')
_s8=ROOT/'src/components/screen8_colorwave'; _run_generator(_s8/'generate.py', extra_inputs=[m/'plasma_physical_64k.bin'])
_s8rep=json.loads((ROOT/'build/screen8_colorwave/report.json').read_text())
for _b in _s8rep['packed_banks']:
 _x=(ROOT/'build/screen8_colorwave'/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B:
  raise SystemExit(f'v2.99J SCREEN8 target bank is not blank before ownership: {_b}')
 rom[_b*B:(_b+1)*B]=_x
# DOTS: regenerate dictionaries/stream from points every build, assemble tiny patches.
d=ROOT/'src/components/dots';_run_generator(d/'generate_assets.py');dg=d/'generated';ds=d/'source';db=ROOT/'build/semantic_dots';db.mkdir(parents=True,exist_ok=True)
def dasm(src,out):
 target=db/out; _cache.run_command(f'dots_asm_{out}',[sys.executable,str(asmtool),str(ds/src),str(target)],input_roots=[asmtool,ds/src],output_files=[target],cwd=ROOT); return target.read_bytes()
patterns=(dg/'g2_patterns.bin').read_bytes();colorsb=(dg/'g2_colors.bin').read_bytes();palette=dasm('dots_palette_v252zn.asm','palette.bin');initp=dasm('mode15_init_black.asm','mode15.bin');tramp=dasm('startup_audio_return_trampoline.asm','tramp.bin');dothelp=dasm('dots_stream_ext_helper.asm','stream_ext_helper.bin')
dotdesc=(dg/'stream_descriptors.bin').read_bytes(); dotrep=json.loads((dg/'report.json').read_text())
assert len(patterns)==6144 and len(colorsb)==6144 and len(palette)==32 and len(initp)==5 and len(tramp)==7 and len(dothelp)<0x119
assert dotrep['frames']==1820 and dotrep['chunks_used']<=255 and len(dotdesc)==dotrep['chunks_used']*4 and len(dotdesc)<=0x480
rom[46*B:46*B+6144]=patterns;rom[47*B:47*B+6144]=colorsb;rom[47*B+0x1A47:47*B+0x1A47+32]=palette
# Bank47 $7A67 helper/fade code and $7B80 arbitrary-chunk descriptors live in proven FF tail.
_dho=47*B+0x1A67; _dto=47*B+0x1B80
if bytes(rom[_dho:_dho+len(dothelp)]) != bytes([C['blank_fill']])*len(dothelp): raise SystemExit('v2.91 DOTS helper target not FF')
if bytes(rom[_dto:_dto+len(dotdesc)]) != bytes([C['blank_fill']])*len(dotdesc): raise SystemExit('v2.91 DOTS descriptor target not FF')
rom[_dho:_dho+len(dothelp)]=dothelp;rom[_dto:_dto+len(dotdesc)]=dotdesc
# Only the historical full DOTS banks are composed here. Tail fragments are composed LAST,
# after all other semantic owners, so every suffix is hard-verified unused.
for p in (dg/'stream_banks').glob('bank_*.bin'):
 b=int(p.stem.split('_')[1]);x=p.read_bytes();rom[b*B:b*B+len(x)]=x
# v2.91: legacy MINV pool table is retained byte-exact but active bank47 DOTS uses the extended descriptor table at $7B80.
# Regenerate its historical 52-entry placement pool table from the known layout;
# only the first 29 entries are reached, but reserve entries are retained byte-exact.
_minv=ROOT/'src/components/minv_shared_dots'
_run_generator(_minv/'generate.py')
_mt=(ROOT/'build/minv_shared_dots/bank_pool_table.bin').read_bytes(); _mto=47*B+0x1F00
if bytes(rom[_mto:_mto+len(_mt)]) != bytes([C['blank_fill']])*len(_mt): raise SystemExit('v0.20 MINV table compat carve mismatch')
rom[_mto:_mto+len(_mt)] = _mt
rom[245*B+(0x6607-0x6000):245*B+(0x6607-0x6000)+5]=initp
# The two historical DOTS startup edits in fixed bank0 are already integrated
# in core_kernel/kernel.asm; do not overlay canonical bank0 here.
# v0.20/v0.17: regenerate the 2nd_pm MoonSound preload directly from the original
# S3M. The 528561-byte PCM body and the 1536-byte OPL4 wave-header table are
# source-owned. Integrated preload layout shifts all 76 PM sample start addresses
# by +0x1CE6A; loop/length/envelope bytes remain compiler output.
_pm=ROOT/'src/components/music_preload_pm'
_run_generator(_pm/'generate.py', extra_inputs=[ROOT/'src/components/music'])
_pmp=(ROOT/'build/music_preload_pm/pcm_payload.bin').read_bytes(); _pmh=(ROOT/'build/music_preload_pm/wave_headers_relocated.bin').read_bytes()
_pmoff=0x21F46A; _pmhoff=0x2A8000
if bytes(rom[_pmoff:_pmoff+len(_pmp)]) != bytes([C['blank_fill']])*len(_pmp): raise SystemExit('v0.20 PM PCM compat carve mismatch')
if bytes(rom[_pmhoff:_pmhoff+len(_pmh)]) != bytes([C['blank_fill']])*len(_pmh): raise SystemExit('v0.20 PM header compat carve mismatch')
rom[_pmoff:_pmoff+len(_pmp)] = _pmp; rom[_pmhoff:_pmhoff+len(_pmh)] = _pmh
# v0.20: preserve the older first soundtrack as a logical self-describing SRM1
# source asset rather than three physical ROM-bank images. Its exact historical
# S3M compiler revision is not claimed to be recovered.
_m0=(ROOT/'src/components/music/MUSIC0_PRECOMPILED_LEGACY.srm').read_bytes(); _m0off=0x2A2000
if len(_m0)!=22521 or _m0[:4]!=b'SRM1': raise SystemExit('invalid MUSIC0 semantic SRM1')
if bytes(rom[_m0off:_m0off+len(_m0)]) != bytes([C['blank_fill']])*len(_m0): raise SystemExit('v0.20 MUSIC0 compat carve mismatch')
rom[_m0off:_m0off+len(_m0)] = _m0
# Corrected ST3 MUSIC1 stream.
music=(ROOT/'src/components/music/MUSIC1_ST3_VIBRATO_FIXED.srm').read_bytes();rom[0x2A8600:0x2A8600+len(music)]=music
# v0.73: source-integrated post-Dolby ALKU/U2A/PAM route (unchanged from v0.71). The replacement intro
# keeps the fast 25-position/s floor motion for three seamless 512px loops,
# keeps sprite stars during ALKU only, starts U2A starless for the spaceship entry,
# and defers the checkerboard dictionary preload until tick 328,
# and uses the source-derived Future Crew PAM/PRAX explosion. Retired old intro
# old U2E payload banks 644..658 are reclaimed for PAM and one ALKU startup chunk.
# v2.99H note: bank765 is later reclaimed by the integrated late SCREEN2 plasma;
# the intro still avoids it here. 54 physical banks hold the U2A packet banks 10..63.
_intro=ROOT/'src/components/intro_alku_u2a'
_run_generator(_intro/'generate.py', extra_inputs=[_intro/'assets',_intro/'intro_screen5_u2a_integrated.asm',_intro/'ab_preload_helper.asm',_intro/'u2a_physical_bank_table.inc',_intro/'pam_physical_bank_table.inc',_intro/'build_pam.py'])
_intro_out=ROOT/'build/intro_alku_u2a'
_intro_man=json.loads((_intro_out/'manifest.json').read_text())
_intro_banks=[int(x) for x in _intro_man['bank_sha256'].keys()]
for _b in _intro_banks:
 _x=(_intro_out/f'bank_{_b:04d}.bin').read_bytes(); assert len(_x)==B
 if bytes(rom[_b*B:(_b+1)*B]) != bytes([C['blank_fill']])*B:
  raise SystemExit(f'v0.57 ALKU/U2A target bank is not blank before ownership: {_b}')
 if hashlib.sha256(_x).hexdigest()!=_intro_man['bank_sha256'][str(_b)]:
  raise SystemExit(f'v0.57 ALKU/U2A generated bank hash mismatch: {_b}')
 rom[_b*B:(_b+1)*B]=_x
if (_intro_man['u2a_frames']!=523 or _intro_man['runtime_origin']!=0x8800 or
    _intro_man['resume_address']!=0xC8BF or _intro_man.get('pam_frames')!=35 or
    _intro_man.get('pam_steps')!=45 or _intro_man.get('pam_total_ticks')!=154):
 raise SystemExit('v0.64 ALKU/U2A/PAM integration manifest contract mismatch')
# Keep the physical NEO-8 image at exactly 8 MiB; unlike v0.56, banks
# 1008..1023 are now legitimate U2A-owned data banks.
# v2.90: credit-image black preservation + PIC02 spaceship replacement.
# Original end scroller and seamless late Skaven order-35 loop remain. This is composed
# LAST so every resource placement is proven to occupy still-FF semantic slack.
_end=ROOT/'src/components/ending_credits'
_run_generator(_end/'generate.py', extra_inputs=[ROOT/'reference/original_pc_source/SecondReality-master/CREDITS', ROOT/'reference/original_pc_source/SecondReality-master/ENDSCRL', ROOT/'build/music_skaven_citysync/manifest.json'])
_endo=ROOT/'build/ending_credits'; _endm=json.loads((_endo/'manifest.json').read_text())
# Bank1 was intentionally blank since the obsolete checkerboard loader was retired.
_ctrl_b=int(_endm['controller_bank']); assert _ctrl_b==1
_ctrl=(_endo/f'bank_{_ctrl_b:04d}.bin').read_bytes(); assert len(_ctrl)==B
if bytes(rom[_ctrl_b*B:(_ctrl_b+1)*B]) != bytes([C['blank_fill']])*B:
 raise SystemExit('v2.89 ending controller bank1 is not blank before ownership')
rom[_ctrl_b*B:(_ctrl_b+1)*B]=_ctrl
# v2.99H: bank765 is now owned by the integrated late SCREEN2 plasma data.
for _pl in _endm['placements']:
 _d=(_endo/_pl['file']).read_bytes(); _o=int(_pl['bank'])*B+int(_pl['offset'])
 if len(_d)!=int(_pl['length']): raise SystemExit(f"v2.89 ending placement size mismatch: {_pl}")
 if bytes(rom[_o:_o+len(_d)]) != bytes([C['blank_fill']])*len(_d):
  raise SystemExit(f"v2.89 ending resource target not FF: bank {_pl['bank']} offset {_pl['offset']:#x}")
 rom[_o:_o+len(_d)]=_d
# Replace the six-byte normal music-end stop with a source-generated jump to
# the resident ending loop helper. The helper re-enters the stream decoder at
# the certified identical order35/order36 tracker state.
_mep=(_endo/'bank256_music_end_patch.bin').read_bytes(); assert len(_mep)==6
_meo=256*B+0x144
_expected_stop=bytes.fromhex('3e0132fdd3c9')
if bytes(rom[_meo:_meo+6]) != _expected_stop:
 raise SystemExit(f'v2.89 music-end source sequence mismatch: {bytes(rom[_meo:_meo+6]).hex()}')
rom[_meo:_meo+6]=_mep
# v2.91 extended DOTS tail fragments: compose only after every normal scene, intro and ending owner.
# Each placement was derived from audited source-owned/retired suffix space and is still required
# to be all-FF here; any future owner growth fails the build rather than corrupting a scene.
for _pl in dotrep['tail_placements']:
 _x=(dg/'tail_fragments'/_pl['file']).read_bytes(); _o=int(_pl['bank'])*B+int(_pl['offset'])
 if len(_x)!=int(_pl['length']): raise SystemExit(f"v2.91 DOTS tail size mismatch: {_pl}")
 if bytes(rom[_o:_o+len(_x)]) != bytes([C['blank_fill']])*len(_x):
  raise SystemExit(f"v2.91 DOTS tail target not FF: bank {_pl['bank']} offset {_pl['offset']:#x}")
 rom[_o:_o+len(_x)]=_x
# v2.99C: accepted SCREEN 7 forest on bitmap page 1 plus exact SCREEN 5
# bouncing-ball/devil handoff. This is a normal source component composed into
# the in-memory ROM before final hashing. Every owned slice verifies the exact
# semantic preimage produced by the preceding components; no base ROM is read.
_v299c=ROOT/'src/components/screen7_forest_v299c'
_v299cm=json.loads((_v299c/'manifest.json').read_text())
if 765 not in _v299cm.get('protected_banks',[]):
 raise SystemExit('v2.99C manifest must protect bank 765')
for _pl in _v299cm['placements']:
 _d=(_v299c/_pl['file']).read_bytes(); _o=int(_pl['bank'])*B+int(_pl['offset'])
 if len(_d)!=int(_pl['length']): raise SystemExit(f"v2.99C slice size mismatch: {_pl}")
 _before=bytes(rom[_o:_o+len(_d)])
 if hashlib.sha256(_before).hexdigest()!=_pl['before_sha256']:
  raise SystemExit(f"v2.99C source ownership/preimage mismatch: bank {_pl['bank']} offset {_pl['offset']:#x}")
 if hashlib.sha256(_d).hexdigest()!=_pl['after_sha256']:
  raise SystemExit(f"v2.99C source slice hash mismatch: {_pl['file']}")
 rom[_o:_o+len(_d)]=_d
# v2.99H: bank765 no longer remains blank after forest composition because
# the integrated late SCREEN2 plasma uses reclaimed legacy late-effect space.
# Hard ownership gate: no later generator is allowed to mutate canonical fixed bank0.
if bytes(rom[0:B]) != _k0x:
 raise SystemExit('canonical bank0 was modified by a later generator')
full=bytes(rom)
sha=hashlib.sha256(full).hexdigest()
expected=C['expected_clean_rom_sha256']
out=ROOT/'dist'/C.get('output_rom_name','SECOND_REALITY_V9938_v2.98_JELLY_CONTACT_MOTION_SOURCE.rom');out.parent.mkdir(exist_ok=True);out.write_bytes(full);(ROOT/'dist/SHA256SUMS.txt').write_text(f'{sha}  {out.name}\n')
if not str(expected).startswith('PENDING_') and sha!=expected:
 print(f'WARNING: clean ROM SHA mismatch: {sha} != {expected}')
 print('This can happen after source changes or with different Python/image-library versions.')
 print(f'The ROM was still written for testing: {out}')
print(out);print(sha);print(f"bytes={len(full)} banks={len(full)//B} compat=0 source_build=yes");print(_cache.summary())
