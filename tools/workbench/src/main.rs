//! The Freyja workbench's desktop shell (docs/briefs/architecture/workbench-brief1.md). Decision 2: the shell is thin. It opens one
//! window, starts `fy ui` and ends the server's whole process tree when the window closes (server.rs, job.rs), keeps one window per repo
//! (instance.rs) and the window's size and place outside the repo (winstate.rs), and hosts the Claude tab's terminal (claude.rs). All the
//! app's logic stays in tools/ui.
//!
//!     freyja-workbench [--root DIR] [--port N]
//!
//! `fy workbench` passes --root; without it the shell walks up from its own location to the repo. --port gives the server a fixed port
//! (default 0: a free one).
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod claude;
mod instance;
mod job;
mod server;
mod winstate;

use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU16, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::thread;
use std::time::{Duration, Instant};

use tauri::webview::{NewWindowResponse, PageLoadEvent};
use tauri::{AppHandle, Manager, PhysicalPosition, PhysicalSize, RunEvent, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder, WindowEvent};

const WINDOW: &str = "main";
/// How long the splash waits for `fy ui`'s address before it shows the server's output as an error. G-A1 asks for the front door within
/// 10 s; this is only the point at which the shell gives up waiting.
const START_TIMEOUT: Duration = Duration::from_secs(90);
/// How long the server thread waits for the splash page to load before it writes to it anyway.
const SPLASH_WAIT: Duration = Duration::from_secs(10);

static STARTED: OnceLock<Instant> = OnceLock::new();

struct Args {
    root: Option<PathBuf>,
    port: u16,
    error: Option<String>,
}

fn parse_args(mut args: impl Iterator<Item = String>) -> Args {
    let mut out = Args { root: None, port: 0, error: None };
    while let Some(a) = args.next() {
        match (a.as_str(), args.next()) {
            ("--root", Some(v)) => out.root = Some(PathBuf::from(v)),
            ("--port", Some(v)) => match v.parse::<u16>() {
                Ok(p) => out.port = p,
                Err(_) => out.error = Some(format!("--port takes a port number from 0 to 65535, not {v:?}")),
            },
            (other, _) => out.error = Some(format!("unknown argument {other:?}; the shell takes --root DIR and --port N")),
        }
    }
    out
}

/// What the shell shares between the window's events, the server thread and the exit.
struct Shell {
    server: Mutex<Option<server::Server>>,
    window: Mutex<winstate::WindowState>,
    state_file: PathBuf,
    port: Arc<AtomicU16>,
    log_file: PathBuf,
}

fn main() {
    STARTED.get_or_init(Instant::now);
    let args = parse_args(std::env::args().skip(1));
    let root = args.root.clone().or_else(|| std::env::current_exe().ok().and_then(|e| server::find_root(&e)));
    let data = instance::data_dir();
    let mut problem = args.error.clone();
    let mut listener = None;
    let mut lock = None;
    match (&problem, &root) {
        (None, Some(r)) => match instance::acquire(&data, &instance::key(r)) {
            Ok(instance::Instance::Secondary) => {
                instance::signal_focus(&data, &instance::key(r)); // this repo's workbench is open: bring it to the front, start nothing
                return;
            }
            Ok(instance::Instance::Primary { lock: l, listener: s }) => {
                lock = Some(l);
                listener = Some(s);
            }
            Err(e) => problem = Some(format!("could not take the workbench's lock in {}: {e}", data.display())),
        },
        (None, None) => problem = Some("could not find the repo (no CONVENTIONS.md above the shell); start it with python tools/fy workbench".into()),
        _ => {}
    }
    let state_file = data.join("window.json");
    let log_file = data.join("last-start.log");
    let _ = fs::create_dir_all(&data);
    let _ = fs::write(&log_file, "");
    log(&log_file, &format!("shell started: root {}", root.as_deref().map(|p| p.display().to_string()).unwrap_or_else(|| "?".into())));
    let saved = winstate::load(&state_file);
    let port = Arc::new(AtomicU16::new(0));
    let splash_ready = Arc::new(AtomicBool::new(false));
    let shell = Shell { server: Mutex::new(None), window: Mutex::new(saved), state_file, port: port.clone(), log_file: log_file.clone() };

    let tab = claude::Tab::new(root.clone());
    let app = tauri::Builder::default()
        .manage(shell)
        .manage(tab)
        .invoke_handler(tauri::generate_handler![claude::claude_start, claude::claude_write, claude::claude_resize, claude::claude_stop])
        .setup(move |app| {
            let nav_port = port.clone();
            let ready = splash_ready.clone();
            let page_log = log_file.clone();
            let win = WebviewWindowBuilder::new(app, WINDOW, WebviewUrl::App("index.html".into()))
                .title("Freyja")
                .inner_size(1440.0, 900.0)
                .min_inner_size(640.0, 420.0)
                .visible(false)
                .on_navigation(move |url| allowed(url, nav_port.load(Ordering::SeqCst)))
                .on_new_window(|url, _| {
                    open_outside(&url);
                    NewWindowResponse::Deny
                })
                .on_page_load(move |_, p| {
                    if p.event() == PageLoadEvent::Finished {
                        if is_splash(p.url()) {
                            ready.store(true, Ordering::SeqCst);
                        } else {
                            log(&page_log, &format!("page loaded: {}", p.url()));
                        }
                    }
                })
                .build()?;
            restore(&win, saved);
            win.show()?;
            let _ = win.set_focus();
            if let Some(l) = listener {
                let w = win.clone();
                instance::serve_focus(l, move || bring_to_front(&w));
            }
            let handle = app.handle().clone();
            thread::spawn(move || run_server(handle, win, root, args.port, problem, splash_ready));
            Ok(())
        })
        .on_window_event(track)
        .build(tauri::generate_context!())
        .expect("the workbench shell could not build its window");
    app.run(move |app, event| {
        if let RunEvent::Exit = event {
            app.state::<claude::Tab>().stop(); // the session and what it started end with the window
            stop_server(app);
            drop(lock.take()); // the repo's lock goes with the window
        }
    });
}

/// Start `fy ui`, then show the front door, or the reason it did not start.
fn run_server(app: AppHandle, win: WebviewWindow, root: Option<PathBuf>, port: u16, problem: Option<String>, ready: Arc<AtomicBool>) {
    let t = Instant::now();
    while !ready.load(Ordering::SeqCst) && t.elapsed() < SPLASH_WAIT {
        thread::sleep(Duration::from_millis(20));
    }
    let shell = app.state::<Shell>();
    if let Some(p) = problem {
        return show(&win, "error", &p, &[]);
    }
    let root = root.expect("a root when there is no problem");
    let (srv, rx) = match server::Server::start(&root, port) {
        Ok(x) => x,
        Err(e) => return show(&win, "error", &format!("could not start fy ui ({}): {e}", server::server_argv(&root, port).0.display()), &[]),
    };
    let command = srv.command.clone();
    show(&win, "starting", &command, &[]);
    log(&shell.log_file, &format!("server started: {command}"));
    if let Ok(mut s) = shell.server.lock() {
        *s = Some(srv);
    }
    let outcome = rx.recv_timeout(START_TIMEOUT);
    if let Ok(server::Started::Port(p)) = outcome {
        shell.port.store(p, Ordering::SeqCst);
        log(&shell.log_file, &format!("server line: port {p}"));
        // the Claude tab's four commands, for this origin only, before the page loads from it
        match claude::capability(p).and_then(|c| app.add_capability(c).map_err(|e| e.to_string())) {
            Ok(()) => log(&shell.log_file, &format!("capability claude-tab: http://127.0.0.1:{p}")),
            Err(e) => log(&shell.log_file, &format!("capability claude-tab not added: {e}")),
        }
        match Url::parse(&format!("http://127.0.0.1:{p}/")) {
            Ok(url) => {
                let _ = win.navigate(url);
            }
            Err(e) => show(&win, "error", &format!("the server's address did not parse: {e}"), &[]),
        }
        return;
    }
    let output = shell.server.lock().ok().and_then(|s| s.as_ref().map(|s| s.output())).unwrap_or_default();
    let why = match outcome {
        Ok(_) => "fy ui stopped before it printed its address",
        Err(_) => "fy ui did not print its address within 90 s",
    };
    log(&shell.log_file, why);
    show(&win, "error", &format!("{why}. Command: {command}"), &output);
}

/// Write to the splash page (src/splash/splash.js). A string is passed as JSON, so nothing in it is read as script.
fn show(win: &WebviewWindow, state: &str, text: &str, lines: &[String]) {
    let js = format!(
        "window.FreyjaSplash && window.FreyjaSplash.show({}, {}, {})",
        serde_json::to_string(state).unwrap_or_default(),
        serde_json::to_string(text).unwrap_or_default(),
        serde_json::to_string(lines).unwrap_or_default()
    );
    let _ = win.eval(js);
}

fn stop_server(app: &AppHandle) {
    let shell = app.state::<Shell>();
    let srv = shell.server.lock().ok().and_then(|mut s| s.take());
    if let Some(srv) = srv {
        srv.stop();
        log(&shell.log_file, "server stopped with the window");
    }
}

/// The splash page (Tauri's own origin) and the server's own origin load in the window; anything else opens in the system's browser.
fn allowed(url: &Url, port: u16) -> bool {
    if is_splash(url) || url.scheme() == "about" {
        return true;
    }
    if url.scheme() == "http" && url.host_str() == Some("127.0.0.1") && port != 0 && url.port() == Some(port) {
        return true;
    }
    open_outside(url);
    false
}

fn is_splash(url: &Url) -> bool {
    url.scheme() == "tauri" || (matches!(url.scheme(), "http" | "https") && url.host_str() == Some("tauri.localhost"))
}

/// A web or mail link the app shows (a citation in a memo, say) opens in the system's browser, never in the workbench's window.
fn open_outside(url: &Url) {
    if !matches!(url.scheme(), "http" | "https" | "mailto") || (url.scheme() == "http" && url.host_str() == Some("127.0.0.1")) {
        return;
    }
    #[cfg(windows)]
    {
        let _ = std::process::Command::new("rundll32").args(["url.dll,FileProtocolHandler", url.as_str()]).spawn();
    }
}

fn bring_to_front(win: &WebviewWindow) {
    let _ = win.unminimize();
    let _ = win.show();
    let _ = win.set_focus();
}

fn restore(win: &WebviewWindow, saved: winstate::WindowState) {
    let monitors: Vec<winstate::Bounds> = win
        .available_monitors()
        .unwrap_or_default()
        .iter()
        .map(|m| {
            let a = m.work_area();
            winstate::Bounds { x: a.position.x, y: a.position.y, width: a.size.width, height: a.size.height }
        })
        .collect();
    match winstate::placeable(saved.bounds, &monitors) {
        Some(b) => {
            let _ = win.set_size(PhysicalSize::new(b.width, b.height));
            let _ = win.set_position(PhysicalPosition::new(b.x, b.y));
        }
        None => {
            let _ = win.center();
        }
    }
    if saved.maximized {
        let _ = win.maximize();
    }
}

/// Keep the last normal size and place as the window moves; write them when it closes.
fn track(window: &tauri::Window, event: &WindowEvent) {
    let shell = window.state::<Shell>();
    let normal = || -> Option<winstate::Bounds> {
        if window.is_maximized().unwrap_or(false) || window.is_minimized().unwrap_or(false) {
            return None;
        }
        let (p, s) = (window.outer_position().ok()?, window.inner_size().ok()?);
        Some(winstate::Bounds { x: p.x, y: p.y, width: s.width, height: s.height })
    };
    match event {
        WindowEvent::Moved(_) | WindowEvent::Resized(_) => {
            if let (Some(b), Ok(mut w)) = (normal(), shell.window.lock()) {
                w.bounds = Some(b);
            }
        }
        WindowEvent::CloseRequested { .. } => {
            if let Ok(mut w) = shell.window.lock() {
                w.maximized = window.is_maximized().unwrap_or(false);
                if let Some(b) = normal() {
                    w.bounds = Some(b);
                }
                let _ = winstate::save(&shell.state_file, &w);
            }
        }
        _ => {}
    }
}

/// One line of the last start's log (`last-start.log` in the shell's data directory, outside the repo): what happened and when, in ms
/// since the shell started. Joe reads it for G-A1's time; nothing else does.
fn log(path: &Path, what: &str) {
    let ms = STARTED.get().map(|t| t.elapsed().as_millis()).unwrap_or(0);
    if let Ok(mut f) = fs::OpenOptions::new().create(true).append(true).open(path) {
        let _ = writeln!(f, "{ms:>7} ms  {what}");
    }
}
