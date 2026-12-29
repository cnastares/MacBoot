"""Ensaya 0.24: cancelar en Preparar disco y camino de error sin disco válido."""
import json, pathlib, shutil, subprocess, sys, tempfile, time
from PIL import Image

base = pathlib.Path(__file__).resolve().parents[2]
logf = base / 'monitor24-error.log'

def log(msg):
    line = time.strftime('%T') + ' ' + msg
    with open(logf, 'a') as f:
        print(line, file=f, flush=True)
    print(line, flush=True)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        v = tmp / 'vars.fd'
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', v)
        serial = tmp / 'serial'
        args = ['qemu-system-x86_64', '-machine', 'q35,sata=off', '-accel', 'kvm',
                '-cpu', 'host', '-smp', '2', '-m', '3072', '-no-reboot',
                '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                '-drive', f'if=pflash,format=raw,file={v}',
                '-drive', 'if=none,id=live,format=raw,readonly=on,file=MacBoot-0.24.iso',
                '-device', 'virtio-blk-pci,drive=live,bootindex=1',
                '-device', 'virtio-tablet-pci',
                '-smbios', 'type=1,serial=MBTEST080',
                '-nic', 'user,model=virtio-net-pci,restrict=on',
                '-display', 'none', '-name', 'MacBoot 0.24 error',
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
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}: {pending[-700:].decode(errors="replace")}')
        def move_ui(ux, uy, fb_w=1280, fb_h=800):
            cw = 1066; offx = 107
            fx = offx + ux * cw / 800.0
            fy = uy * fb_h / 600.0
            command('input-send-event', events=[
                dict(type='abs', data=dict(axis='x', value=int(fx / fb_w * 32767))),
                dict(type='abs', data=dict(axis='y', value=int(fy / fb_h * 32767)))])
            time.sleep(0.25)
        def click_ui(ux, uy):
            move_ui(ux, uy)
            command('input-send-event', events=[dict(type='btn', data=dict(down=True, button='left'))])
            time.sleep(0.12)
            try:
                command('input-send-event', events=[dict(type='btn', data=dict(down=False, button='left'))])
            except (BrokenPipeError, RuntimeError):
                pass
            time.sleep(0.25)
        try:
            command('qmp_capabilities')
            wait(b'UI:MENU', 120)
            wait(b'UI:FOCUS:M0', 5)
            time.sleep(0.4)
            click_ui(400, 449)
            wait(b'UI:DISCO_CONF', 20)
            wait(b'UI:FOCUS:PRI', 5)
            log('Preparar disco abierto; probando Cancelar')
            click_ui(401, 545)
            wait(b'UI:VOLVER', 10)
            wait(b'UI:MENU', 20)
            wait(b'UI:FOCUS:M0', 5)
            log('Cancelar volvió al menu; probando error sin disco')
            click_ui(400, 449)
            wait(b'UI:DISCO_CONF', 20)
            wait(b'UI:FOCUS:PRI', 5)
            click_ui(648, 545)
            wait(b'UI:DISCO_ERROR', 30)
            wait(b'UI:FOCUS:PRI', 5)
            time.sleep(0.6)
            command('screendump', filename=str(base / 'pantalla24-disco-error.ppm'))
            log('Pantalla de error mostrada')
            click_ui(401, 545)
            wait(b'UI:VOLVER', 10)
            wait(b'UI:MENU', 20)
            wait(b'UI:FOCUS:M0', 5)
            click_ui(400, 503)
            wait(b'UI:ELEGIR:APAGAR', 10)
            rc = p.wait(timeout=20)
            log(f'Fin QEMU {rc}')
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
            text = serial.read_text(errors='replace')
            if 'DISCO:ERROR' not in text or 'DISCO:OK' in text:
                raise RuntimeError('Registro de disco inesperado')
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
        ppm = base / 'pantalla24-disco-error.ppm'
        if ppm.exists():
            im = Image.open(ppm)
            if im.getbbox() != (0, 0, 1280, 800):
                raise RuntimeError('Captura de error en blanco')
            im.save(base / 'pantalla24-disco-error.png')
            ppm.unlink()
        print('PRUEBA_24_ERROR_OK: cancelar y error sin disco funcionan', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
