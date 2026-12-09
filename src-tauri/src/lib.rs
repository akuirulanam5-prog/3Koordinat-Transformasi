use serde::Serialize;
use std::fs;
use std::path::PathBuf;

#[derive(Serialize)]
pub struct RuntimeInfo {
    pub app_name: String,
    pub version: String,
    pub platform: String,
    pub offline_ready: bool,
}

#[tauri::command]
fn get_runtime_info() -> RuntimeInfo {
    RuntimeInfo {
        app_name: "Koordinat Bola Langit".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        platform: std::env::consts::OS.to_string(),
        offline_ready: true,
    }
}

#[tauri::command]
fn write_text_export(path: String, content: String) -> Result<usize, String> {
    let target = PathBuf::from(&path);
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Gagal membuat direktori: {e}"))?;
    }
    fs::write(&target, content.as_bytes()).map_err(|e| format!("Gagal menyimpan berkas: {e}"))?;
    Ok(content.len())
}

#[tauri::command]
fn write_binary_export(path: String, data: Vec<u8>) -> Result<usize, String> {
    let target = PathBuf::from(&path);
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Gagal membuat direktori: {e}"))?;
    }
    let len = data.len();
    fs::write(&target, &data).map_err(|e| format!("Gagal menyimpan berkas biner: {e}"))?;
    Ok(len)
}

#[tauri::command]
fn read_project_file(path: String) -> Result<String, String> {
    fs::read_to_string(&path).map_err(|e| format!("Gagal membaca proyek: {e}"))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .invoke_handler(tauri::generate_handler![
            get_runtime_info,
            write_text_export,
            write_binary_export,
            read_project_file
        ])
        .run(tauri::generate_context!())
        .expect("error while running Koordinat Bola Langit desktop application");
}
