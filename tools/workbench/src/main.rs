//! The Freyja workbench's desktop shell (docs/briefs/architecture/workbench-brief1.md). T0 lays out the crate; T1 opens the window.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("the workbench shell failed to start");
}
