use super::{connected, read, run};
use std::fs;
fn temperatura(s: &str) -> Option<f64> {
    let n = s.parse::<i32>().ok()?;
    (-40000..=150000).contains(&n).then_some(n as f64 / 1000.)
}
pub fn mostrar() {
    for dir in ["power_supply", "hwmon", "rfkill"] {
        let Ok(entries) = fs::read_dir(format!("/sys/class/{dir}")) else {
            continue;
        };
        for item in entries.flatten() {
            let get = |s: &str| read(&format!("{}/{s}", item.path().display()));
            match dir {
                "power_supply" => match get("type").as_str() {
                    "Battery" => println!("Bateria {}% {}", get("capacity"), get("status")),
                    "Mains" => println!("Cargador conectado: {}", get("online")),
                    _ => {}
                },
                "hwmon" => {
                    let name = get("name");
                    if matches!(name.as_str(), "k10temp" | "amdgpu" | "acpitz" | "nvme") {
                        if let Some(t) = temperatura(&get("temp1_input")) {
                            println!("{name} {t:.1} C");
                        }
                    }
                }
                _ => println!(
                    "{} bloqueo software={} fisico={}",
                    get("type"),
                    get("soft"),
                    get("hard")
                ),
            }
        }
    }
    let paired = run(&["bluetoothctl", "devices", "Paired"]);
    let active = run(&["bluetoothctl", "devices", "Connected"]);
    if let (Some(p), Some(a)) = (paired, active) {
        for name in [
            "MX Keys",
            "MX Master 4",
            "WH-CH720N",
            "REDMI Buds 8 Pro",
            "LG RNC7",
        ] {
            println!(
                "{name}: {}",
                if connected(&a, name) {
                    "conectado"
                } else if connected(&p, name) {
                    "vinculado sin conexion"
                } else {
                    "sin vinculo detectado"
                }
            );
        }
    } else {
        println!("BlueZ sin respuesta o sin controlador");
    }
}
#[test]
fn sensor() {
    assert_eq!(temperatura("72125"), Some(72.125));
    assert_eq!(temperatura(""), None);
    assert_eq!(temperatura("999999"), None);
}
