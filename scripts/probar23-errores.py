"""Ensaya escenarios negativos interactivos de la 0.22: descarga interrumpida y verificacion fallida."""
import json, pathlib, shutil, socket, subprocess, sys, tempfile, time

base = pathlib.Path(__file__).resolve().parents[2]
logf = base / 'monitor23-errores.log'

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
        dummy = tmp / 'dummy.raw'
        with dummy.open('wb') as f:
            f.truncate(65536)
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
                '-display', 'none', '-name', 'MacBoot 0.23 errores',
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
        def enviar_hasta(msg, marker, timeout=12):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                radio.sendall(msg)
                try:
                    wait(marker, 0.4)
                    return
                except RuntimeError:
                    pass
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}')
        def move_ui(ux, uy):
            fb_w, fb_h = 1280, 800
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
            command('input-send-event', events=[dict(type='btn', data=dict(down=False, button='left'))])
            time.sleep(0.25)
        try:
            command('qmp_capabilities')
            radio = socket.socket(socket.AF_UNIX)
            radio.connect(str(tmp / 'status'))
            wait(b'MACBOOT_LIVE_READY', 120)
            log('Sistema listo')
            wait(b'UI:MENU', 30)
            wait(b'UI:FOCUS:M0', 5)
            keys('ret')
            wait(b'UI:CLICK', 5)
            wait(b'UI:ELEGIR:INSTALAR', 5)
            wait(b'INST:RED', 30)
            keys('down', 'ret')
            wait(b'INST:ELEGIDO_2', 10)
            wait(b'INST:NAT_OK', 40)
            wait(b'UI:DESCARGA', 20)
            wait(b'UI:FOCUS:PRI', 5)
            log('Descarga en espera')
            enviar_hasta(b'ERROR\n', b'UI:DESCARGA_ERROR')
            log('Error de descarga mostrado')
            click_ui(648, 545)
            wait(b'UI:REINTENTAR', 10)
            wait(b'UI:DESCARGA', 10)
            log('Reintentar descarga con clic OK')
            enviar_hasta(b'ERROR\n', b'UI:DESCARGA_ERROR')
            click_ui(401, 545)
            wait(b'UI:VOLVER_RED', 10)
            wait(b'INST:RED', 20)
            log('Volver a la red desde error de descarga OK')
            command('blockdev-add', **{'driver': 'raw', 'node-name': 'apple', 'read-only': True,
                    'file': {'driver': 'file', 'filename': str(dummy), 'read-only': True}})
            command('device_add', driver='virtio-blk-pci', drive='apple', serial='MBAPPLE14', bus='slot1', id='paquete')
            keys('down', 'ret')
            wait(b'INST:ELEGIDO_2', 10)
            wait(b'INST:NAT_OK', 40)
            wait(b'UI:LISTO', 20)
            wait(b'UI:FOCUS:PRI', 5)
            log('Medio invalido detectado: pantalla Listo')
            key('ret')
            wait(b'UI:CLICK:PRI', 5)
            wait(b'UI:ERROR', 20)
            wait(b'UI:FOCUS:PRI', 5)
            log('Error de verificacion mostrado')
            click_ui(648, 545)
            wait(b'UI:ERROR', 20)
            log('Reintentar verificacion con clic OK')
            click_ui(401, 545)
            wait(b'UI:LISTO', 10)
            wait(b'UI:FOCUS:PRI', 5)
            log('Volver a Listo desde error OK')
            key('esc')
            wait(b'UI:VOLVER_RED', 10)
            wait(b'INST:RED', 20)
            key('4')
            rc = p.wait(timeout=20)
            log(f'Fin QEMU {rc}')
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
        except Exception:
            try:
                command('screendump', filename=str(base / 'pantalla23-errores.ppm'))
            except Exception:
                pass
            with open(base / 'monitor23-errores-serial.txt', 'w') as f:
                f.write((pending + b'\n').decode(errors='replace'))
            raise
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
            try: p.stdin.close()
            except OSError: pass
        print('PRUEBA_23_ERRORES_OK: descarga interrumpida y verificacion fallida con recuperacion', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
