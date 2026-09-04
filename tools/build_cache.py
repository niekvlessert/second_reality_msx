#!/usr/bin/env python3
"""Content-addressed incremental cache for Second Reality semantic generators.

The cache is deliberately conservative:
- generator module inputs are hashed by content, never just timestamp;
- shared Z80 assembler/tool Python files are part of every generator signature;
- explicitly declared cross-module inputs can be added by the orchestrator;
- cached outputs are hashed too, so missing/corrupt output forces regeneration;
- --rebuild-all bypasses the cache but repopulates it.

The cache never substitutes a ROM or binary patch. It only decides whether a
source generator must be rerun; build_clean.py still composes a new blank ROM.
"""
from __future__ import annotations
from pathlib import Path
import hashlib, json, os, subprocess, sys, time

CACHE_VERSION = 2


def _iter_files(root: Path, excluded_dirs=frozenset({'generated','__pycache__','.buildcache'})):
    root = Path(root)
    if root.is_file():
        yield root
        return
    if not root.exists():
        return
    for p in sorted(root.rglob('*')):
        if not p.is_file():
            continue
        if any(part in excluded_dirs for part in p.parts[len(root.parts):]):
            continue
        yield p


def _sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


class BuildCache:
    def __init__(self, project_root: Path, force: bool=False, prime_only: bool=False, verbose: bool=True):
        self.root = Path(project_root).resolve()
        self.force = force
        self.prime_only = prime_only
        self.verbose = verbose
        self.dir = self.root / '.buildcache'
        self.path = self.dir / 'generators.json'
        self.entries = {}
        self.hits = 0
        self.misses = 0
        self.primed = 0
        if self.path.exists():
            try:
                obj = json.loads(self.path.read_text())
                if obj.get('version') == CACHE_VERSION:
                    self.entries = obj.get('entries', {})
            except Exception:
                self.entries = {}

    def _rel(self, p: Path) -> str:
        p = p.resolve()
        try: return p.relative_to(self.root).as_posix()
        except ValueError: return str(p)

    def _module_for_script(self, script: Path) -> Path:
        script = Path(script).resolve()
        sem = (self.root/'src/components').resolve()
        rel = script.relative_to(sem)
        return sem / rel.parts[0]

    def _signature(self, key: str, command, module: Path, extra_inputs) -> str:
        h = hashlib.sha256()
        h.update(f'cache-v{CACHE_VERSION}\0python={sys.version_info[:3]}\0key={key}\0'.encode())
        h.update(('cmd=' + '\0'.join(map(str,command)) + '\0').encode())
        # Component generators do not consume config/build_config.json.  In particular,
        # expected ROM hashes and output filenames are post-build metadata.  Hashing
        # that file here caused pinning a newly accepted ROM SHA to invalidate every
        # semantic generator (including the expensive U2E city build) even though no
        # generator input had changed.  Keep only true generator/tool dependencies.
        roots = [module, self.root/'tools/legacy'] + [Path(x) for x in extra_inputs]
        seen = set()
        for r in roots:
            r = Path(r)
            for p in _iter_files(r):
                rp = self._rel(p)
                if rp in seen: continue
                seen.add(rp)
                h.update(rp.encode()+b'\0')
                h.update(bytes.fromhex(_sha_file(p)))
        return h.hexdigest()

    def _output_roots(self, module: Path):
        name = module.name
        return [self.root/'build'/name, module/'generated']

    def _collect_outputs(self, module: Path):
        out = {}
        for d in self._output_roots(module):
            if not d.exists(): continue
            for p in sorted(d.rglob('*')):
                if p.is_file():
                    out[self._rel(p)] = {'size': p.stat().st_size, 'sha256': _sha_file(p)}
        return out

    def _outputs_valid(self, outputs) -> bool:
        if not outputs:
            return False
        for rel, meta in outputs.items():
            p = self.root/rel
            if not p.is_file() or p.stat().st_size != meta['size']:
                return False
            if _sha_file(p) != meta['sha256']:
                return False
        return True

    def _save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps({'version':CACHE_VERSION,'entries':self.entries}, indent=2, sort_keys=True)+'\n')
        os.replace(tmp, self.path)

    def run(self, script: Path, *, key: str|None=None, extra_inputs=(), cwd=None, quiet=True):
        script = Path(script).resolve()
        module = self._module_for_script(script)
        key = key or module.name
        command = [sys.executable, str(script)]
        sig = self._signature(key, command, module, extra_inputs)
        old = self.entries.get(key)

        if self.prime_only:
            outputs = self._collect_outputs(module)
            if not outputs:
                raise SystemExit(f'cannot prime cache for {key}: no generated outputs found')
            self.entries[key] = {'signature':sig,'outputs':outputs,'script':self._rel(script),'primed':True}
            self._save(); self.primed += 1
            if self.verbose: print(f'[cache] PRIME {key} ({len(outputs)} outputs)')
            return False

        if not self.force and old and old.get('signature') == sig and self._outputs_valid(old.get('outputs',{})):
            self.hits += 1
            if self.verbose: print(f'[cache] HIT   {key}')
            return False

        reason = 'forced' if self.force else ('no entry' if not old else 'inputs/output changed')
        self.misses += 1
        if self.verbose: print(f'[cache] BUILD {key} ({reason})')
        t0=time.perf_counter()
        kwargs={'check':True,'cwd':str(cwd or self.root)}
        if quiet: kwargs['stdout']=subprocess.DEVNULL
        subprocess.run(command, **kwargs)
        outputs = self._collect_outputs(module)
        if not outputs:
            raise SystemExit(f'generator {key} produced no cacheable outputs under build/{module.name} or {self._rel(module)}/generated')
        self.entries[key] = {'signature':sig,'outputs':outputs,'script':self._rel(script),'seconds':round(time.perf_counter()-t0,3)}
        self._save()
        return True

    def run_command(self, key: str, command, *, input_roots, output_files, cwd=None, quiet=True):
        """Cache a deterministic small build command such as Z80 assembly."""
        command=[str(x) for x in command]
        # Use the project root as a pseudo-module; the explicit input list is the dependency set.
        h=hashlib.sha256()
        h.update(f'cache-v{CACHE_VERSION}\0python={sys.version_info[:3]}\0key={key}\0'.encode())
        h.update(('cmd='+'\0'.join(command)+'\0').encode())
        seen=set()
        for r in [Path(x) for x in input_roots]:
            for fp in _iter_files(r):
                rel=self._rel(fp)
                if rel in seen: continue
                seen.add(rel); h.update(rel.encode()+b'\0'); h.update(bytes.fromhex(_sha_file(fp)))
        sig=h.hexdigest()
        output_files=[Path(x) for x in output_files]
        def collect():
            out={}
            for fp in output_files:
                if fp.is_file(): out[self._rel(fp)]={'size':fp.stat().st_size,'sha256':_sha_file(fp)}
            return out
        old=self.entries.get(key)
        if self.prime_only:
            outputs=collect()
            if len(outputs)!=len(output_files): raise SystemExit(f'cannot prime cache for {key}: assembly output missing')
            self.entries[key]={'signature':sig,'outputs':outputs,'command':command,'primed':True}; self._save(); self.primed+=1
            if self.verbose: print(f'[cache] PRIME {key} ({len(outputs)} outputs)')
            return False
        if not self.force and old and old.get('signature')==sig and self._outputs_valid(old.get('outputs',{})):
            self.hits+=1
            if self.verbose: print(f'[cache] HIT   {key}')
            return False
        reason='forced' if self.force else ('no entry' if not old else 'inputs/output changed')
        self.misses+=1
        if self.verbose: print(f'[cache] BUILD {key} ({reason})')
        t0=time.perf_counter(); kwargs={'check':True,'cwd':str(cwd or self.root)}
        if quiet: kwargs['stdout']=subprocess.DEVNULL
        subprocess.run(command,**kwargs)
        outputs=collect()
        if len(outputs)!=len(output_files): raise SystemExit(f'command {key} did not produce all declared outputs')
        self.entries[key]={'signature':sig,'outputs':outputs,'command':command,'seconds':round(time.perf_counter()-t0,3)}; self._save()
        return True

    def summary(self):
        if self.prime_only:
            return f'cache primed={self.primed}'
        return f'cache hits={self.hits} rebuilt={self.misses}'
