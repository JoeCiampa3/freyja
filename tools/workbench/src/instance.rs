//! One workbench per repo (workbench brief 1, T1; G-A2). The first shell for a repo holds an exclusive lock on a file in the shell's
//! local data directory (outside the repo) and listens on a loopback port it writes beside the lock. A second shell for the same repo
//! finds the lock taken, asks the first to come to the front through that port, and exits without starting a server. A shell for another
//! repo (another worktree) uses another lock and opens its own window. Standard library only (`File::try_lock`).

use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::thread;
use std::time::{Duration, Instant};

/// Tauri's identifier (tauri.conf.json); the shell's local data directory is named after it, as Tauri names its own.
pub const IDENTIFIER: &str = "local.freyja.workbench";
/// What a second shell sends the first.
pub const FOCUS: &[u8] = b"focus\n";

pub enum Instance {
    /// This shell is the repo's workbench: it keeps the lock for its life and answers focus requests on the listener.
    Primary { lock: File, listener: TcpListener },
    /// Another shell is the repo's workbench.
    Secondary,
}

/// The shell's local data directory: `%LOCALAPPDATA%\local.freyja.workbench` (elsewhere `~/.local/share/...`).
pub fn data_dir() -> PathBuf {
    let base = std::env::var_os("LOCALAPPDATA")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".local").join("share")))
        .unwrap_or_else(std::env::temp_dir);
    base.join(IDENTIFIER)
}

/// A stable name for a repo root: 16 hex digits of a 64-bit FNV-1a hash of its full path, case-folded with one kind of separator and
/// no trailing separator (Windows paths are case-insensitive). FNV, not std's hasher, so the name stays the same across Rust versions.
pub fn key(root: &Path) -> String {
    let text = root.to_string_lossy().to_lowercase().replace('/', "\\");
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in text.trim_end_matches('\\').bytes() {
        h ^= u64::from(b);
        h = h.wrapping_mul(0x0000_0100_0000_01b3);
    }
    format!("{h:016x}")
}

pub fn acquire(dir: &Path, key: &str) -> io::Result<Instance> {
    let lock = lock_file(dir, key)?;
    match lock.try_lock() {
        Ok(()) => {
            let listener = TcpListener::bind(("127.0.0.1", 0))?;
            fs::write(port_file(dir, key), listener.local_addr()?.port().to_string())?;
            Ok(Instance::Primary { lock, listener })
        }
        Err(fs::TryLockError::WouldBlock) => Ok(Instance::Secondary),
        Err(fs::TryLockError::Error(e)) => Err(e),
    }
}

/// Ask the repo's workbench to come to the front. True when it was reached. It may have taken the lock a moment ago and not yet written
/// its port, so this tries for up to 3 s.
pub fn signal_focus(dir: &Path, key: &str) -> bool {
    let t = Instant::now();
    while t.elapsed() < Duration::from_secs(3) {
        let port = fs::read_to_string(port_file(dir, key)).ok().and_then(|s| s.trim().parse::<u16>().ok());
        if let Some(port) = port {
            if let Ok(mut s) = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], port)), Duration::from_millis(500)) {
                if s.write_all(FOCUS).is_ok() {
                    return true;
                }
            }
        }
        thread::sleep(Duration::from_millis(100));
    }
    false
}

/// Answer focus requests for the life of the process: each connection that sends FOCUS calls `on_focus`; anything else is ignored.
pub fn serve_focus(listener: TcpListener, on_focus: impl Fn() + Send + 'static) {
    thread::spawn(move || {
        for mut s in listener.incoming().flatten() {
            let _ = s.set_read_timeout(Some(Duration::from_secs(2)));
            let mut buf = [0u8; 16];
            let mut n = 0;
            while n < FOCUS.len() {
                match s.read(&mut buf[n..]) {
                    Ok(0) | Err(_) => break,
                    Ok(k) => n += k,
                }
            }
            if buf[..n].starts_with(FOCUS) {
                on_focus();
            }
        }
    });
}

fn port_file(dir: &Path, key: &str) -> PathBuf {
    dir.join(format!("instance-{key}.port"))
}

fn lock_file(dir: &Path, key: &str) -> io::Result<File> {
    fs::create_dir_all(dir)?;
    OpenOptions::new().create(true).truncate(false).write(true).open(dir.join(format!("instance-{key}.lock")))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::sync::Arc;
    use std::time::{Duration, Instant};

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("freyja-workbench-test-{}-{}", name, std::process::id()));
        let _ = fs::remove_dir_all(&d);
        d
    }

    #[test]
    fn the_key_names_the_repo_and_ignores_case() {
        let a = key(Path::new(r"C:\Users\joe\freyja"));
        assert_eq!(a.len(), 16);
        assert!(a.chars().all(|c| c.is_ascii_hexdigit()));
        assert_eq!(a, key(Path::new(r"c:\users\JOE\freyja")));
        assert_ne!(a, key(Path::new(r"C:\Users\joe\freyja-worktree")));
    }

    #[test]
    fn a_second_shell_for_the_same_repo_is_secondary_and_reaches_the_first() {
        let dir = scratch("instance");
        let first = acquire(&dir, "k1").unwrap();
        let Instance::Primary { lock, listener } = first else { panic!("the first shell holds the lock") };
        assert!(matches!(acquire(&dir, "k1").unwrap(), Instance::Secondary));
        assert!(matches!(acquire(&dir, "k2").unwrap(), Instance::Primary { .. }), "another repo gets its own window");
        let seen = Arc::new(AtomicUsize::new(0));
        let s = seen.clone();
        serve_focus(listener, move || {
            s.fetch_add(1, Ordering::SeqCst);
        });
        assert!(signal_focus(&dir, "k1"));
        let t = Instant::now();
        while seen.load(Ordering::SeqCst) == 0 && t.elapsed() < Duration::from_secs(5) {
            std::thread::sleep(Duration::from_millis(20));
        }
        assert_eq!(seen.load(Ordering::SeqCst), 1);
        drop(lock);
        assert!(matches!(acquire(&dir, "k1").unwrap(), Instance::Primary { .. }), "the lock is free once the first shell is gone");
        let _ = fs::remove_dir_all(&dir);
    }
}
