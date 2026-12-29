"""Ensaya flujo 0.23: menu grafico, red con teclado y asistente interactivo."""
import json, pathlib, shutil, socket, subprocess, sys, tempfile, time

base = pathlib.Path(__file__).resolve().parents[2]
logf = base / 'monitor23.log'

def log(msg):
    line = time.strftime('%T') + ' ' + msg
    with open(logf, 'a') as f:
        print(line, file=f, flush=True)
    print(line, flush=True)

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
                '-device', 'pcie-root-port,id=slot1,chassis=1',
                '-device', 'virtio-tablet-pci',
                '-smbios', 'type=1,serial=MBTEST080',
                '-nic', 'user,model=virtio-net-pci,restrict=on',
                '-display', 'none', '-name', 'MacBoot 0.23',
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
        def key(k, pausa=0.25):
            command('send-key', keys=[dict(type='qcode', data=k)])
            time.sleep(pausa)
        def keys(*ks):
            for k in ks:
                key(k)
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
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}: {pending[-600:].decode(errors="replace")}')
        def ui_abs(ux, uy, fb_w=1280, fb_h=800):
            cw = fb_h * 4 // 3 if fb_w * 3 > fb_h * 4 else fb_w
            ch = cw * 3 // 4
            offx = (fb_w - cw) // 2
            offy = (fb_h - ch) // 2
            fx = offx + ux * cw / 800.0
            fy = offy + uy * ch / 600.0
            return int(fx / fb_w * 32767), int(fy / fb_h * 32767)
        def move_ui(ux, uy):
            ax, ay = ui_abs(ux, uy)
            command('input-send-event', events=[
                dict(type='abs', data=dict(axis='x', value=ax)),
                dict(type='abs', data=dict(axis='y', value=ay))])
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
            radio = socket.socket(socket.AF_UNIX)
            radio.connect(str(tmp / 'status'))
            wait(b'MACBOOT_LIVE_READY', 120)
            wait(b'UI:MENU', 30)
            wait(b'UI:FOCUS:M0', 5)
            log('Menu grafico principal abierto')
            key('down'); wait(b'UI:FOCUS:M1', 5)
            key('up'); wait(b'UI:FOCUS:M0', 5)
            log('Navegacion del menu con flechas OK')
            move_ui(400, 447); wait(b'UI:FOCUS:M1', 5)
            move_ui(400, 385); wait(b'UI:FOCUS:M0', 5)
            log('Resaltado del menu con raton OK')
            click_ui(400, 385)
            wait(b'UI:CLICK', 5)
            wait(b'UI:ELEGIR:INSTALAR', 5)
            wait(b'INST:RED', 30)
            command('screendump', filename=str(base / 'pantalla23-red.ppm'))
            log('Instalar macOS elegido con clic; menu de red abierto')
            keys('down', 'ret')
            wait(b'INST:ELEGIDO_2', 10)
            wait(b'INST:NAT_OK', 40)
            wait(b'UI:DESCARGA', 20)
            log('Conexion de Ubuntu elegida con flecha + Enter')
            radio.sendall(b'37\n'); time.sleep(0.4)
            command('blockdev-add', **{'driver': 'raw', 'node-name': 'apple', 'read-only': True,
                    'file': {'driver': 'file', 'filename': str(pkg.resolve()), 'read-only': True}})
            command('device_add', driver='virtio-blk-pci', drive='apple', serial='MBAPPLE14', bus='slot1', id='paquete')
            fin = time.monotonic() + 30
            while True:
                radio.sendall(b'READY\n')
                try:
                    wait(b'UI:LISTO', 1.2); break
                except RuntimeError:
                    if time.monotonic() > fin:
                        raise
            wait(b'UI:FOCUS:PRI', 5)
            log('Medio detectado: pantalla Listo')
            key('tab'); wait(b'UI:FOCUS:SEC', 5)
            key('tab'); wait(b'UI:FOCUS:PRI', 5)
            key('right'); wait(b'UI:FOCUS:SEC', 5)
            key('left'); wait(b'UI:FOCUS:PRI', 5)
            log('Foco por teclado en botones OK')
            move_ui(401, 545); wait(b'UI:FOCUS:SEC', 5)
            move_ui(648, 545); wait(b'UI:FOCUS:PRI', 5)
            log('Hover con raton OK')
            click_ui(401, 545)
            wait(b'UI:CLICK:SEC', 5)
            wait(b'UI:VOLVER_RED', 5)
            wait(b'INST:RED', 20)
            log('Volver con raton regresa a la red')
            keys('down', 'ret')
            wait(b'INST:ELEGIDO_2', 10)
            wait(b'INST:NAT_OK', 40)
            wait(b'UI:LISTO', 20)
            wait(b'UI:FOCUS:PRI', 5)
            click_ui(648, 545)
            wait(b'UI:CLICK:PRI', 5)
            wait(b'UI:PROGRESO', 20)
            log('Verificacion iniciada con clic')
            time.sleep(1.2)
            key('esc')
            wait(b'UI:CANCEL_VERIF', 10)
            wait(b'UI:LISTO', 10)
            wait(b'UI:FOCUS:PRI', 5)
            log('Cancelacion durante la verificacion OK')
            key('ret')
            wait(b'UI:PROGRESO', 20)
            wait(b'UI:OK', 180)
            wait(b'UI:FOCUS:PRI', 5)
            log('Paquete Apple verificado (UI:OK)')
            key('tab'); wait(b'UI:FOCUS:SEC', 5)
            key('tab'); wait(b'UI:FOCUS:PRI', 5)
            click_ui(648, 545)
            wait(b'UI:CLICK:PRI', 5)
            wait(b'UI:SIGUIENTE', 20)
            wait(b'UI:FOCUS:PRI', 5)
            log('Pantalla de siguiente paso mostrada')
            key('tab'); wait(b'UI:FOCUS:SEC', 5)
            key('tab'); wait(b'UI:FOCUS:PRI', 5)
            key('ret')
            wait(b'UI:FIN', 10)
            wait(b'UI:MENU', 20)
            wait(b'UI:FOCUS:M0', 5)
            log('Vuelta al menu principal')
            click_ui(400, 509)
            wait(b'UI:CLICK', 5)
            wait(b'UI:ELEGIR:APAGAR', 5)
            rc = p.wait(timeout=20)
            log(f'Fin QEMU {rc}')
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
        except Exception:
            try:
                command('screendump', filename=str(base / 'pantalla23-error.ppm'))
            except Exception:
                pass
            if serial.exists():
                (base / 'monitor23-serial-full.txt').write_bytes(serial.read_bytes())
            raise
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
        print('PRUEBA_23_OK: menu grafico, red con flechas/Enter y asistente interactivo', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
