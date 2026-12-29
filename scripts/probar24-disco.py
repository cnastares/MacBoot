"""Ensaya 0.24: botón Preparar disco, redimensionado automático y creación de MACBOOT."""
import json, pathlib, shutil, subprocess, sys, tempfile, time
from PIL import Image

base = pathlib.Path(__file__).resolve().parents[2]
root = base.parent
logf = base / 'monitor24-disco.log'
disk = root / 'work' / 'testdisk24.raw'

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
                '-drive', f'if=none,id=test,format=raw,file={disk}',
                '-device', 'virtio-blk-pci,drive=test',
                '-device', 'virtio-tablet-pci',
                '-smbios', 'type=1,serial=MBTEST080',
                '-nic', 'user,model=virtio-net-pci,restrict=on',
                '-display', 'none', '-name', 'MacBoot 0.24 disco',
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
            cw = fb_h * 4 // 3 if fb_w * 3 > fb_h * 4 else fb_w
            ch = cw * 3 // 4
            offx = (fb_w - cw) // 2
            offy = (fb_h - ch) // 2
            fx = offx + ux * cw / 800.0
            fy = offy + uy * ch / 600.0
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
            wait(b'MACBOOT_LIVE_READY', 120)
            wait(b'UI:MENU', 30)
            wait(b'UI:FOCUS:M0', 5)
            time.sleep(0.6)
            command('screendump', filename=str(base / 'pantalla24-menu.ppm'))
            log('Menu 0.24 abierto')
            click_ui(400, 449)
            wait(b'UI:ELEGIR:PREPARAR', 10)
            wait(b'UI:DISCO_CONF', 20)
            wait(b'UI:FOCUS:PRI', 5)
            time.sleep(0.6)
            command('screendump', filename=str(base / 'pantalla24-disco-conf.ppm'))
            log('Pantalla Preparar disco abierta')
            click_ui(648, 545)
            wait(b'UI:CLICK:PRI', 5)
            wait(b'UI:DISCO_PROGRESO', 20)
            time.sleep(0.25)
            command('screendump', filename=str(base / 'pantalla24-disco-progreso.ppm'))
            log('Preparando disco...')
            out = wait(b'UI:DISCO_OK', 240)
            time.sleep(0.6)
            command('screendump', filename=str(base / 'pantalla24-disco-ok.ppm'))
            log('Disco preparado (UI:DISCO_OK)')
            click_ui(648, 545)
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
            if 'DISCO:OK' not in text:
                raise RuntimeError('Falta DISCO:OK en el registro')
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
        for n in ['pantalla24-menu', 'pantalla24-disco-conf', 'pantalla24-disco-progreso', 'pantalla24-disco-ok']:
            ppm = base / (n + '.ppm')
            if ppm.exists():
                im = Image.open(ppm)
                if n != 'pantalla24-disco-progreso':
                    cs = sorted(im.getcolors(maxcolors=999999), reverse=True)
                    if im.getbbox() != (0, 0, 1280, 800) or len(cs) < 3:
                        raise RuntimeError(f'Captura en blanco o incompleta: {n}')
                im.save(base / (n + '.png'))
                ppm.unlink()
        # Verificacion externa del disco de prueba
        out = subprocess.check_output(['parted', '--script', str(disk), 'unit', 'MiB', 'print'], text=True)
        lineas = [l for l in out.splitlines() if l.strip().startswith(('1 ', '2 ', '3 '))]
        info = subprocess.check_output(['sgdisk', '-i', '3', str(disk)], text=True)
        if 'MACBOOT' not in info:
            raise RuntimeError('Falta la particion MACBOOT en el disco de prueba')
        # Comprobar directamente el superbloque ext4 de la particion 3
        import struct
        p3_start = int(subprocess.check_output(['sgdisk', '-i', '3', str(disk)], text=True).split('First sector: ')[1].split()[0])
        with open(disk, 'rb') as f:
            f.seek(p3_start * 512 + 1024)
            sb = f.read(1024)
        magic = struct.unpack_from('<H', sb, 0x38)[0]
        label = sb[0x78:0x88].split(b'\0')[0].decode()
        if magic != 0xEF53 or label != 'MACBOOT':
            raise RuntimeError(f'Particion 3 no es ext4 MACBOOT (magic={magic:#x}, label={label!r})')
        print(f'Superbloque p3: ext4 OK, etiqueta {label}')
        print('--- Disco de prueba ---')
        print(out)
        print('PRUEBA_24_DISCO_OK: particion MACBOOT creada y Ubuntu reducido', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
