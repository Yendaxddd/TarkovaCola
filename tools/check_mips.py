# Lista las texturas de un bundle: nombre, formato, tamano, mips y bytes (para comprobar la cadena de mipmaps).
# uso: python check_mips.py <bundle> [<bundle> ...]
import sys, math, UnityPy
for p in sys.argv[1:]:
    env = UnityPy.load(p)
    bad = 0
    for o in env.objects:
        if o.type.name != 'Texture2D': continue
        t = o.read()
        full = int(math.log2(max(t.m_Width, t.m_Height))) + 1
        ok = t.m_MipCount in (1, full)
        bad += not ok
        if len(sys.argv) == 2 or not ok:
            print(('  ' if ok else '!!'), t.m_Name, int(t.m_TextureFormat), t.m_Width, t.m_Height, 'mips', t.m_MipCount, '/', full, 'bytes', t.m_CompleteImageSize)
    print(p.split('\\')[-1], 'mal' if bad else 'ok', bad)
