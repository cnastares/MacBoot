mod portatil;
use std::{
    fs,
    path::Path,
    process::{Command, ExitCode},
};
fn read(p: &str) -> String {
    fs::read_to_string(p).unwrap_or_default().trim().to_owned()
}
fn run(args: &[&str]) -> Option<String> {
    let o = Command::new("timeout").arg("5").args(args).output().ok()?;
    o.status
        .success()
        .then(|| String::from_utf8_lossy(&o.stdout).into_owned())
}
fn kernel(s: &str) -> bool {
    let mut parts = s.split('.').take(2).map(|x| x.parse::<u32>());
    matches!((parts.next(),parts.next()),(Some(Ok(a)),Some(Ok(b))) if (a,b)>=(7,2) && !s.contains("-rc"))
}
fn plan(total: u64, avail: u64, n: usize) -> Option<(u64, usize)> {
    let ram = (total.min(avail) / 1048576).saturating_sub(4).min(10);
    let cpu = n.saturating_sub(2).min(8) & !1;
    (ram >= 5 && cpu >= 2).then_some((ram, cpu))
}
fn device(bus: &str, v: &str, d: &str, driver: &str) -> bool {
    let (a, b) = if bus == "pci" {
        ("vendor", "device")
    } else {
        ("idVendor", "idProduct")
    };
    let Ok(entries) = fs::read_dir(format!("/sys/bus/{bus}/devices")) else {
        return false;
    };
    entries.flatten().any(|e| {
        let p = e.path();
        let s = p.display();
        if read(&format!("{s}/{a}")) != v || read(&format!("{s}/{b}")) != d {
            return false;
        }
        let has =
            |path: &Path| fs::read_link(path.join("driver")).is_ok_and(|t| t.ends_with(driver));
        has(&p)
            || fs::read_dir(p)
                .into_iter()
                .flatten()
                .flatten()
                .any(|x| x.file_name().to_string_lossy().contains(':') && has(&x.path()))
    })
}
fn check(label: &str, ok: bool) -> bool {
    println!("[{}] {label}", if ok { "OK" } else { "REVISAR" });
    ok
}
fn connected(list: &str, name: &str) -> bool {
    list.lines()
        .any(|l| l.starts_with("Device ") && l.splitn(3, ' ').nth(2) == Some(name))
}
fn lab(mib: u64, threads: usize) -> Option<(u64, usize)> {
    let ram = (mib.saturating_sub(1024) / 128 * 128).min(1024);
    (ram >= 512 && threads > 0).then_some((ram, threads.saturating_sub(1).clamp(1, 2)))
}
#[test]
fn limites_lab() {
    assert_eq!(lab(1535, 2), None);
    assert_eq!(lab(1536, 1), Some((512, 1)));
    assert_eq!(lab(4096, 12), Some((1024, 2)));
}
fn main() -> ExitCode {
    if std::env::args().skip(1).collect::<Vec<_>>() == ["portatil"] {
        portatil::mostrar();
        return ExitCode::SUCCESS;
    }
    if std::env::args().skip(1).collect::<Vec<_>>() == ["lab"] {
        let m = read("/proc/meminfo")
            .lines()
            .find_map(|l| {
                l.strip_prefix("MemAvailable:")?
                    .split_whitespace()
                    .next()?
                    .parse::<u64>()
                    .ok()
            })
            .unwrap_or(0);
        if let Some((r, c)) = lab(
            m / 1024,
            std::thread::available_parallelism().map_or(0, usize::from),
        ) {
            println!("{r} {c}");
            return ExitCode::SUCCESS;
        }
        eprintln!("Recursos insuficientes");
        return ExitCode::from(2);
    }
    if std::env::args().skip(1).collect::<Vec<_>>() != ["doctor"] {
        eprintln!("Uso: macboot doctor");
        return ExitCode::from(64);
    }
    println!("MacBoot 0.11 · Diagnóstico local de solo lectura");
    let k = read("/proc/sys/kernel/osrelease");
    let mut ok = check(&format!("Kernel {k} (mínimo estable 7.2)"), kernel(&k));
    let m = read("/proc/meminfo");
    let value = |key: &str| {
        m.lines()
            .find_map(|l| {
                l.strip_prefix(key)?
                    .split_whitespace()
                    .next()?
                    .parse::<u64>()
                    .ok()
            })
            .unwrap_or(0)
    };
    let (t, a) = (value("MemTotal:"), value("MemAvailable:"));
    let n = std::thread::available_parallelism().map_or(0, usize::from);
    println!(
        "RAM total {:.2} GiB, disponible {:.2} GiB, paralelismo disponible {n}",
        t as f64 / 1048576.,
        a as f64 / 1048576.
    );
    if let Some((r, c)) = plan(t, a, n) {
        println!("Presupuesto provisional {r} GiB y {c} vCPU")
    } else {
        ok = false;
        println!("[REVISAR] Sin margen suficiente ahora. Repetir desde el medio mínimo.")
    }
    for p in ["/dev/kvm", "/dev/udmabuf"] {
        ok &= check(
            &format!("Permisos de lectura y escritura en {p}"),
            fs::OpenOptions::new()
                .read(true)
                .write(true)
                .open(p)
                .is_ok(),
        );
    }
    ok &= check(
        "Wi-Fi MT7921 con mt7921e",
        device("pci", "0x14c3", "0x7961", "mt7921e"),
    );
    ok &= check(
        "Bluetooth interno 13d3:3567 con btusb",
        device("usb", "13d3", "3567", "btusb"),
    );
    if Path::new("/etc/macboot-live").exists() {
        ok &= check(
            "Interfaz Bluetooth hci0",
            Path::new("/sys/class/bluetooth/hci0").exists(),
        );
        ok &= check(
            "Interfaz Wi-Fi",
            run(&["iw", "dev"]).is_some_and(|s| s.contains("Interface ")),
        );
        println!("Live sin emparejamiento. Sin credenciales persistentes.");
        return if ok {
            ExitCode::SUCCESS
        } else {
            ExitCode::from(2)
        };
    }
    for service in ["bluetooth", "NetworkManager", "pipewire", "wireplumber"] {
        let mut args = vec!["systemctl"];
        if matches!(service, "pipewire" | "wireplumber") {
            args.push("--user")
        }
        args.extend(["is-active", service]);
        ok &= check(service, run(&args).is_some());
    }
    let data = run(&["bluetoothctl", "devices", "Connected"]);
    ok &= check("Consulta de BlueZ", data.is_some());
    if let Some(s) = data {
        for name in [
            "MX Keys",
            "MX Master 4",
            "WH-CH720N",
            "REDMI Buds 8 Pro",
            "LG RNC7",
        ] {
            println!(
                "{} · {name}",
                if connected(&s, name) {
                    "Conectado"
                } else {
                    "Sin conexión detectada"
                }
            )
        }
    }
    println!(
        "Pendientes de prueba funcional: KVM, Vulkan, audio, entrada y reconexión. Este informe no autoriza el arranque."
    );
    if ok {
        ExitCode::SUCCESS
    } else {
        ExitCode::from(2)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    const G: u64 = 1048576;
    #[test]
    fn kernels() {
        for s in ["7.0.0-56", "7.1.99", "7.2.0-rc1", ""] {
            assert!(!kernel(s))
        }
        assert!(kernel("7.2.0-arch1"));
        assert!(kernel("8.0.0"))
    }
    #[test]
    fn laptop() {
        assert_eq!(plan(14 * G, 14 * G, 12), Some((10, 8)));
        assert_eq!(plan(14 * G, 8 * G, 12), None)
    }
    #[test]
    fn limites() {
        assert_eq!(plan(9 * G, 9 * G, 5), Some((5, 2)));
        assert_eq!(plan(64 * G, 60 * G, 1), None);
        assert_eq!(plan(0, 0, 0), None)
    }
    #[test]
    fn perifericos() {
        let s = "Device XX MX Keys Mini\nDevice YY MX Master 4";
        assert!(!connected(s, "MX Keys"));
        assert!(connected(s, "MX Master 4"))
    }
}
