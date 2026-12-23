//! The Claude tab's terminal (workbench brief 1, decision 3 and T5).
//!
//! One read-only Claude Code session in a pseudo-terminal, run in the repo root. The page starts it with the terminal's size and an output
//! channel, and nothing else (`claude_start`): the program and its arguments are `claude-tab.json`, compiled in, and the program is found on
//! PATH, then at the file's fallback. The page reaches the four commands only from fy ui's own origin, through the shell's one capability,
//! added at launch with the port put into its URL (`claude-tab-capability.json`). Output reaches the page through the channel it passed:
//! Tauri hands a message whose JSON is under 8192 bytes to the page by eval, so every message is kept under that and no other permission
//! is needed (a larger one would go through Tauri's channel-fetch command). The session lives until the window closes or the page asks for
//! a new one; a page that loads again attaches to it and is sent the output so far.

use std::ffi::OsStr;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread;

use portable_pty::{native_pty_system, CommandBuilder, MasterPty, PtySize};
use serde::{Deserialize, Serialize};
use tauri::ipc::{Channel, RuntimeCapability};
use tauri::utils::acl::capability::CapabilityFile;
use tauri::State;

use crate::job::Job;

/// The four commands; build.rs names the same four in the app manifest (a test holds them together).
#[cfg_attr(not(test), allow(dead_code))]
pub const COMMANDS: [&str; 4] = ["claude_start", "claude_write", "claude_resize", "claude_stop"];
const CONFIG: &str = include_str!("../claude-tab.json");
const CAPABILITY: &str = include_str!("../claude-tab-capability.json");
/// What the tab says when neither PATH nor the fallback has the program (G-B2).
pub const INSTALL: &str = "Claude Code is not installed here: there is no claude.exe on PATH or at ~/.local/bin/claude.exe. Install it in \
PowerShell with  irm https://claude.ai/install.ps1 | iex  then run  claude  once in a terminal to sign in, and press New session.";
/// Output kept for a page that attaches again: the last 2 MiB.
const BACKLOG_MAX: usize = 2 << 20;
/// When the backlog is cut, it is cut after a line end if one is this close, so a replay starts at a line.
const BACKLOG_LINE: usize = 4096;
/// Tauri sends a channel message straight to the page by eval when its JSON is under this many bytes.
const DIRECT: usize = 8192;
/// Text per message before escaping; a piece whose JSON is still too long is halved until it fits.
const CHUNK: usize = 4096;
/// The most one claude_write takes (a large paste).
const WRITE_MAX: usize = 1 << 20;

/// `claude-tab.json`.
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Config {
    #[allow(dead_code)]
    about: String,
    pub program: String,
    pub args: Vec<String>,
    pub fallback: String,
}

pub fn config() -> Result<Config, String> {
    serde_json::from_str(CONFIG).map_err(|e| format!("claude-tab.json does not parse: {e}"))
}

/// The program: the first PATH directory that has it, then the fallback under the home directory; None when neither has it.
pub fn resolve(cfg: &Config, path: Option<&OsStr>, home: Option<&Path>) -> Option<PathBuf> {
    let name = if cfg!(windows) && Path::new(&cfg.program).extension().is_none() { format!("{}.exe", cfg.program) } else { cfg.program.clone() };
    if let Some(p) = path {
        if let Some(found) = std::env::split_paths(p).map(|d| d.join(&name)).find(|c| c.is_file()) {
            return Some(found);
        }
    }
    let c = home?.join(cfg.fallback.strip_prefix("~/")?);
    c.is_file().then_some(c)
}

pub fn home() -> Option<PathBuf> {
    std::env::var_os("USERPROFILE").or_else(|| std::env::var_os("HOME")).map(PathBuf::from)
}

/// The session's command: the program found and the configuration's arguments, in the repo root. Nothing in it comes from the page.
pub fn command(cfg: &Config, program: &Path, root: &Path) -> CommandBuilder {
    let mut c = CommandBuilder::new(program);
    c.args(&cfg.args);
    c.cwd(root);
    c
}

fn command_line(cmd: &CommandBuilder) -> String {
    cmd.get_argv().iter().map(|a| a.to_string_lossy()).collect::<Vec<_>>().join(" ")
}

/// The terminal's size, the one thing the page gives claude_start and claude_resize.
#[derive(Deserialize, Clone, Copy, Debug, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Size {
    pub cols: u16,
    pub rows: u16,
}

impl Size {
    fn pty(self) -> PtySize {
        PtySize { rows: self.rows.clamp(2, 1000), cols: self.cols.clamp(2, 1000), pixel_width: 0, pixel_height: 0 }
    }
}

/// A message on the output channel.
#[derive(Serialize, Clone, Debug, PartialEq)]
#[serde(tag = "kind", rename_all = "lowercase")]
pub enum Out {
    Data { text: String },
    Exit { code: Option<u32> },
}

/// What claude_start answers.
#[derive(Serialize, Debug, PartialEq)]
pub struct Started {
    /// started, attached (a session was running: the page was sent its output so far) or missing (no program: `install` says what to do)
    pub state: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub command: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub install: Option<&'static str>,
}

/// Where output goes: false when the page is gone, and the sink is dropped.
pub type Sink = Box<dyn Fn(&Out) -> bool + Send>;

struct Feed {
    /// Which session's output is shown; each start and stop moves it on, so an ended session's last output and exit are never shown.
    gen: u64,
    backlog: String,
    sink: Option<Sink>,
}

impl Feed {
    fn send(&mut self, out: &Out) {
        if let Some(s) = &self.sink {
            if !s(out) {
                self.sink = None;
            }
        }
    }

    fn send_text(&mut self, text: &str) {
        for piece in chunks(text) {
            self.send(&Out::Data { text: piece });
        }
    }

    fn keep(&mut self, text: &str) {
        self.backlog.push_str(text);
        if self.backlog.len() <= BACKLOG_MAX {
            return;
        }
        let mut cut = self.backlog.len() - BACKLOG_MAX;
        while !self.backlog.is_char_boundary(cut) {
            cut += 1;
        }
        let end = (cut + BACKLOG_LINE).min(self.backlog.len());
        if let Some(nl) = self.backlog[cut..end].find('\n') {
            cut += nl + 1;
        }
        self.backlog.drain(..cut);
    }
}

struct Live {
    gen: u64,
    master: Box<dyn MasterPty + Send>,
    writer: Box<dyn Write + Send>,
    job: Job,
    command: String,
}

/// The tab's one session, shared by the commands (Tauri state) and the threads that read its output and wait for its end.
pub struct Tab {
    root: Option<PathBuf>,
    live: Arc<Mutex<Option<Live>>>,
    feed: Arc<Mutex<Feed>>,
}

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

impl Tab {
    pub fn new(root: Option<PathBuf>) -> Tab {
        Tab { root, live: Arc::new(Mutex::new(None)), feed: Arc::new(Mutex::new(Feed { gen: 0, backlog: String::new(), sink: None })) }
    }

    /// Start the session, or attach to the running one.
    pub fn start(&self, size: Size, sink: Sink) -> Result<Started, String> {
        let mut live = lock(&self.live);
        if let Some(l) = live.as_ref() {
            let _ = l.master.resize(size.pty());
            let mut f = lock(&self.feed);
            f.sink = Some(sink);
            let so_far = f.backlog.clone();
            f.send_text(&so_far);
            return Ok(Started { state: "attached", command: Some(l.command.clone()), install: None });
        }
        let root = self.root.clone().ok_or("the shell does not know the repo's root")?;
        let cfg = config()?;
        let Some(program) = resolve(&cfg, std::env::var_os("PATH").as_deref(), home().as_deref()) else {
            return Ok(Started { state: "missing", command: None, install: Some(INSTALL) });
        };
        let line = self.spawn(&mut live, command(&cfg, &program, &root), size, sink)?;
        Ok(Started { state: "started", command: Some(line), install: None })
    }

    fn spawn(&self, live: &mut Option<Live>, cmd: CommandBuilder, size: Size, sink: Sink) -> Result<String, String> {
        let line = command_line(&cmd);
        let pty = native_pty_system().openpty(size.pty()).map_err(|e| format!("could not open a pseudo-terminal: {e}"))?;
        let mut child = pty.slave.spawn_command(cmd).map_err(|e| format!("could not start {line}: {e}"))?;
        drop(pty.slave);
        // the session and whatever it starts end with the job: on New session, when the window closes, or if the shell dies
        let job = Job::new().map_err(|e| format!("could not make a job object for the session: {e}"))?;
        #[cfg(windows)]
        if let Some(h) = child.as_raw_handle() {
            if let Err(e) = job.assign_handle(h) {
                let _ = child.kill();
                return Err(format!("could not put the session in its job object: {e}"));
            }
        }
        let reader = pty.master.try_clone_reader().map_err(|e| format!("could not read the pseudo-terminal: {e}"))?;
        let writer = pty.master.take_writer().map_err(|e| format!("could not write to the pseudo-terminal: {e}"))?;
        let gen = {
            let mut f = lock(&self.feed);
            f.gen += 1;
            f.backlog.clear();
            f.sink = Some(sink);
            f.gen
        };
        *live = Some(Live { gen, master: pty.master, writer, job, command: line.clone() });
        let feed = self.feed.clone();
        let pump = thread::spawn(move || pump(reader, feed, gen));
        let (live_c, feed_c) = (self.live.clone(), self.feed.clone());
        thread::spawn(move || {
            let code = child.wait().ok().map(|s| s.exit_code());
            let ended = {
                let mut l = lock(&live_c);
                if l.as_ref().map(|x| x.gen) == Some(gen) {
                    l.take()
                } else {
                    None // stopped, or replaced: stop() closed it
                }
            };
            if let Some(l) = ended {
                drop(l); // closes the pseudo-terminal, so the reader gets the last output and then its end
                let _ = pump.join();
                let mut f = lock(&feed_c);
                if f.gen == gen {
                    f.send(&Out::Exit { code });
                }
            }
        });
        Ok(line)
    }

    pub fn write(&self, data: &str) -> Result<(), String> {
        if data.len() > WRITE_MAX {
            return Err(format!("{} bytes at once is more than the tab sends to the session ({WRITE_MAX})", data.len()));
        }
        let mut live = lock(&self.live);
        let l = live.as_mut().ok_or("no session is running: press New session")?;
        l.writer.write_all(data.as_bytes()).and_then(|_| l.writer.flush()).map_err(|e| format!("the session did not take the input: {e}"))
    }

    pub fn resize(&self, size: Size) -> Result<(), String> {
        match lock(&self.live).as_ref() {
            Some(l) => l.master.resize(size.pty()).map_err(|e| format!("could not resize the pseudo-terminal: {e}")),
            None => Ok(()),
        }
    }

    /// End the session and everything it started. Its last output and its exit are not shown.
    pub fn stop(&self) {
        let l = lock(&self.live).take();
        {
            let mut f = lock(&self.feed);
            f.gen += 1;
            f.sink = None;
        }
        if let Some(l) = l {
            let _ = l.job.terminate();
            thread::spawn(move || drop(l)); // closing a pseudo-terminal can wait for its reader; never on the caller's thread
        }
    }
}

/// Read the session's output until the pseudo-terminal closes; show it while it is the shown session, drain it either way.
fn pump(mut r: Box<dyn Read + Send>, feed: Arc<Mutex<Feed>>, gen: u64) {
    let mut buf = vec![0u8; 16 * 1024];
    let mut pending = Vec::new();
    loop {
        match r.read(&mut buf) {
            Ok(0) | Err(_) => break,
            Ok(n) => {
                pending.extend_from_slice(&buf[..n]);
                let text = utf8_prefix(&mut pending);
                if text.is_empty() {
                    continue;
                }
                let mut f = lock(&feed);
                if f.gen == gen {
                    f.keep(&text);
                    f.send_text(&text);
                }
            }
        }
    }
}

/// The text at the front of `pending`, taken out of it: an invalid byte becomes U+FFFD, and a character cut off at the end waits for
/// the rest of it in the next read.
fn utf8_prefix(pending: &mut Vec<u8>) -> String {
    let mut out = String::new();
    let mut i = 0;
    while i < pending.len() {
        match std::str::from_utf8(&pending[i..]) {
            Ok(s) => {
                out.push_str(s);
                i = pending.len();
            }
            Err(e) => {
                let good = i + e.valid_up_to();
                out.push_str(std::str::from_utf8(&pending[i..good]).unwrap_or_default());
                match e.error_len() {
                    Some(n) => {
                        out.push('\u{FFFD}');
                        i = good + n;
                    }
                    None => {
                        i = good;
                        break;
                    }
                }
            }
        }
    }
    pending.drain(..i);
    out
}

fn json_len(text: &str) -> usize {
    serde_json::to_string(&Out::Data { text: text.to_string() }).map(|s| s.len()).unwrap_or(usize::MAX)
}

/// The text in pieces whose message JSON is under Tauri's direct size, cut at character boundaries.
fn chunks(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut rest = text;
    while !rest.is_empty() {
        let mut end = rest.len().min(CHUNK);
        while !rest.is_char_boundary(end) {
            end -= 1;
        }
        while json_len(&rest[..end]) >= DIRECT && end > 4 {
            end /= 2;
            while !rest.is_char_boundary(end) {
                end -= 1;
            }
        }
        if end == 0 {
            end = rest.chars().next().map(char::len_utf8).unwrap_or(rest.len());
        }
        out.push(rest[..end].to_string());
        rest = &rest[end..];
    }
    out
}

/// The shell's one capability: `claude-tab-capability.json` with fy ui's port in its URL.
pub struct Capability(CapabilityFile);

impl RuntimeCapability for Capability {
    fn build(self) -> CapabilityFile {
        self.0
    }
}

pub fn capability(port: u16) -> Result<Capability, String> {
    CAPABILITY
        .replace("{port}", &port.to_string())
        .parse::<CapabilityFile>()
        .map(Capability)
        .map_err(|e| format!("claude-tab-capability.json does not parse: {e}"))
}

// The four commands. Async, so they run off the window's thread. The page's arguments are the terminal's size, the output channel, and
// what is typed; the program and its arguments are not among them (a test reads claude_start's parameters from this file).

#[tauri::command]
pub async fn claude_start(tab: State<'_, Tab>, size: Size, output: Channel<Out>) -> Result<Started, String> {
    tab.start(size, Box::new(move |o: &Out| output.send(o.clone()).is_ok()))
}

#[tauri::command]
pub async fn claude_write(tab: State<'_, Tab>, data: String) -> Result<(), String> {
    tab.write(&data)
}

#[tauri::command]
pub async fn claude_resize(tab: State<'_, Tab>, size: Size) -> Result<(), String> {
    tab.resize(size)
}

#[tauri::command]
pub async fn claude_stop(tab: State<'_, Tab>) -> Result<(), String> {
    tab.stop();
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::mpsc;
    use std::time::{Duration, Instant};
    use tauri::utils::acl::capability::PermissionEntry;

    /// Decision 3, as the brief settles it.
    const DECISION_3: &str =
        "claude --restricted --tools Read,Grep,Glob --strict-mcp-config --append-system-prompt-file tools/workbench/claude-tab-prompt.md";

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("freyja-claude-tab-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn the_configuration_is_decision_3s_command() {
        let c = config().unwrap();
        let argv: Vec<&str> = std::iter::once(c.program.as_str()).chain(c.args.iter().map(String::as_str)).collect();
        assert_eq!(argv, DECISION_3.split(' ').collect::<Vec<_>>());
        assert_eq!(c.fallback, "~/.local/bin/claude.exe");
    }

    #[test]
    fn start_takes_no_program_or_argument_from_the_page() {
        // claude_start's parameters, read from this file: the tab's state (Tauri's, not the page's), the terminal's size, the output channel
        let src = include_str!("claude.rs");
        let needle = ["pub async fn ", "claude_start("].concat();
        assert_eq!(src.matches(&needle).count(), 1);
        let params = src.split(&needle).nth(1).unwrap().split(')').next().unwrap();
        assert_eq!(params, "tab: State<'_, Tab>, size: Size, output: Channel<Out>");
        // the size is two numbers and nothing more
        assert_eq!(serde_json::from_str::<Size>(r#"{"cols":120,"rows":40}"#).unwrap(), Size { cols: 120, rows: 40 });
        for extra in [r#""program":"cmd.exe""#, r#""args":["/c","del"]"#, r#""cwd":"C:/""#] {
            assert!(serde_json::from_str::<Size>(&format!(r#"{{"cols":120,"rows":40,{extra}}}"#)).is_err(), "{extra}");
        }
        // and the command is the configuration's, whatever program was found
        let cfg = config().unwrap();
        let cmd = command(&cfg, Path::new("C:/somewhere/claude.exe"), Path::new("C:/repo"));
        let argv: Vec<String> = cmd.get_argv().iter().map(|a| a.to_string_lossy().into_owned()).collect();
        assert_eq!(argv[0], "C:/somewhere/claude.exe");
        assert_eq!(argv[1..], cfg.args[..]);
        assert_eq!(cmd.get_cwd().map(|c| c.to_string_lossy().into_owned()), Some("C:/repo".to_string()));
    }

    #[test]
    fn the_capability_grants_exactly_the_servers_origin_and_the_four_commands() {
        let CapabilityFile::Capability(c) = capability(4321).unwrap().build() else { panic!("one capability") };
        assert_eq!(c.identifier, "claude-tab");
        assert_eq!(c.remote.as_ref().map(|r| r.urls.clone()), Some(vec!["http://127.0.0.1:4321".to_string()]));
        assert!(!c.local);
        assert_eq!(c.windows, ["main"]);
        assert!(c.webviews.is_empty() && c.platforms.is_none());
        let perms: Vec<&str> = c.permissions.iter().map(|p| p.identifier().get()).collect();
        let want: Vec<String> = COMMANDS.iter().map(|c| format!("allow-{}", c.replace('_', "-"))).collect();
        assert_eq!(perms, want);
        assert!(c.permissions.iter().all(|p| matches!(p, PermissionEntry::PermissionRef(_)))); // no scope added to any
        let build = include_str!("../build.rs");
        let named: Vec<&str> = build.split('"').filter(|s| s.starts_with("claude_")).collect();
        assert_eq!(named, COMMANDS);
    }

    #[test]
    fn the_program_is_found_on_path_then_at_the_fallback() {
        let d = scratch("resolve");
        let (a, b, home) = (d.join("a"), d.join("b"), d.join("home"));
        for x in [&a, &b, &home.join(".local").join("bin")] {
            std::fs::create_dir_all(x).unwrap();
        }
        let cfg = config().unwrap();
        let path = std::env::join_paths([&a, &b]).unwrap();
        assert_eq!(resolve(&cfg, Some(&path), Some(&home)), None);
        let fallback = home.join(".local").join("bin").join("claude.exe");
        std::fs::write(&fallback, b"").unwrap();
        assert_eq!(resolve(&cfg, Some(&path), Some(&home)), Some(home.join(".local/bin/claude.exe")));
        let exe = if cfg!(windows) { "claude.exe" } else { "claude" };
        std::fs::write(b.join(exe), b"").unwrap();
        assert_eq!(resolve(&cfg, Some(&path), Some(&home)), Some(b.join(exe)));
        assert_eq!(resolve(&cfg, None, None), None);
        assert!(INSTALL.contains("irm https://claude.ai/install.ps1 | iex") && INSTALL.contains("~/.local/bin"));
        let _ = std::fs::remove_dir_all(&d);
    }

    #[test]
    fn every_message_is_under_taurus_direct_size_and_the_text_is_whole() {
        let text = "\u{1b}[0m\u{1}".repeat(3000) + &"é€😀".repeat(2000) + "end";
        let parts = chunks(&text);
        assert_eq!(parts.concat(), text);
        assert!(parts.len() > 3 && parts.iter().all(|p| !p.is_empty() && json_len(p) < DIRECT), "{:?}", parts.iter().map(|p| json_len(p)).collect::<Vec<_>>());
        assert_eq!(chunks(""), Vec::<String>::new());
    }

    #[test]
    fn a_character_cut_between_reads_is_kept_whole() {
        let s = "aé€😀z";
        let bytes = s.as_bytes();
        for cut in 0..=bytes.len() {
            let mut pending = bytes[..cut].to_vec();
            let mut got = utf8_prefix(&mut pending);
            pending.extend_from_slice(&bytes[cut..]);
            got += &utf8_prefix(&mut pending);
            assert_eq!(got, s, "cut at {cut}");
            assert!(pending.is_empty());
        }
        let mut bad = vec![b'a', 0xff, b'b'];
        assert_eq!(utf8_prefix(&mut bad), "a\u{FFFD}b");
    }

    #[test]
    fn the_backlog_keeps_the_last_output() {
        let mut f = Feed { gen: 0, backlog: String::new(), sink: None };
        f.keep(&"x".repeat(BACKLOG_MAX));
        f.keep("line\nmore");
        assert_eq!(f.backlog.len(), BACKLOG_MAX);
        assert!(f.backlog.ends_with("xline\nmore"));
        f.keep(&("a".repeat(100) + "\n" + &"b".repeat(BACKLOG_MAX - 50))); // the cut falls among the a's, 50 bytes before a line end
        assert_eq!(f.backlog, "b".repeat(BACKLOG_MAX - 50)); // so the backlog starts after that line end
    }

    /// Messages until `until` holds of what has come, or 20 s. A cursor-position request (ConPTY asks one at start, as it inherits the
    /// cursor) is answered as xterm.js would.
    fn collect(tab: &Tab, rx: &mpsc::Receiver<Out>, until: impl Fn(&str, &[Out]) -> bool) -> (String, Vec<Out>) {
        let (mut text, mut all) = (String::new(), Vec::new());
        let t = Instant::now();
        while t.elapsed() < Duration::from_secs(20) && !until(&text, &all) {
            if let Ok(o) = rx.recv_timeout(Duration::from_millis(100)) {
                if let Out::Data { text: s } = &o {
                    if s.contains("\u{1b}[6n") {
                        let _ = tab.write("\u{1b}[1;1R");
                    }
                    text.push_str(s);
                }
                all.push(o);
            }
        }
        (text, all)
    }

    fn sink() -> (Sink, mpsc::Receiver<Out>) {
        let (tx, rx) = mpsc::channel();
        (Box::new(move |o: &Out| tx.send(o.clone()).is_ok()), rx)
    }

    #[cfg(windows)]
    #[test]
    fn a_session_runs_in_a_pseudo_terminal_and_its_output_then_its_exit_reach_the_page() {
        let d = scratch("once");
        let tab = Tab::new(Some(d.clone()));
        let (s, rx) = sink();
        let mut cmd = CommandBuilder::new("cmd.exe");
        cmd.args(["/c", "echo freyja-pty-ok"]);
        cmd.cwd(&d);
        let line = tab.spawn(&mut lock(&tab.live), cmd, Size { cols: 100, rows: 30 }, s).unwrap();
        assert_eq!(line, "cmd.exe /c echo freyja-pty-ok");
        let (text, all) = collect(&tab, &rx, |_, all| all.iter().any(|o| matches!(o, Out::Exit { .. })));
        assert!(text.contains("freyja-pty-ok"), "{text:?}");
        assert_eq!(all.last(), Some(&Out::Exit { code: Some(0) }));
        assert!(lock(&tab.live).is_none());
        let _ = std::fs::remove_dir_all(&d);
    }

    #[cfg(windows)]
    #[test]
    fn a_page_that_loads_again_attaches_and_new_session_ends_the_old_one_unseen() {
        let d = scratch("attach");
        let tab = Tab::new(Some(d.clone()));
        let (s, rx) = sink();
        let mut cmd = CommandBuilder::new("cmd.exe");
        cmd.args(["/q", "/k", "prompt $g"]);
        cmd.cwd(&d);
        tab.spawn(&mut lock(&tab.live), cmd, Size { cols: 100, rows: 30 }, s).unwrap();
        collect(&tab, &rx, |t, _| t.contains('>'));
        tab.write("echo freyja-typed\r").unwrap();
        let (text, _) = collect(&tab, &rx, |t, _| t.matches("freyja-typed").count() >= 2); // the echo of the line, then its output
        assert!(text.matches("freyja-typed").count() >= 2, "{text:?}");
        // a page that loads again: attached, sent the output so far
        let (s2, rx2) = sink();
        let started = tab.start(Size { cols: 90, rows: 25 }, s2).unwrap();
        assert_eq!(started.state, "attached");
        assert_eq!(started.command.as_deref(), Some("cmd.exe /q /k prompt $g"));
        let (so_far, _) = collect(&tab, &rx2, |t, _| t.matches("freyja-typed").count() >= 2);
        assert!(so_far.matches("freyja-typed").count() >= 2, "{so_far:?}");
        // the session ends with stop, and neither page hears from it again
        tab.stop();
        assert!(lock(&tab.live).is_none());
        assert!(tab.write("echo after\r").is_err());
        let late: Vec<Out> = rx2.recv_timeout(Duration::from_millis(500)).into_iter().collect();
        assert!(late.is_empty(), "{late:?}");
        let _ = std::fs::remove_dir_all(&d);
    }
}
