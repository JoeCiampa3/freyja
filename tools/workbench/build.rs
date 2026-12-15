// The app manifest names the Claude tab's four commands (workbench brief 1, T5), so Tauri generates their allow- permissions and checks every
// call to them against a capability, from any origin. The only capability is claude-tab-capability.json, added at launch for fy ui's origin.
fn main() {
    let manifest = tauri_build::AppManifest::new().commands(&["claude_start", "claude_write", "claude_resize", "claude_stop"]);
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(manifest)).expect("the shell's build script failed");
}
