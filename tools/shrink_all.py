# Regenera los bundles del repo desde las copias originales a 2048 (TarkovaCola-backups/2026-11-21/bundles_2048):
# todo a 1024, salvo las jeringas del servidor (*_inj.bundle) a 512.
import subprocess, sys, pathlib
REPO = pathlib.Path(__file__).resolve().parent.parent
SRC = REPO.parent / 'TarkovaCola-backups' / '2026-11-21' / 'bundles_2048'
TOOL = pathlib.Path(__file__).resolve().parent / 'shrink_bundle.py'
for b in sorted(SRC.rglob('*.bundle')):
    rel = b.relative_to(SRC)
    dst = REPO / rel
    size = 512 if (rel.parts[0] == 'Server' and b.name.endswith('_inj.bundle')) else 1024
    r = subprocess.run([sys.executable, str(TOOL), str(b), str(dst), str(size)], capture_output=True, text=True)
    print(rel, size, (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else '')
    if r.returncode: sys.exit('fallo en ' + str(rel))
