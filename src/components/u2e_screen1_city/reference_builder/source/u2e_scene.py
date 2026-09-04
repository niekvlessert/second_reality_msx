from pathlib import Path
import struct, math
import numpy as np

UNIT = 16384.0

class State:
    def __init__(self):
        self.m = [0] * 9
        self.x = self.y = self.z = 0
        self.on = False


def blocks(path: Path):
    b = path.read_bytes(); i = 0; out = {}
    while i + 8 <= len(b):
        tag = b[i:i+4].decode('latin1')
        ln = struct.unpack_from('<I', b, i+4)[0]
        data = b[i+8:i+8+ln]
        out.setdefault(tag, []).append(data)
        i += 8 + ln
        if tag == 'END ':
            break
    return out


def parse_object(base: Path, n: int):
    bl = blocks(base / f'U2E.{n:03d}')
    name = bl['NAME'][0].split(b'\0')[0].decode('latin1').strip('"')
    vd = bl['VERT'][0]
    vnum = struct.unpack_from('<h', vd, 0)[0]
    verts = []
    p = 4
    for _ in range(vnum):
        x, y, z, _norm, _res = struct.unpack_from('<lllhh', vd, p)
        p += 16
        verts.append((x, y, z))

    pd = bl['POLY'][0]
    faces = []
    edges = set()
    p = 2
    while p + 6 <= len(pd):
        sides = pd[p]
        if sides == 0 or p + 6 + 2 * sides > len(pd):
            break
        idx = list(struct.unpack_from('<' + 'H' * sides, pd, p + 6))
        idx = [i for i in idx if i < vnum]
        if len(idx) >= 3:
            faces.append(tuple(idx))
            for j in range(len(idx)):
                a, b = idx[j], idx[(j + 1) % len(idx)]
                if a != b:
                    edges.add(tuple(sorted((a, b))))
        p += 6 + 2 * sides
    return {
        'name': name,
        'vertices': np.array(verts, dtype=np.float64),
        'faces': faces,
        'edges': sorted(edges),
    }


class U2EScene:
    def __init__(self, scene_dir: Path):
        self.base = Path(scene_dir)
        mat = (self.base / 'U2E.00M').read_bytes()
        off = struct.unpack_from('<I', mat, 4)[0]
        vals = list(struct.unpack_from('<' + 'h' * ((len(mat) - off) // 2), mat, off))
        self.con = vals[0]
        self.oid = vals[1:self.con]
        self.objects = {n: parse_object(self.base, n) for n in sorted(set(self.oid))}
        self.stream = (self.base / 'U2E.0AB').read_bytes()
        self.states = [State() for _ in range(self.con)]
        self.pos = 0
        self.frame_index = 0

    @staticmethod
    def _s8(v):
        return v - 256 if v & 128 else v

    def _lsget(self, f):
        t = f & 3
        if t == 0:
            return 0
        if t == 1:
            v = self._s8(self.stream[self.pos]); self.pos += 1; return v
        if t == 2:
            v = int.from_bytes(self.stream[self.pos:self.pos+2], 'little', signed=True); self.pos += 2; return v
        v = int.from_bytes(self.stream[self.pos:self.pos+4], 'little', signed=True); self.pos += 4; return v

    def next_frame(self):
        onum = 0
        while True:
            a = self.stream[self.pos]; self.pos += 1
            if a == 0xff:
                a2 = self.stream[self.pos]; self.pos += 1
                if a2 <= 0x7f:
                    fov = a2 << 8
                    break
                if a2 == 0xff:
                    return None
            if (a & 0xc0) == 0xc0:
                onum = (a & 0x3f) << 4
                a = self.stream[self.pos]; self.pos += 1
            onum = (onum & 0xff0) | (a & 0x0f)
            if a & 0xc0 == 0x80:
                self.states[onum].on = True
            elif a & 0xc0 == 0x40:
                self.states[onum].on = False
            mode = a & 0x30
            pflag = 0
            if mode == 0x10:
                pflag = self.stream[self.pos]; self.pos += 1
            elif mode == 0x20:
                pflag = self.stream[self.pos] | (self.stream[self.pos+1] << 8); self.pos += 2
            elif mode == 0x30:
                pflag = self.stream[self.pos] | (self.stream[self.pos+1] << 8) | (self.stream[self.pos+2] << 16); self.pos += 3
            st = self.states[onum]
            st.x += self._lsget(pflag)
            st.y += self._lsget(pflag >> 2)
            st.z += self._lsget(pflag >> 4)
            t = 2 if pflag & 0x40 else 1
            for b in range(9):
                if pflag & (0x80 << b):
                    st.m[b] += self._lsget(t)

        cam = self.states[0]
        A = np.array(cam.m, dtype=np.float64).reshape(3, 3) / UNIT
        cp = np.array([cam.x, cam.y, cam.z], dtype=np.float64)
        half = (fov / 65536.0 * 2 * math.pi) / 2
        fx = 159.5 / max(1e-6, math.tan(half))
        fy = fx * 225 / 256
        active = []
        for i in range(1, self.con):
            if not self.states[i].on:
                continue
            st = self.states[i]
            obj = self.objects[self.oid[i-1]]
            B = np.array(st.m, dtype=np.float64).reshape(3, 3) / UNIT
            C = A @ B
            pp = A @ np.array([st.x, st.y, st.z], dtype=np.float64) + cp
            tv = obj['vertices'] @ C.T + pp
            active.append((obj, tv))
        out = {'index': self.frame_index, 'fov': fov, 'fx': fx, 'fy': fy, 'objects': active}
        self.frame_index += 1
        return out


def project(v, fx, fy):
    # Preserve the exact baseline screen mapping.
    x = (fx * v[0] / v[2] + 159.5) * 0.8
    y = (fy * v[1] / v[2] + 99.5) * 0.96
    return x, y


def clip_line_near(a, b, near=512.0):
    a = np.asarray(a, dtype=np.float64).copy()
    b = np.asarray(b, dtype=np.float64).copy()
    za, zb = a[2], b[2]
    if za < near and zb < near:
        return None
    if za < near:
        t = (near - za) / (zb - za); a = a + t * (b - a); a[2] = near
    if zb < near:
        t = (near - zb) / (za - zb); b = b + t * (a - b); b[2] = near
    return a, b


def clip_polygon_near(poly, near=512.0):
    if len(poly) < 3:
        return []
    inp = [np.asarray(p, dtype=np.float64).copy() for p in poly]
    out = []
    prev = inp[-1]
    prev_in = prev[2] >= near
    for cur in inp:
        cur_in = cur[2] >= near
        if cur_in != prev_in:
            t = (near - prev[2]) / (cur[2] - prev[2])
            inter = prev + t * (cur - prev)
            inter[2] = near
            out.append(inter)
        if cur_in:
            out.append(cur)
        prev, prev_in = cur, cur_in
    return out
