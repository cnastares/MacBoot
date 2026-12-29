"""Ensaya el flujo grafico 0.21 con red Ubuntu y verificacion del paquete real."""
import json, pathlib, shutil, socket, subprocess, sys, tempfile, time
from PIL import Image

base = pathlib.Path(__file__).resolve().parents[2]
os_log = base / 'monitor21.log'

def log(msg):
    line = time.strftime('%T') + ' ' + msg
    with open(os_log, 'a') as f:
        print(line, file=f, flush=True)
    print(line, flush=True)

def main():
    pkg = base / 'Tahoe' / 'medio.raw'
    if not pkg.is_file():
        sys.exit('Falta Tahoe/medio.raw')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        v = tmp / 'vars.fd'
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', v)
        serial = tmp / 'serial'
        args = ['qemu-system-x86_64', '-machine', 'q35,sata=off', '-accel', 'kvm',
                '-cpu', 'host', '-smp', '2', '-m', '3072', '-no-reboot',
                '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                '-drive', f'if=pflash,format=raw,file={v}',
                '-drive', 'if=none,id=live,format=raw,readonly=on,file=MacBoot-0.21.iso',
                '-device', 'virtio-blk-pci,drive=live,bootindex=1',
                '-device', 'pcie-root-port,id=slot1,chassis=1',
                '-smbios', 'type=1,serial=MBTEST080',
                '-nic', 'user,model=virtio-net-pci,restrict=on',
                '-display', 'none', '-name', 'MacBoot 0.21',
                '-qmp', 'stdio', '-serial', f'file:{serial}',
                '-serial', f'unix:{tmp}/status,server=on,wait=off']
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
        def keys(*names, wait=0.45):
            for k in names:
                command('send-key', keys=[dict(type='qcode', data=k)])
                time.sleep(wait)
        def texto(s, wait=0.06):
            for ch in s:
                data = 'shift' if ch.isupper() else None
                if ch.isupper():
                    command('send-key', keys=[dict(type='qcode', data='shift'), dict(type='qcode', data=ch.lower())])
                else:
                    command('send-key', keys=[dict(type='qcode', data=ch)])
                time.sleep(wait)
        pos = 0
        pending = b''
        def wait(marker, timeout=120):
            nonlocal pos, pending
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if p.poll() is not None:
                    raise RuntimeError(f'QEMU termino antes de {marker!r}, codigo {p.returncode}')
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
                time.sleep(0.1)
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}: {pending[-800:].decode(errors="replace")}')
        try:
            command('qmp_capabilities')
            radio = socket.socket(socket.AF_UNIX)
            radio.connect(str(tmp / 'status'))
            log('Arrancando QEMU')
            wait(b'MACBOOT_LIVE_READY', 120)
            keys('i', 'ret')
            wait(b'INST:RED', 30)
            log('Menu de red abierto')
            keys('2', 'ret')
            wait(b'INST:NAT_OK', 40)
            log('Red de Ubuntu conectada')
            wait(b'INST:ESPERANDO', 20)
            command('blockdev-add', **{'driver': 'raw', 'node-name': 'apple', 'read-only': True,
                    'file': {'driver': 'file', 'filename': str(pkg.resolve()), 'read-only': True}})
            command('device_add', driver='virtio-blk-pci', drive='apple', serial='MBAPPLE14', bus='slot1', id='paquete')
            log('Medio Apple conectado en solo lectura')
            try:
                log('Bloques: ' + json.dumps(command('query-block'))[:400])
            except Exception as e:
                log(f'query-block error {e}')
            fin_ready = time.monotonic() + 30
            while True:
                radio.sendall(b'READY\n')
                try:
                    wait(b'INST:listo', 1.2)
                    break
                except RuntimeError:
                    if time.monotonic() > fin_ready:
                        raise
            command('screendump', filename=str(base / 'pantalla21-listo.ppm'))
            log('Pantalla lista mostrada')
            keys('ret')
            wait(b'INST:progreso', 20)
            wait(b'INST:ok', 180)
            command('screendump', filename=str(base / 'pantalla21-ok.ppm'))
            log('Paquete Apple verificado (INST:ok)')
            keys('ret')
            wait(b'INST:siguiente', 20)
            command('screendump', filename=str(base / 'pantalla21-siguiente.ppm'))
            log('Pantalla de siguiente paso mostrada')
            keys('ret')
            time.sleep(1.0)
            keys('4', 'ret')
            rc = p.wait(timeout=20)
            log(f'Fin QEMU {rc}')
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
        except Exception:
            with open(base / 'monitor21-error.log', 'a') as f:
                f.write((pending + b'\n').decode(errors='replace'))
            raise
        finally:
            if p.poll() is None:
                try:
                    command('screendump', filename=str(base / 'pantalla21-error.ppm'))
                except Exception:
                    pass
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
            if serial.exists():
                (base / 'monitor21-serial.txt').write_bytes(serial.read_bytes())
        for nombre in ['pantalla21-listo.ppm', 'pantalla21-ok.ppm', 'pantalla21-siguiente.ppm']:
            ppm = base / nombre
            if ppm.exists():
                Image.open(ppm).save(ppm.with_suffix('.png'))
                ppm.unlink()
        texto_log = serial.read_text(errors='replace')
        for marca in ['INST:ABIERTO', 'INST:RED', 'INST:NAT_OK', 'INST:RED_LISTA',
                      'INST:ESPERANDO', 'INST:listo', 'INST:progreso', 'INST:ok', 'INST:siguiente']:
            if marca not in texto_log:
                raise RuntimeError(f'Falta marca {marca}')
        if 'INST:error' in texto_log:
            raise RuntimeError('La verificacion mostro error')
        print('PRUEBA_21_OK: flujo grafico verificado en QEMU', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
