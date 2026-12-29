import pathlib, subprocess, sys, time, tempfile
from uefi import run,journal
base=pathlib.Path(__file__).resolve().parents[1]
volume=pathlib.Path(sys.argv[1]).absolute()
if ',' in str(volume) or volume.is_symlink():
    sys.exit("Ruta no admitida")
nuevo = not volume.exists()
if not volume.exists():
    with volume.open("xb") as f:
        f.truncate(128*1024*1024)
    with tempfile.TemporaryDirectory() as tmp:
        (pathlib.Path(tmp)/"id").write_text("MACBOOT-LAB-07")
        subprocess.run(["mkfs.ext4","-q","-d",tmp,str(volume)],check=True)
if not volume.is_file() or volume.stat().st_size!=128*1024*1024:
    sys.exit("Volumen inválido")
for cycle in range(2):
    print("Ciclo",cycle+1,flush=True)
    start=int(time.time())
    try:
        report=run(base.parent/"MacBoot-0.13.iso",2,None,base/"motor",True,volume)
    finally:
        journal(start)
    expected=b"ESCRITURA_OK" if nuevo and cycle==0 else b"LECTURA_OK"
    if expected not in report: sys.exit("Fase inesperada")
    subprocess.run(["e2fsck","-fn",str(volume)],check=True)
    print("Apagado y verificación ext4 OK",flush=True)
