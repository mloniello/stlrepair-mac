//! Tauri desktop shell — spawns Python FastAPI sidecar on startup.

use tauri::Manager;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            // Spawn Python API sidecar when bundled; dev uses scripts/run-backend.ps1.
            #[cfg(not(debug_assertions))]
            {
                use tauri_plugin_shell::ShellExt;
                let sidecar = app
                    .shell()
                    .sidecar("stl-repair-api")
                    .expect("failed to create sidecar");
                sidecar.spawn().expect("failed to spawn API sidecar");
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
