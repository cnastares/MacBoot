"""Ensaya la opcion 3 (Wi-Fi virtual) de la 0.21 en QEMU aislado."""
import json, pathlib, shutil, subprocess, sys, tempfile, time

base = pathlib.Path(__file__).resolve().parents[2]
logf = base / 'monitor23-wifi.log'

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
                '-drive', 'if=none,id=live,format=raw,readonly=on,file=MacBoot-0.23.iso',
                '-device', 'virtio-blk-pci,drive=live,bootindex=1',
                '-smbios', 'type=1,serial=MBTEST080',
                '-nic', 'user,model=virtio-net-pci,restrict=on',
                '-display', 'none', '-name', 'MacBoot 0.23 wifi',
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
        def keys(*names, wait=0.45):
            for k in names:
                command('send-key', keys=[dict(type='qcode', data=k)])
                time.sleep(wait)
        def key(k, pausa=0.3):
            command('send-key', keys=[dict(type='qcode', data=k)])
            time.sleep(pausa)
        def texto(s, wait=0.06):
            for ch in s:
                if ch.isupper():
                    command('send-key', keys=[dict(type='qcode', data='shift'), dict(type='qcode', data=ch.lower())])
                elif ch.isdigit() or ch.islower():
                    command('send-key', keys=[dict(type='qcode', data=ch)])
                elif ch == ' ':
                    command('send-key', keys=[dict(type='qcode', data='spc')])
                else:
                    raise ValueError(ch)
                time.sleep(wait)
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
                time.sleep(0.1)
            raise RuntimeError(f'Tiempo agotado esperando {marker!r}: {pending[-800:].decode(errors="replace")}')
        try:
            command('qmp_capabilities')
            wait(b'MACBOOT_LIVE_READY', 120)
            wait(b'UI:MENU', 30)
            wait(b'UI:FOCUS:M0', 5)
            keys('ret')
            wait(b'INST:RED', 30)
            key('3')
            wait(b'INST:ESPERA_RED', 90)
            log('Lista Wi-Fi virtual mostrada')
            keys('ret')
            wait(b'INST:ESPERA_CLAVE', 20)
            texto('PruebaLocal090')
            keys('ret')
            wait(b'INST:RED_OK', 45)
            log('Wi-Fi virtual conectado (INST:RED_OK)')
            keys('ret')  # continuar tras "Prueba completada"
            wait(b'INST:RED', 20)
            key('2')
            wait(b'INST:ELEGIDO_2', 10)
            wait(b'INST:NAT_OK', 40)
            wait(b'UI:DESCARGA', 20)
            wait(b'UI:FOCUS:PRI', 5)
            key('tab')
            wait(b'UI:FOCUS:SEC', 5)
            key('ret')
            wait(b'UI:APAGAR', 10)
            rc = p.wait(timeout=20)
            log(f'Fin QEMU {rc}')
            if rc != 0:
                raise RuntimeError(f'Salida QEMU {rc}')
        except Exception:
            with open(base / 'monitor23-wifi-error.log', 'a') as f:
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
        texto_log = serial.read_text(errors='replace')
        if 'INST:RED_OK' not in texto_log:
            raise RuntimeError('No se obtuvo RED_OK en Wi-Fi virtual')
        for malo in ['INST:ERROR_CLAVE', 'INST:PSK_INVALIDO', 'INST:CLAVE_INVALIDA', 'INST:ERROR_DHCP']:
            if malo in texto_log:
                raise RuntimeError(f'Fallo inesperado: {malo}')
        print('PRUEBA_23_WIFI_OK: Wi-Fi virtual WPA2 y DHCP correctos', flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(f'ERROR: {exc}')
