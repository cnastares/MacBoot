"""Abre MacBoot 0.23 en QEMU con ventana GTK para probar el flujo interactivo."""
import json, pathlib, shutil, socket, subprocess, sys, tempfile, time, os

base = pathlib.Path(__file__).resolve().parent
logf = base / 'monitor23-sesion.log'
pkg = base / 'Tahoe' / 'medio.raw'

def log(msg):
    line = time.strftime('%T') + ' ' + msg
    with open(logf, 'a') as f:
        print(line, file=f, flush=True)
    print(line, flush=True)

def main():
    if not pkg.is_file():
        sys.exit('Falta Tahoe/medio.raw')
    if not os.environ.get('DISPLAY'):
        sys.exit('No hay DISPLAY para abrir la ventana GTK')
    open(logf, 'w').close()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='macboot22-'))
    v = tmp / 'vars.fd'
    shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', v)
    serial = tmp / 'serial'
    status_sock = tmp / 'status'
    errf = open(base / 'qemu23.err', 'w')
    args = ['qemu-system-x86_64', '-machine', 'q35,sata=off', '-accel', 'kvm',
            '-cpu', 'host', '-smp', '2', '-m', '3072', '-no-reboot',
            '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
            '-drive', f'if=pflash,format=raw,file={v}',
            '-drive', 'if=none,id=live,format=raw,readonly=on,file=MacBoot-0.23.iso',
            '-device', 'virtio-blk-pci,drive=live,bootindex=1',
            '-device', 'pcie-root-port,id=slot1,chassis=1',
            '-device', 'virtio-tablet-pci',
            '-smbios', 'type=1,serial=MBTEST080',
            '-nic', 'user,model=virtio-net-pci,restrict=on',
            '-display', 'gtk', '-name', 'MacBoot 0.23',
            '-qmp', 'stdio', '-serial', f'file:{serial}',
            '-serial', f'unix:{status_sock},server=on,wait=off']
    log('Abriendo QEMU con MacBoot 0.23')
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=errf, text=True)
    p.stdout.readline()  # saludo QMP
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
    command('qmp_capabilities')
    radio = socket.socket(socket.AF_UNIX)
    radio.connect(str(status_sock))
    pos = 0
    buf = b''
    attached = False
    desc_start = None
    last_pct = -1
    descarga_activa = False
    try:
        while p.poll() is None:
            if serial.exists():
                data = serial.read_bytes()
                if len(data) > pos:
                    buf += data[pos:]
                    pos = len(data)
                while b'\n' in buf:
                    line, buf = buf.split(b'\n', 1)
                    s = line.strip().decode(errors='replace')
                    if s.startswith('UI:'):
                        log(s)
                        if s == 'UI:DESCARGA' and not attached:
                            descarga_activa = True
                            desc_start = time.monotonic()
                            last_pct = -1
                        elif s == 'UI:SIN_MEDIO' and not attached:
                            descarga_activa = False
                            command('blockdev-add', **{'driver': 'raw', 'node-name': 'apple', 'read-only': True,
                                    'file': {'driver': 'file', 'filename': str(pkg.resolve()), 'read-only': True}})
                            command('device_add', driver='virtio-blk-pci', drive='apple',
                                    serial='MBAPPLE14', bus='slot1', id='paquete')
                            attached = True
                            log('Medio Apple conectado en solo lectura')
            if descarga_activa and not attached:
                elapsed = time.monotonic() - desc_start
                pct = min(100, int(elapsed / 9 * 100))
                if pct != last_pct:
                    last_pct = pct
                    try:
                        radio.sendall(f'{pct}\n'.encode())
                    except OSError:
                        pass
                if elapsed >= 9.0:
                    command('blockdev-add', **{'driver': 'raw', 'node-name': 'apple', 'read-only': True,
                            'file': {'driver': 'file', 'filename': str(pkg.resolve()), 'read-only': True}})
                    command('device_add', driver='virtio-blk-pci', drive='apple',
                            serial='MBAPPLE14', bus='slot1', id='paquete')
                    attached = True
                    log('Medio Apple conectado en solo lectura')
            time.sleep(0.2)
        log(f'QEMU terminado con codigo {p.wait()}')
    except BrokenPipeError:
        log('Ventana cerrada')
    finally:
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait()
        try: p.stdin.close()
        except OSError: pass
        shutil.rmtree(tmp, ignore_errors=True)
        errf.close()

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
