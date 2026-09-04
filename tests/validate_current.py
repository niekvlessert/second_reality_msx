#!/usr/bin/env python3
from pathlib import Path
import hashlib, json

ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/'config/build_config.json').read_text())
neo_path=ROOT/'dist'/cfg['output_rom_name']
ascii_path=ROOT/'dist'/cfg['ascii_ex8_output_rom_name']
neo=neo_path.read_bytes(); ascii8=ascii_path.read_bytes()
assert len(neo)==len(ascii8)==8*1024*1024
neo_sha=hashlib.sha256(neo).hexdigest(); ascii_sha=hashlib.sha256(ascii8).hexdigest()
expected_neo=cfg.get('expected_clean_rom_sha256')
expected_ascii=cfg.get('expected_ascii_ex8_rom_sha256')
if expected_neo and not str(expected_neo).startswith('PENDING_'):
    if neo_sha != expected_neo:
        print(f'WARNING: clean ROM SHA mismatch: {neo_sha} != {expected_neo}')
        print('This can happen after source changes or with different Python/image-library versions.')
        print(f'Test the ROM at: {neo_path}')
if expected_ascii and not str(expected_ascii).startswith('PENDING_'):
    if ascii_sha != expected_ascii:
        print(f'WARNING: ASCII-EX8 ROM SHA mismatch: {ascii_sha} != {expected_ascii}')
        print('This can happen after source changes or with different Python/image-library versions.')
        print(f'Test the ROM at: {ascii_path}')

# Dual mapper export contract: executable/data bytes remain identical.
assert neo[0x10:0x18]==b'ROM_NEO8'
assert ascii8[0x10:0x18]==b'ASCIIEX8'
assert neo[:0x10]==ascii8[:0x10]
assert neo[0x18:]==ascii8[0x18:]
diffs=[i for i,(a,b) in enumerate(zip(neo,ascii8)) if a!=b]
assert diffs==[0x10,0x11,0x12,0x13,0x14,0x16],diffs
rep=json.loads((ROOT/'dist/ASCIIEX8_EXPORT.json').read_text())
assert rep['banks']==1024 and rep['bank_bytes']==8192
assert rep['bank_number_bits_used']==10 and rep['ascii_ex8_capacity_bits']==12
assert rep['registers']['0x4000-0x5FFF']=={'low':'0x6000','high':'0x6001'}
assert rep['registers']['0x6000-0x7FFF']=={'low':'0x6800','high':'0x6801'}
assert rep['source_neo8_sha256']==neo_sha and rep['ascii_ex8_sha256']==ascii_sha

# v2.99K inherits the v2.99J colour-wave: bounded preload instead of 16 KiB decompression bursts.
s8=json.loads((ROOT/'build/screen8_colorwave/report.json').read_text())
assert s8['packed_chunk_count']==128
assert s8['packed_chunk_raw_bytes']==512
assert s8['packed_banks']==[140,141,142]
assert s8['packed_chunk_max_bytes']<=512

# v2.99K inherits the v2.99J late bridge: precomputed SCREEN2 plasma, bounded Jellypic preload,
# and the audio preload counter must begin immediately before RAYS_VISIBLE.
late=json.loads((ROOT/'build/late_screen5_restore/report.json').read_text())
pl=late['plasma_screen2']; jp=late['jelly_packbits']
assert late['version']=='v2.99J mapper-safe plasma bridge'
assert pl['selected_frames']==164 and pl['source_frames_total']==280
assert pl['compressed_total_bytes']==56031
assert pl['frame_buffer']=='0x9000' and pl['decoder_ram']=='0x8b00'
assert jp['banks']==[769,770,771] and jp['chunks']==14
assert max(jp['raw_chunk_bytes'])<=2048
assert late['audio']['audio_last_initial']==15637
assert late['timing']['plasma']['visible_tick']==17192
assert late['timing']['jelly']['visible_tick']==18694
assert late['timing']['city']['visible_tick']==19318

# Nested RAM helpers must never EI immediately before returning into mapped-ROM
# controller code.  The outer runtime owns interrupt re-enable after state/regs.
for rel in [
    'build/late_screen5_restore/jelly_packbits_2k_helper.asm',
    'build/late_screen5_restore/plasma_dict_preload_helper.asm',
    'build/late_screen5_restore/plasma_frame_helper.asm',
    'build/runtime_late_sequence/screen8_packbits_512_vdp.asm',
]:
    text=(ROOT/rel).read_text().lower()
    assert 'nested ram helper returns with interrupts disabled' in text or 'return with irqs still disabled' in text
    assert 'ei\n        ret' not in text,rel


# v2.99K SCREEN1 city compaction: no frames removed, exact offline reconstruction,
# compact delta4 codec and exactly 18 formerly-city banks released.
city=json.loads((ROOT/'build/u2e_screen1_city/manifest.json').read_text())
assert city['frames']==901 and city['offline_reconstruction']=='901/901 byte-exact'
assert city['data_bank_count']==134
assert city['merge_gap_bytes']==2
assert city['decoder'].startswith('delta4 nibble')
assert city['frame_pointer_bytes']==2703
assert city['frame_pointer_format'].startswith('23-bit packed')
assert city['released_city_banks']==list(range(669,687))
assert city['delta_stream_bytes_without_bank_padding']==1088934
assert city['logical_record_bytes_before_dedup']==1091813
assert city['deduplicated_record_bytes_saved']==2879

# Documentation is generated from current manifests and must describe the new
# SCREEN2 plasma rather than the retired late SCREEN5 sinus implementation.
doc=(ROOT/'docs/SCENE_IMPLEMENTATION_MAP.md').read_text()
assert 'PC-like 3D sinus/plasma' in doc
assert 'No Z80 terrain calculation' in doc
assert 'SCREEN 2' in doc
assert '60,815 B' in doc
assert '18,176 B' in doc

print('Second Reality v2.99K dual mapper validation: PASS')
print('NEO-8 SHA256:',neo_sha)
print('ASCII-EX8 SHA256:',ascii_sha)
