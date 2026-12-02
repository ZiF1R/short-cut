"""Minimal Aseprite file reader/writer, tuned to the tile files of this project.

Strategy: parse chunks, keep every chunk's header bytes verbatim, and for cel
chunks replace only the zlib-compressed (or raw) pixel payload. Chunk sizes,
frame size and header size are recomputed on write, everything else is copied
byte-for-byte, so the output stays valid for Unity's Aseprite importer.
"""
import struct
import zlib


def _find_zlib(data):
    """Return (start, end) of the zlib stream, or None."""
    for i in range(0, min(len(data), 64)):
        if data[i] == 0x78 and data[i + 1] in (0x01, 0x5e, 0x9c, 0xda):
            try:
                d = zlib.decompressobj()
                out = d.decompress(data[i:])
                if d.eof:
                    # accept only if decompression consumed a plausible chunk
                    return i, i + (len(data) - i - len(d.unused_data))
            except zlib.error:
                continue
    return None


class Cel:
    def __init__(self):
        self.prefix = b''        # header bytes before pixel data (verbatim)
        self.suffix = b''        # bytes after the zlib stream (verbatim)
        self.compressed = False  # True: zlib payload, False: raw payload
        self.w = 0
        self.h = 0
        self.pixels = None       # flat list of (r,g,b,a)

    @property
    def colors(self):
        return sorted(set(self.pixels))


class Chunk:
    def __init__(self, ctype, data):
        self.type = ctype
        self.data = bytearray(data)   # mutable copy, may be edited in place
        self.cel = None               # Cel if this is a cel chunk


class Frame:
    def __init__(self, duration=100):
        self.duration = duration
        self.chunks = []

    def cels(self):
        return [c.cel for c in self.chunks if c.cel]


class Sprite:
    def __init__(self, data):
        (size, magic, frames, w, h, depth, flags, speed,
         _z1, _z2, tidx, ncolors, pixwidth) = struct.unpack('<IHHHHHII I I B3xBH', data[:37])
        assert magic == 0xA5E0, 'not an aseprite file'
        self.w, self.h, self.depth = w, h, depth
        self.transparent_index = tidx
        self.header = bytearray(data[:128])   # verbatim, size field patched on write
        self.frames = []
        pos = 128
        for _ in range(frames):
            fbytes, fmagic, field_b, duration = struct.unpack('<IHHH', data[pos:pos + 10])
            chunks_dword = struct.unpack('<I', data[pos + 12:pos + 16])[0]
            n = field_b if field_b else chunks_dword
            fr = Frame(duration)
            fr.field_b_used = bool(field_b)
            cpos = pos + 16
            for _ in range(n):
                csize, ctype = struct.unpack('<IHH', data[cpos:cpos + 8])[:2]
                chunk = Chunk(ctype, data[cpos + 8:cpos + csize])
                if ctype == 0x2005:
                    chunk.cel = self._parse_cel(chunk.data)
                fr.chunks.append(chunk)
                cpos += csize
            assert cpos == pos + fbytes, 'chunk walk mismatch'
            self.frames.append(fr)
            pos += fbytes
        self._size = size

    @classmethod
    def load(cls, path):
        return cls(open(path, 'rb').read())

    def _parse_cel(self, data):
        cel = Cel()
        z = _find_zlib(data)
        if z:
            start, end = z
            cel.compressed = True
            cel.prefix = bytes(data[:start])
            cel.suffix = bytes(data[end:])
            raw = zlib.decompress(data[start:end])
        else:
            # raw pixels; try to find payload start so that len % (w*h) works
            cel.compressed = False
            n = self.w * self.h * (4 if self.depth == 32 else 1)
            raw = None
            for start in range(10, 24):
                if len(data) - start == n:
                    raw = bytes(data[start:])
                    cel.prefix = bytes(data[:start])
                    break
            assert raw is not None, 'cannot locate raw cel payload (%d vs %d)' % (len(data), n)
        if raw[:4] in (b'\x10\x00\x10\x00',) or raw[:2] == b'\x10\x00':
            pass
        # prefix usually ends with the WORD w,h fields
        if len(cel.prefix) >= 4:
            cw, ch = struct.unpack('<HH', cel.prefix[-4:])
            if cw in (self.w, self.w) and ch == self.h:
                cel.w, cel.h = cw, ch
                cel.prefix = cel.prefix[:-4]
            else:
                cel.w, cel.h = self.w, self.h
        else:
            cel.w, cel.h = self.w, self.h
        if self.depth == 32:
            cel.pixels = [tuple(raw[i:i + 4]) for i in range(0, len(raw), 4)]
        else:
            cel.pixels = list(raw)
        return cel

    def iterate_cels(self):
        for fr in self.frames:
            for cel in fr.cels():
                yield cel

    def dump(self):
        frame_datas = []
        for fr in self.frames:
            chunks = bytearray()
            for chunk in fr.chunks:
                payload = bytearray(chunk.data)
                if chunk.cel is not None:
                    cel = chunk.cel
                    if cel.compressed:
                        if self.depth == 32:
                            raw = b''.join(struct.pack('<BBBB', *p) for p in cel.pixels)
                        else:
                            raw = bytes(cel.pixels)
                        body = cel.prefix + struct.pack('<HH', cel.w, cel.h) \
                            + zlib.compress(raw, 9) + cel.suffix
                    else:
                        if self.depth == 32:
                            raw = b''.join(struct.pack('<BBBB', *p) for p in cel.pixels)
                        else:
                            raw = bytes(cel.pixels)
                        body = cel.prefix + raw
                    payload = body
                chunks += struct.pack('<IH', 6 + len(payload), chunk.type) + payload
            frame = bytearray()
            frame += struct.pack('<IHHH', 16 + len(chunks), 0xF1FA, 0, fr.duration)
            frame += b'\x00\x00'
            frame += struct.pack('<I', len(fr.chunks))
            frame += chunks
            frame_datas.append(bytes(frame))

        header = bytearray(self.header)
        struct.pack_into('<I', header, 0, 128 + sum(len(f) for f in frame_datas))
        out = bytes(header)
        for f in frame_datas:
            out += f
        return out

    def save(self, path):
        open(path, 'wb').write(self.dump())


def save_png(path, sp, scale=8):
    from PIL import Image
    if sp.depth == 32:
        img = Image.new('RGBA', (sp.w, sp.h), (0, 0, 0, 0))
        img.putdata([tuple(p) for p in sp.frames[0].cels()[0].pixels])
    else:
        img = Image.new('RGBA', (sp.w, sp.h), (255, 0, 255, 255))
    img = img.resize((sp.w * scale, sp.h * scale), Image.NEAREST)
    img.save(path)
    return img


if __name__ == '__main__':
    import sys
    sp = Sprite.load(sys.argv[1])
    print('size %dx%d depth=%d frames=%d' % (sp.w, sp.h, sp.depth, len(sp.frames)))
    for cel in sp.iterate_cels():
        print('cel %dx%d compressed=%s colors(%d): %s' %
              (cel.w, cel.h, cel.compressed, len(cel.colors), cel.colors[:16]))
