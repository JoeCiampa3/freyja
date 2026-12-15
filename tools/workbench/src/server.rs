//! `fy ui`, as the shell starts and stops it (workbench brief 1, T1): the repo's interpreter (the `.venv` one when it exists) runs
//! `tools/fy ui --port <N> --no-browser` in the repo root, inside a job object that ends the server and every process it starts when
//! the shell stops or dies. The port is read from the first line the server prints, in the form `tests/test_workbench.py` pins.

use std::collections::VecDeque;
use std::ffi::OsString;
use std::io::{BufRead, BufReader, Read};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Arc, Mutex};
use std::thread;

use crate::job::Job;

/// What `fy ui` prints first when it listens: this, the port, then a slash (tools/ui/server.py, `serve`). Pinned by G-A1's test.
pub const SERVER_LINE: &str = "freyja app: http://127.0.0.1:";
/// The marker file the repo root holds (tools/fy/cli.py walks up to it the same way).
pub const ROOT_MARKER: &str = "CONVENTIONS.md";
/// Lines of the server's output kept for an error message.
const LOG_LINES: usize = 60;

/// The port in a line the server prints, or None for any other line.
pub fn parse_port(line: &str) -> Option<u16> {
    let rest = line.strip_prefix(SERVER_LINE)?;
    let digits = rest.bytes().take_while(u8::is_ascii_digit).count();
    if digits == 0 || !rest[digits..].starts_with('/') {
        return None;
    }
    rest[..digits].parse::<u16>().ok().filter(|p| *p != 0)
}

/// The nearest directory at or above `start` that holds CONVENTIONS.md.
pub fn find_root(start: &Path) -> Option<PathBuf> {
    start.ancestors().find(|d| d.join(ROOT_MARKER).is_file()).map(Path::to_path_buf)
}

/// The repo's interpreter: `.venv`'s when it exists, else `python` from PATH (as tools/fy/fy.cmd chooses).
pub fn python_for(root: &Path) -> PathBuf {
    let venv = if cfg!(windows) { root.join(".venv").join("Scripts").join("python.exe") } else { root.join(".venv").join("bin").join("python") };
    if venv.is_file() {
        venv
    } else {
        PathBuf::from("python")
    }
}

/// The program and arguments that start `fy ui`: port 0 asks the server for a free port.
pub fn server_argv(root: &Path, port: u16) -> (PathBuf, Vec<OsString>) {
    let args = vec![root.join("tools").join("fy").into_os_string(), "ui".into(), "--port".into(), port.to_string().into(), "--no-browser".into()];
    (python_for(root), args)
}

/// What the start of the server came to.
#[derive(Debug, PartialEq, Eq)]
pub enum Started {
    Port(u16),
    Exited,
}

/// A running `fy ui`, its process tree held in a job object.
pub struct Server {
    child: Child,
    job: Job,
    log: Arc<Mutex<VecDeque<String>>>,
    pub command: String,
}

impl Server {
    /// Start the server; the receiver gets the port once the server prints it, or `Exited` if its output ends first.
    pub fn start(root: &Path, port: u16) -> std::io::Result<(Server, Receiver<Started>)> {
        let (python, args) = server_argv(root, port);
        let command = std::iter::once(python.to_string_lossy().into_owned())
            .chain(args.iter().map(|a| a.to_string_lossy().into_owned()))
            .collect::<Vec<_>>()
            .join(" ");
        let mut cmd = Command::new(&python);
        cmd.args(&args)
            .current_dir(root)
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .env("PYTHONUNBUFFERED", "1")
            .env("PYTHONIOENCODING", "utf-8");
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000; // the shell has no console, so a console child would open one of its own
            cmd.creation_flags(CREATE_NO_WINDOW);
        }
        let job = Job::new()?;
        let mut child = cmd.spawn()?;
        if let Err(e) = job.assign(&child) {
            let _ = child.kill();
            return Err(e);
        }
        let log = Arc::new(Mutex::new(VecDeque::new()));
        let (tx, rx) = mpsc::channel();
        let out = child.stdout.take().expect("stdout is piped");
        let err = child.stderr.take().expect("stderr is piped");
        let log_out = log.clone();
        thread::spawn(move || {
            let mut sent = false;
            for line in lines(out) {
                if !sent {
                    if let Some(p) = parse_port(&line) {
                        sent = tx.send(Started::Port(p)).is_ok();
                    }
                }
                keep(&log_out, line);
            }
            if !sent {
                let _ = tx.send(Started::Exited);
            }
        });
        let log_err = log.clone();
        thread::spawn(move || {
            for line in lines(err) {
                keep(&log_err, line);
            }
        });
        Ok((Server { child, job, log, command }, rx))
    }

    /// The last lines the server printed, for an error message.
    pub fn output(&self) -> Vec<String> {
        self.log.lock().map(|l| l.iter().cloned().collect()).unwrap_or_default()
    }

    /// End the server and every process it started; wait for the server itself.
    pub fn stop(mut self) {
        let _ = self.job.terminate();
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

fn lines(r: impl Read) -> impl Iterator<Item = String> {
    let mut r = BufReader::new(r);
    std::iter::from_fn(move || {
        let mut buf = Vec::new();
        match r.read_until(b'\n', &mut buf) {
            Ok(0) | Err(_) => None,
            Ok(_) => Some(String::from_utf8_lossy(&buf).trim_end_matches(['\r', '\n']).to_owned()),
        }
    })
}

fn keep(log: &Mutex<VecDeque<String>>, line: String) {
    if let Ok(mut l) = log.lock() {
        if l.len() == LOG_LINES {
            l.pop_front();
        }
        l.push_back(line);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("freyja-workbench-test-{}-{}", name, std::process::id()));
        let _ = fs::remove_dir_all(&d);
        fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn the_port_is_read_from_the_line_fy_ui_prints() {
        assert_eq!(parse_port("freyja app: http://127.0.0.1:54321/#/home   (Ctrl+C to stop)"), Some(54321));
        assert_eq!(parse_port("freyja app: http://127.0.0.1:8765/"), Some(8765));
    }

    #[test]
    fn no_other_line_gives_a_port() {
        for line in [
            "",
            "roadmap viewer: http://127.0.0.1:8765/",
            "freyja app: http://127.0.0.1:/",
            "freyja app: http://127.0.0.1:0/",
            "freyja app: http://127.0.0.1:99999/",
            "freyja app: http://127.0.0.1:8765",
            "freyja app: http://127.0.0.1:87x5/",
            " freyja app: http://127.0.0.1:8765/",
            "serve: cannot listen on 127.0.0.1:8765: in use. Try --port.",
        ] {
            assert_eq!(parse_port(line), None, "{line:?}");
        }
    }

    #[test]
    fn the_root_is_found_by_walking_up_to_conventions_md() {
        let d = scratch("root");
        fs::write(d.join(ROOT_MARKER), "x").unwrap();
        let deep = d.join("tools").join("workbench").join("target").join("release");
        fs::create_dir_all(&deep).unwrap();
        assert_eq!(find_root(&deep), Some(d.clone()));
        assert_eq!(find_root(&d), Some(d.clone()));
        let _ = fs::remove_dir_all(&d);
    }

    #[test]
    fn the_venv_interpreter_is_preferred_when_it_exists() {
        let d = scratch("venv");
        assert_eq!(python_for(&d), PathBuf::from("python"));
        let venv = if cfg!(windows) { d.join(".venv").join("Scripts").join("python.exe") } else { d.join(".venv").join("bin").join("python") };
        fs::create_dir_all(venv.parent().unwrap()).unwrap();
        fs::write(&venv, "x").unwrap();
        assert_eq!(python_for(&d), venv);
        let _ = fs::remove_dir_all(&d);
    }

    #[test]
    fn the_server_is_fy_ui_on_the_given_port_without_a_browser() {
        let d = scratch("argv");
        let (python, args) = server_argv(&d, 0);
        assert_eq!(python, PathBuf::from("python"));
        let args: Vec<String> = args.iter().map(|a| a.to_string_lossy().into_owned()).collect();
        assert_eq!(args, vec![d.join("tools").join("fy").to_string_lossy().into_owned(), "ui".into(), "--port".into(), "0".into(), "--no-browser".into()]);
        let (_, args) = server_argv(&d, 8800);
        assert_eq!(args[3].to_string_lossy(), "8800");
        let _ = fs::remove_dir_all(&d);
    }
}
