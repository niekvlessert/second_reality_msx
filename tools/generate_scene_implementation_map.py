#!/usr/bin/env python3
"""Generate the programmer-facing scene implementation/ROM footprint map.

The goal is not to make a second linker.  Size values are read from the same
semantic manifests/reports used by the source build.  Shared controller code is
shown separately instead of being charged repeatedly to every scene.
"""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'/'SCENE_IMPLEMENTATION_MAP.md'

def j(path): return json.loads((ROOT/path).read_text())
def fmt(n): return f"{int(n):,} B"
def kib(n): return f"{int(n):,} B ({n/1024:.1f} KiB)"

intro=j('build/intro_alku_u2a/manifest.json')
forest=j('src/components/forest_screen2/manifest.json')
lens=j('src/components/lens_static_screen2/manifest.json')
lensctl=j('src/components/bank28_lens_controller/manifest.json')
cubectl=j('src/components/cube_screen2_controller/manifest.json')
cube=j('src/components/cube_screen2_delta/manifest.json')
dots=j('src/components/dots/generated/report.json')
rays=j('src/components/rays_screen2_delta/manifest.json')
late=j('build/late_screen5_restore/report.json')
s8=j('build/screen8_colorwave/report.json')
city=j('build/u2e_screen1_city/manifest.json')
end=j('build/ending_credits/manifest.json')
rt=j('src/components/runtime_late_sequence/generated/report.json')
phase=j('src/components/phase_abcde_records/manifest.json')
tech=j('src/components/techno_frame_streams/manifest.json')
runtime_phase=j('build/runtime_phase_aj/manifest.json')

# Derived figures.  These deliberately distinguish meaningful payload from full
# bank allocation/padding where the manifest exposes both.
intro_banks=len(intro['bank_sha256'])
intro_phys=intro_banks*8192
intro_code=intro['runtime_bytes']
intro_asset_bank_alloc=intro_phys-8192  # code bank is the one bank charged to code
forest_assets=forest['logical_bytes']+6144+6144
forest_phys=len(forest['physical_bank_sequence'])*8192+6144+6144
lens_code=lensctl['controller']['bytes']+lensctl['resident']['bytes']
lens_assets=lens['patterns_bytes']+lens['colors_bytes']+lensctl['palettes']['record_count']*lensctl['palettes']['record_bytes']
mode6_banks=4+len([b for b in range(148,180) if b not in {154,159,170,173}])+len(range(196,219))
mode6_phys=mode6_banks*8192
cube_code=cubectl['controller']['bytes']+cubectl['resident']['bytes']
cube_assets=cube['physical_stream_bytes']+cubectl['patterns_bytes']+cubectl['colors_bytes']+cube['controller_bank_table_length']+cubectl['palettes']['records']*cubectl['palettes']['record_bytes']
dots_assets=dots['record_bytes']+dots['descriptor_bytes']+6144+6144
rays_assets=rays['semantic_record_bytes']+rays['static_chunks'][0]['length']+rays['static_chunks'][1]['length']
rays_phys=len(rays['bank_sequence'])*8192+12288
pl=late['plasma_screen2']
plasma_assets=pl['compressed_total_bytes']+pl['static_source_bytes']+pl['frame_index_bytes']
plasma_excl_code=pl['decoder_bytes']+pl['ram_frame_helper_bytes']+pl['ram_dict_helper_bytes']
jp=late['jelly_packbits']
jelly_assets=jp['packed_total_bytes']+jp['record_bytes']+len((ROOT/'src/components/late_screen5_restore/assets_plasma/jelly_fade_palettes.bin').read_bytes())+len((ROOT/'src/components/late_screen5_restore/assets_plasma/jelly_r23_table.bin').read_bytes())
city_hold=sum(x['compressed_bytes'] for x in city['holds'])
city_assets=city['delta_stream_bytes_without_bank_padding']+city_hold
city_phys=city['delta_bank_aligned_bytes']+2*8192
ending_assets=end['resource_bytes']

rows=[
('ALKU / U2A intro + PAM','SCREEN 5','Hybrid / precomputed player','Prebuilt bitmap/packet data; CPU updates scrolling, sprites, timing and VDP transfers. PAM is a precomputed stream.',fmt(intro_code),f"~{fmt(intro_asset_bank_alloc)} bank allocation",fmt(intro_phys),'`intro_alku_u2a`'),
('Forest','SCREEN 2','Delta-stream player','Static pattern/colour dictionaries; 2 raw name frames then 691 N-vs-N-2 delta records.', 'shared',fmt(forest_assets),fmt(forest_phys),'`forest_screen2`'),
('Lens / head dictionaries','SCREEN 2','Hybrid','Static SCREEN2 dictionaries; controller performs the lens movement/palette work at runtime.',fmt(lens_code),fmt(lens_assets),'partial banks 28/40/41','`lens_static_screen2`, `bank28_lens_controller`'),
('Checkerboard / diamond / bouncing ball + devil','SCREEN 5','Precomputed assets + runtime controller','Bitmap/frame resources are prebuilt; bank-42 transition controller performs page/VDP/synchronisation work.',fmt(rt['transition_bank42_code_bytes']),fmt(mode6_phys),f"{mode6_banks} asset banks = {fmt(mode6_phys)}",'`mode6_frozen_screen5_assets`, `runtime_late_sequence`'),
('Devil/head tail + head-only zoom','SCREEN 2','Delta/precomputed player','782 generated delta frames from source frame 432; runtime/head controller selects and presents them.',f"shared bank43 ({fmt(rt['head_colourwave_bank43_controller_bytes'])})",fmt(55*8192),f"55 stream banks = {fmt(55*8192)}",'`deviltail`, `runtime_late_sequence`'),
('Colour wave','SCREEN 8','Static preload + VDP register animation','64 KiB logical raster is PackBits-compressed into 128 independent 512-byte chunks, preloaded one chunk/tick; visible movement is primarily V9938 R#23.',fmt(rt['screen8_packbits_ram_helper_bytes']+rt['screen8_gate_meaningful_bytes']),f"{fmt(s8['packed_total_bytes'])} packed + {fmt(s8['chunk_record_bytes'])} records",f"{len(s8['packed_banks'])} banks = {fmt(len(s8['packed_banks'])*8192)}",'`screen8_colorwave`, `runtime_late_sequence`'),
('Cube','SCREEN 2','Delta-stream player','Static SCREEN2 dictionaries + 736-frame N-vs-N-2 name-table stream; only changed runs are copied.',fmt(cube_code),fmt(cube_assets),f"stream {fmt(cube['physical_stream_bytes'])} + static/controller partial banks",'`cube_screen2_controller`, `cube_screen2_delta`'),
('DOTS','SCREEN 2','Offline-generated delta/player','Point animation is generated offline into 1,820 records; runtime consumes descriptors/runs rather than recalculating geometry.',fmt((ROOT/'build/semantic_dots/stream_ext_helper.bin').stat().st_size),fmt(dots_assets),'sparse full + tail placements','`dots`'),
('MINV area','SCREEN 2','Shared player / hybrid','Reuses DOTS dictionaries and renderer; only small scene glue/selection data is unique.',fmt(sum(p.stat().st_size for p in (ROOT/'build/minv_shared_dots').glob('*.bin'))),'shared DOTS assets','shared','`minv_shared_dots`, `dots`'),
('Rays','SCREEN 2','Delta-stream player','12 KiB static preload + 770 logical frames (4 full, 766 delta).',fmt((ROOT/'build/screen2_stream_controllers_41_47_61/bank_0061_tail.bin').stat().st_size),fmt(rays_assets),fmt(rays_phys),'`rays_screen2_delta`, shared bank61 controller'),
('PC-like 3D sinus/plasma','SCREEN 2','Precomputed frame player','No Z80 terrain calculation. 164 selected 32x24 name-table frames are independently ZX0-compressed; one frame is decoded and uploaded per MUSIC1 tick. Dictionaries/frame0 are hidden-preloaded during RAYS.',fmt(plasma_excl_code)+f" + shared bank695",fmt(plasma_assets),f"frame fragments capacity {fmt(sum(x['capacity'] for x in pl['bank_fragments']))}; static dictionaries share 769/770",'`late_screen5_restore` (historic directory name)'),
('Woman/beast / Jellypic','SCREEN 5','Static preload + VDP animation','One 27,136-byte logical image, repacked as 14 bounded PackBits chunks into hidden SCREEN5 page1; visible animation is R#23 spring + palette fade.',fmt(jp['ram_helper_bytes'])+f" + shared bank695",fmt(jelly_assets),'banks 769-771 shared with plasma dictionary tails','`late_screen5_restore`'),
('Future Crew wireframe city / ship','SCREEN 1','Precomputed delta player','901 precomputed SCREEN1 VRAM frames; v2.99K delta4 uses compact nibble run headers, record deduplication and packed 3-byte frame pointers while retaining periodic IRQ windows.',fmt(city['controller_used_bytes']),fmt(city_assets),f"{city['data_bank_count']} delta banks + 2 hold banks = {fmt(city_phys)} assets",'`u2e_screen1_city`'),
('Future Crew colour holds','SCREEN 5','Static compressed preload','Two compressed stills are preloaded and page-switched/faded; no per-pixel realtime renderer.', 'shared city controller',fmt(city_hold),f"2 banks = {fmt(2*8192)}",'`u2e_screen1_city`'),
('Ending credit cards / endscroll','SCREEN 5','Precompressed cards + realtime positioning','21 static card resources plus generated endscroll/signature; runtime performs entry/hold/exit easing and scrolling.',fmt(end['controller_used_bytes']),fmt(ending_assets),f"{fmt(end['resource_bytes'])} sparse resources + 1 controller bank",'`ending_credits`'),
]

phase_rows=[]
for name,key,mode,approach in [
 ('Phase AB','phase_ab_delta','SCREEN 2','delta records + static preload'),
 ('Phase C','phase_c_delta','SCREEN 2','delta records + staged static preload'),
 ('Phase D','phase_d_delta','SCREEN 1','delta/name-table player'),
 ('Phase E','phase_e','SCREEN 5','static image + palette sequence'),
]:
    v=phase['sources'][key]
    if key=='phase_e': assets=v['image_bytes']+v['palette_bytes']
    else: assets=v['logical_record_bytes']
    phase_rows.append((name,mode,approach,fmt(assets)))
for s in tech['streams']:
    mode='SCREEN 2'
    raw=s['frames']*s['frame_bytes']+s.get('static_bytes',0)
    phase_rows.append((s['name'].replace('_',' '),mode,'raw/precomputed 768-byte name-table player',fmt(raw)))

shared_phase=runtime_phase['bank454_bytes']+runtime_phase['bank20_prefix_bytes']+runtime_phase['bank245_lowhook']['length']+runtime_phase['bank256_highhooks']['length']

out=[]
out += ['# Scene implementation and ROM footprint map','',
'**Generated by `tools/generate_scene_implementation_map.py` from the current source-build manifests. Do not hand-edit size figures.**','',
'## How to read the sizes','',
'- **Code** is meaningful executable/runtime code where a component exposes it. `shared` means the code serves more than one visible scene and is deliberately not double-counted.',
'- **Assets** are meaningful packed/logical scene data in ROM: frame streams, dictionaries, palettes, compressed stills and tables. This is not necessarily equal to whole-bank allocation because many banks contain `$FF` padding or are shared.',
'- **Physical ROM** states full bank allocation when it is meaningful and unambiguous. Sparse/tail placements are described rather than rounded up, because rounding them to whole banks would overstate the scene cost.',
'- Soundtrack/sample packs and fixed/shared kernels are listed separately below; they are not charged to every scene that happens to play them.','',
'## Visible scene families','',
'| Scene | Mode | Rendering approach | What happens at runtime | Code | Assets | Physical ROM | Source |',
'|---|---|---|---|---:|---:|---|---|']
for r in rows:
    out.append('| '+' | '.join(str(x).replace('|','/') for x in r)+' |')

out += ['', '## Early recovered Phase A-J blocks','',
'The early recovered phase controller is highly shared, so assigning code bytes to an individual phase would be artificial. The shared Phase A-J runtime occupies **'+fmt(shared_phase)+' meaningful source bytes** across bank454/bank20/hooks (before unrelated bank padding).','',
'| Internal phase | Mode | Data strategy | Meaningful asset bytes |','|---|---|---|---:|']
# Phase A special
pha=j('src/components/phase_a_records/manifest.json')
phase_a_phys=pha['physical_bank_count']*8192
# logical file size is the asset itself
phase_a_asset=(ROOT/'src/components/phase_a_records/collapse_frames.pha1').stat().st_size if (ROOT/'src/components/phase_a_records/collapse_frames.pha1').exists() else phase_a_phys
out.append(f"| Phase A | SCREEN 5 | alternating page N-vs-N-2 delta records | {fmt(phase_a_asset)} (physical {fmt(phase_a_phys)}) |")
for r in phase_rows: out.append('| '+' | '.join(r)+' |')

pm=j('build/music_preload_pm/manifest.json'); sk=j('build/music_skaven_citysync/manifest.json')
out += ['', '## Shared audio and infrastructure (not charged per scene)','',
'| Shared item | ROM/data role | Size / allocation |','|---|---|---:|',
f"| Purple Motion MoonSound program/sample pack | Main soundtrack compilation and PCM used across many scenes | sample RAM payload {fmt(pm['sample_ram_bytes'])}; ROM component is banked/shared |",
f"| Late Skaven city-sync pack | PCM + header + order-14 stream used across plasma/Jelly/city handoff | PCM padded {fmt(sk['pcm_padded_bytes'])} + header {fmt(sk['header_bytes'])} + stream {fmt(sk['stream_bytes'])} |",
f"| Late plasma/Jelly controller bank 695 | Shared timing, audio preload, plasma/Jelly dispatch/data tables | {fmt(late['controller']['meaningful_bytes'])} meaningful before forest overlay |",
f"| Late sequence dispatcher | Routes ball/devil/cube/MINV/RAYS/late city controllers | {fmt(rt['dispatcher_meaningful_bytes'])} meaningful |",
'', '## Current late-sequence timing contract','',
'```text',
'BALL_ENTRY      7852',
'DEVIL_START     8716',
'colour-wave    10288',
'CUBE_PRE       12228',
'MINV_PRE       13716',
'RAYS_PRE       15638',
f"PLASMA_VISIBLE {late['timing']['plasma']['visible_tick']}",
f"JEL_VISIBLE    {late['timing']['jelly']['visible_tick']}",
f"CITY_VISIBLE   {late['timing']['city']['visible_tick']}",
'```','',
'## Important implementation distinction','',
'The current **PC-like plasma is not calculated as a voxel/ray field by the Z80**. The PC geometry was analysed offline and converted to a compact SCREEN 2 representation. At runtime the MSX decodes one ZX0-compressed 768-byte name table and uploads it. In contrast, effects such as the Jellypic spring do almost no frame-data playback: the image is loaded once and VDP register/palette changes create the visible motion.','']

DOC.write_text('\n'.join(out)+'\n')
print(DOC)
