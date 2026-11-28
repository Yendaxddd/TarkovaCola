# Reduce las texturas de un AssetBundle de Unity sin Unity (UnityPy):
#  - las texturas DXT1/DXT5 mayores que <max_px> se escalan (mitad en mitad) hasta caber,
#  - se recodifican en su mismo formato con la cadena de mipmaps COMPLETA hasta 1x1 (como Unity; con la cadena cortada en 4x4
#    las texturas salian negras con la calidad de texturas media/baja del juego),
#  - el .resS del bundle se reescribe solo con los datos nuevos (si no, el bundle no adelgaza).
# uso: python shrink_bundle.py <entrada.bundle> <salida.bundle> <max_px>
import sys, io, math
import UnityPy
from PIL import Image
from UnityPy.streams import EndianBinaryReader
from UnityPy.export import Texture2DConverter

BLOCK = {10: 8, 12: 16}      # bytes por bloque 4x4: DXT1, DXT5


def encode_full_chain(img, fmt, platform, blob):
    w, h = img.size
    levels = int(math.log2(max(w, h))) + 1
    data = bytearray(); cur = img
    for i in range(levels):
        lw, lh = max(1, w >> i), max(1, h >> i)
        if (lw, lh) != cur.size: cur = img.resize((lw, lh), Image.Resampling.LANCZOS)
        enc = cur if (lw >= 4 and lh >= 4) else cur.resize((max(4, lw), max(4, lh)), Image.Resampling.NEAREST)
        part = Texture2DConverter.image_to_texture2d(enc, fmt, platform, blob)[0]
        expect = max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4) * BLOCK[fmt]
        assert len(part) == expect, (lw, lh, len(part), expect)
        data += part
    return bytes(data), levels


def main(src, dst, MAX):
    env = UnityPy.load(src)
    bf = env.file
    res_key = next((k for k in bf.files if k.endswith('.resS')), None)
    if res_key is None: print('reducidas 0 (sin .resS)'); return
    old = bytes(bf.files[res_key].bytes)
    new = io.BytesIO()
    done = kept = 0
    for o in env.objects:
        if o.type.name != 'Texture2D': continue
        t = o.read()
        sd = t.m_StreamData
        if sd is None or not sd.size: continue
        fmt = int(t.m_TextureFormat)
        if max(t.m_Width, t.m_Height) > MAX and fmt in BLOCK:
            img = t.image
            w, h = t.m_Width, t.m_Height
            while max(w, h) > MAX: w //= 2; h //= 2
            platform = t.object_reader.platform if t.object_reader is not None else 0
            data, levels = encode_full_chain(img.resize((w, h), Image.Resampling.LANCZOS), fmt, platform, t.m_PlatformBlob)
            if not (t.m_MipCount and t.m_MipCount > 1):          # sin mipmaps en el original: solo el nivel 0
                data, levels = data[:max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * BLOCK[fmt]], 1
            t.m_Width, t.m_Height = w, h
            t.m_MipCount = levels
            if t.m_MipMap is not None: t.m_MipMap = levels > 1
            done += 1
        else:
            data = old[sd.offset:sd.offset + sd.size]
            kept += 1
        new.write(b'\0' * ((-new.tell()) % 16))
        off = new.tell()
        new.write(data)
        t.image_data = b''
        t.m_StreamData.offset = off
        t.m_StreamData.size = len(data)
        t.m_CompleteImageSize = len(data)
        t.save()
    oldr = bf.files[res_key]
    nr = EndianBinaryReader(new.getvalue())
    for a in ('flags', 'name', 'path'):
        if hasattr(oldr, a): setattr(nr, a, getattr(oldr, a))
    bf.files[res_key] = nr
    open(dst, 'wb').write(bf.save(packer='lz4'))
    print('reducidas', done, 'iguales', kept, 'resS', len(old) // 2**20, '->', len(new.getvalue()) // 2**20, 'MB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
