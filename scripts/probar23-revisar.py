"""Ensaya la opcion a (Verificar paquete) de la 0.22 con UI interactiva."""
import json, pathlib, shutil, subprocess, sys, tempfile, time
from PIL import Image

base = pathlib.Path(__file__).resolve().parents[2]

def main():
    pkg = base / 'Tahoe' / 'medio.raw'
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        v = tmp / 'vars.fd'
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', v)
        serial = tmp / 'serial'
        args = ['qemu-system-x86_64', '-machine', 'q35,sata=off', '-accel', 'kvm',
                '-cpu', 'host', '-smp', '2', '-m', '3072', '-no-reboot',
                '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                '-drive', f'if=pflash,format=raw,file={v}',
                '-drive', 'if=none,id=live,format=raw,readonly=on,file=MacBoot-0.23.iso',
                '-device', 'virtio-blk-pci,drive=live,bootindex=1',
                '-drive', f'if=none,id=apple,format=raw,readonly=on,file={pkg}',
                '-device', 'virtio-blk-pci,drive=apple,serial=MBAPPLE14',
                '-device', 'virtio-tablet-pci',
                '-smbios', 'type=1,serial=MBTEST080',
                '-display', 'none', '-name', 'MacBoot 0.23 revisar',
                '-qmp', 'stdio', '-serial', f'file:{serial}']
        p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        p.stdout.readline()
        def command(name, **kw):
            p.stdin.write(json.dumps(dict(execute=name, arguments=kw)) + '\n')
            p.stdin.flush()
            while True:
                line = p.stdout.readline()
                if not line:
                    raise RuntimeError('QMP cerrado')
                obj = json.loads(line)
                if 'event' in obj:
                    continue
                if 'error' in obj:
                    raise RuntimeError(obj['error'])
                return obj.get('return')
        def keys(*names):
            for k in names:
                command('send-key', keys=[dict(type='qcode', data=k)])
                time.sleep(0.3)
        pos = 0
        pending = b''
        def wait(marker, timeout=120):
            nonlocal pos, pending
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if serial.exists():
                    data = serial.read_bytes()
                    if len(data) > pos:
                        pending += data[pos:]
                        pos = len(data)
                i = pending.find(marker)
                if i != -1:
                    out = pending[:i + len(marker)]
                    pending = pending[i + len(marker):]
                    return out
                if p.poll() is not None:
                    raise RuntimeError(f'QEMU termino antes de {marker!r}, codigo {p.returncode}')
                time.sleep(0.05)
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}')
        try:
            command('qmp_capabilities')
            wait(b'MACBOOT_LIVE_READY', 120)
            wait(b'UI:MENU', 30)
            wait(b'UI:FOCUS:M0', 5)
            keys('down', 'ret')
            wait(b'UI:CLICK', 5)
            wait(b'UI:ELEGIR:VERIFICAR', 5)
            wait(b'UI:MODO:REVISAR', 10)
            wait(b'UI:LISTO', 30)
            wait(b'UI:FOCUS:PRI', 5)
            command('screendump', filename=str(base / 'pantalla23-listo.ppm'))
            print('Revision directa abierta', flush=True)
            keys('ret')
            wait(b'UI:PROGRESO', 20)
            wait(b'UI:OK', 180)
            wait(b'UI:FOCUS:PRI', 5)
            command('screendump', filename=str(base / 'pantalla23-ok.ppm'))
            print('Revision directa verificada', flush=True)
            keys('ret')
            wait(b'UI:SIGUIENTE', 20)
            wait(b'UI:FOCUS:PRI', 5)
            time.sleep(0.3)
            keys('ret')
            wait(b'UI:FIN', 10)
            wait(b'UI:MENU', 20)
            wait(b'UI:FOCUS:M0', 5)
            time.sleep(0.3)
            keys('up', 'ret')
            wait(b'UI:ELEGIR:APAGAR', 5)
            rc = p.wait(timeout=20)
            print(f'Fin QEMU {rc}', flush=True)
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
        for n in ['pantalla23-listo', 'pantalla23-ok']:
            ppm = base / (n + '.ppm')
            if ppm.exists():
                Image.open(ppm).save(base / (n + '.png'))
                ppm.unlink()
        print('PRUEBA_23_REVISAR_OK', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
