//! The window's size and place, kept outside the repo (workbench brief 1, T1): `window.json` in the shell's local data directory, in
//! physical pixels. A saved place that no monitor shows any more (a screen unplugged) is dropped, and the window opens centred instead.

use std::fs;
use std::path::Path;

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq, Eq)]
pub struct Bounds {
    pub x: i32,
    pub y: i32,
    pub width: u32,
    pub height: u32,
}

#[derive(Serialize, Deserialize, Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct WindowState {
    /// The last size and place while neither maximised nor minimised.
    pub bounds: Option<Bounds>,
    pub maximized: bool,
}

/// The saved state, or the default when the file is missing or unreadable.
pub fn load(path: &Path) -> WindowState {
    fs::read_to_string(path).ok().and_then(|s| serde_json::from_str(&s).ok()).unwrap_or_default()
}

pub fn save(path: &Path, state: &WindowState) -> std::io::Result<()> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir)?;
    }
    fs::write(path, serde_json::to_string_pretty(state).map_err(std::io::Error::other)?)
}

/// The bounds to restore, if a monitor (its work area) shows the window's title bar: the point 16 px below the top edge's middle.
pub fn placeable(saved: Option<Bounds>, monitors: &[Bounds]) -> Option<Bounds> {
    let b = saved?;
    let (px, py) = (i64::from(b.x) + i64::from(b.width) / 2, i64::from(b.y) + 16);
    let shows = |m: &Bounds| {
        px >= i64::from(m.x) && px < i64::from(m.x) + i64::from(m.width) && py >= i64::from(m.y) && py < i64::from(m.y) + i64::from(m.height)
    };
    monitors.iter().any(shows).then_some(b)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("freyja-workbench-test-{}-{}", name, std::process::id()));
        let _ = fs::remove_dir_all(&d);
        fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn the_state_round_trips_and_a_bad_file_gives_the_default() {
        let d = scratch("winstate");
        let p = d.join("window.json");
        assert_eq!(load(&p), WindowState::default());
        let s = WindowState { bounds: Some(Bounds { x: -1910, y: 40, width: 1800, height: 1000 }), maximized: true };
        save(&p, &s).unwrap();
        assert_eq!(load(&p), s);
        fs::write(&p, "{not json").unwrap();
        assert_eq!(load(&p), WindowState::default());
        let _ = fs::remove_dir_all(&d);
    }

    #[test]
    fn a_place_no_monitor_shows_is_dropped() {
        let screens = [Bounds { x: 0, y: 0, width: 3840, height: 2100 }, Bounds { x: -1920, y: 0, width: 1920, height: 1040 }];
        let on_left = Bounds { x: -1900, y: 20, width: 1600, height: 900 };
        assert_eq!(placeable(Some(on_left), &screens), Some(on_left));
        assert_eq!(placeable(Some(on_left), &screens[..1]), None, "the left screen was unplugged");
        assert_eq!(placeable(Some(Bounds { x: 100, y: -500, width: 800, height: 600 }), &screens), None, "title bar above every screen");
        assert_eq!(placeable(None, &screens), None);
    }
}
