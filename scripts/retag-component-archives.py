#!/usr/bin/env python3
"""Retag native component archives to match the XNU link platform (macOS 26)."""
import struct, sys, glob, os
def patch_macho(m):
    if struct.unpack_from("<I", m, 0)[0] != 0xfeedfacf: return False
    ncmds = struct.unpack_from("<I", m, 16)[0]; o = 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", m, o)
        if cmdsize < 8: return True
        if cmd == 0x32:
            struct.pack_into("<I", m, o+8, 1)
            struct.pack_into("<I", m, o+12, 26 << 16)
            struct.pack_into("<I", m, o+16, 0)
        o += cmdsize
    return True
def patch_ar(path):
    b = bytearray(open(path, "rb").read())
    if b[:8] != b"!<arch>\n":
        if patch_macho(b): open(path, "wb").write(bytes(b)); return 1
        return 0
    off = 8; n = 0
    while off + 68 <= len(b):
        hdr = bytes(b[off:off+60]); name = hdr[:16].decode("ascii","ignore").strip()
        try: size = int(hdr[48:58].split()[0])
        except: break
        body = off + 60
        nl = int(name[3:]) if name.startswith("#1/") else 0
        seg = b[body+nl:body+size]
        if len(seg) > 36 and struct.unpack_from("<I", seg, 0)[0] == 0xfeedfacf:
            patch_macho(seg); b[body+nl:body+size] = seg; n += 1
        off = body + size + (size % 2)
    if n: open(path, "wb").write(bytes(b))
    return n
root = sys.argv[1] if len(sys.argv) > 1 else "/opt/u/tree/build"
total = 0
for a in glob.glob(os.path.join(root, "*", "*.a")):
    total += patch_ar(a)
print("retagged members:", total)
