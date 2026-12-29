"""Ensayo aislado de MacBoot. Solo imágenes híbridas GPT/UEFI."""
import json, argparse, pathlib, shutil, subprocess, tempfile, time, re, sys

def run(iso, cpu, capture, motor=None, nested=False, volume=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        serial = root / 'serial'
        variables = root / 'vars.fd'
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', variables)
        args = ['qemu-system-x86_64','-machine','q35,sata=off','-accel','kvm',
                '-smbios','type=1,serial=MBTEST080','-cpu','host','-smp',str(cpu),'-m','3072','-no-reboot',
                '-drive','if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                '-drive',f'if=pflash,format=raw,file={variables}',
                '-drive',f'if=none,id=live,format=raw,readonly=on,file={iso}',
                '-device','virtio-blk-pci,drive=live,bootindex=1',
                '-net','none','-display','none','-qmp','stdio','-serial',f'file:{serial}']
        if volume:
            args.extend(["-drive",f"file={volume},if=none,id=lab,format=raw","-device","virtio-blk-pci,drive=lab,serial=MBVOL070"])
        if motor:
            args[0] = str(motor / "bin/qemu-system-x86_64")
            args.extend(["-L",str(motor / "bios")])
        p = subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,text=True)
        def send(key):
            if key.startswith("sendkey "):
                cmd={"execute":"send-key","arguments":{"keys":[{"type":"qcode","data":key.split()[1]}]}}
            elif key.startswith("screendump "):
                cmd={"execute":"screendump","arguments":{"filename":key.split(" ",1)[1]}}
            else:
                cmd={"execute":"qmp_capabilities"}
            p.stdin.write(json.dumps(cmd)+'\n')
            p.stdin.flush()
        def wait_for(marker, seconds):
            end = time.monotonic()+seconds
            while time.monotonic()<end:
                if p.poll() is not None:
                    raise RuntimeError(f'QEMU terminó antes de {marker}, código {p.returncode}')
                if serial.exists() and marker in serial.read_bytes():
                    return
                time.sleep(.25)
            raise RuntimeError(f'Tiempo agotado esperando {marker}')
        try:
            send('init')
            wait_for(b'MACBOOT_LIVE_READY',100)
            send('sendkey 7')
            time.sleep(.4)
            send('sendkey ret')
            wait_for(b'SIM_FIN',65)
            print(serial.read_bytes().split(b'MACBOOT_LIVE_READY')[-1].decode(errors='replace'),flush=True)
            send("sendkey 8")
            time.sleep(.4)
            send("sendkey ret")
            wait_for(b"GRAFICOS_OK",20)
            print("Vulkan software y Cage OK",flush=True)
            if nested:
                send("sendkey 0")
                time.sleep(.4)
                send("sendkey ret")
                wait_for(b"KVM_",85)
                log=serial.read_bytes()
                print(log.split(b"GRAFICOS_OK")[-1].decode(errors="replace")[:2200],flush=True)
                if b"KVM_OK" not in log: raise RuntimeError("Fallo de KVM anidado")
                if volume and ((b"ESCRITURA_OK" in log) == (b"LECTURA_OK" in log)):
                    raise RuntimeError("No se detectó una fase exclusiva de persistencia")
            if capture:
                send(f'screendump {root}/imagen.ppm')
                time.sleep(1)
                shutil.copyfile(root/'imagen.ppm',capture)
            send('sendkey 4')
            time.sleep(.4)
            send('sendkey ret')
            rc = p.wait(timeout=15)
            if rc:
                raise RuntimeError(f'Salida QEMU {rc}')
            lines = serial.read_text(errors='replace').splitlines()
            for name in ['BlueZ','WiFi','PipeWire','WirePlumber','WiFiSim','AudioSim','RedSim','RadioSim','ApagarSim','EncenderSim','EstadoSim']:
                if not any(line.endswith(name+' OK') for line in lines):
                    raise RuntimeError('Fallo de '+name)
            return serial.read_bytes()
        finally:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
            p.stdin.close()

def journal(start):
    time.sleep(.5)
    log = subprocess.check_output(['journalctl','-k','--since',f'@{start}',
        '--no-pager','-q','-o','cat'],text=True)
    if re.search(r'qemu.*(?:segfault|trap|general protection|killed process)|killed process.*qemu',log,re.I):
        raise RuntimeError('El kernel registró un fallo de QEMU')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso',type=pathlib.Path)
    parser.add_argument('capture',nargs='?')
    parser.add_argument('--cpu',type=int,choices=[1,2],default=1)
    parser.add_argument('--ciclos',type=int,choices=range(1,11),default=1)
    parser.add_argument("--motor", type=pathlib.Path)
    parser.add_argument("--anidada", action="store_true")
    a = parser.parse_args()
    iso = a.iso.resolve()
    if not iso.is_file() or ',' in str(iso):
        parser.error('Se requiere una imagen regular con ruta sin comas')
    for i in range(a.ciclos):
        start = int(time.time())
        print(time.strftime('%H:%M:%S'),f'VirtIO, {a.cpu} vCPU, ciclo {i+1}',flush=True)
        try:
            run(iso,a.cpu,a.capture,a.motor,a.anidada)
        finally:
            journal(start)
        print('OK UEFI, servicios, simulación, apagado y registro del kernel',flush=True)

if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f'ERROR: {exc}')
