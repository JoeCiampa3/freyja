//! A Windows job object that ends a process and everything it starts (workbench brief 1, T1; G-A2). A process assigned to the job takes
//! its children into it; `terminate` ends them all, and so does the operating system when the shell exits or dies, because the job is
//! created with KILL_ON_JOB_CLOSE and the shell holds its only handle. kernel32 is called directly: T0 admits no Windows-API crate.
//! On other platforms the job only remembers nothing and the caller kills its own child.

use std::io;
use std::process::Child;

#[cfg(windows)]
mod ffi {
    use std::ffi::c_void;

    pub type Handle = *mut c_void;
    pub const JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: u32 = 0x2000;
    pub const BASIC_ACCOUNTING_INFORMATION: i32 = 1; // JobObjectBasicAccountingInformation
    pub const EXTENDED_LIMIT_INFORMATION: i32 = 9; // JobObjectExtendedLimitInformation

    #[repr(C)]
    #[derive(Default)]
    pub struct BasicLimit {
        pub per_process_user_time_limit: i64,
        pub per_job_user_time_limit: i64,
        pub limit_flags: u32,
        pub minimum_working_set_size: usize,
        pub maximum_working_set_size: usize,
        pub active_process_limit: u32,
        pub affinity: usize,
        pub priority_class: u32,
        pub scheduling_class: u32,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct IoCounters {
        pub read_operation_count: u64,
        pub write_operation_count: u64,
        pub other_operation_count: u64,
        pub read_transfer_count: u64,
        pub write_transfer_count: u64,
        pub other_transfer_count: u64,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct ExtendedLimit {
        pub basic: BasicLimit,
        pub io: IoCounters,
        pub process_memory_limit: usize,
        pub job_memory_limit: usize,
        pub peak_process_memory_used: usize,
        pub peak_job_memory_used: usize,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct BasicAccounting {
        pub total_user_time: i64,
        pub total_kernel_time: i64,
        pub this_period_total_user_time: i64,
        pub this_period_total_kernel_time: i64,
        pub total_page_fault_count: u32,
        pub total_processes: u32,
        pub active_processes: u32,
        pub total_terminated_processes: u32,
    }

    #[link(name = "kernel32")]
    extern "system" {
        pub fn CreateJobObjectW(attributes: *mut c_void, name: *const u16) -> Handle;
        pub fn SetInformationJobObject(job: Handle, class: i32, info: *mut c_void, length: u32) -> i32;
        pub fn QueryInformationJobObject(job: Handle, class: i32, info: *mut c_void, length: u32, returned: *mut u32) -> i32;
        pub fn AssignProcessToJobObject(job: Handle, process: Handle) -> i32;
        pub fn TerminateJobObject(job: Handle, exit_code: u32) -> i32;
        pub fn CloseHandle(handle: Handle) -> i32;
    }
}

pub struct Job {
    #[cfg(windows)]
    handle: ffi::Handle,
}

// The handle is a kernel object handle, usable from any thread.
unsafe impl Send for Job {}
unsafe impl Sync for Job {}

#[cfg(windows)]
fn check(ok: i32) -> io::Result<()> {
    if ok == 0 {
        Err(io::Error::last_os_error())
    } else {
        Ok(())
    }
}

#[cfg(windows)]
impl Job {
    pub fn new() -> io::Result<Job> {
        use std::ffi::c_void;
        // SAFETY: plain kernel32 calls with valid pointers to stack structures of the documented layout and size.
        unsafe {
            let handle = ffi::CreateJobObjectW(std::ptr::null_mut(), std::ptr::null());
            if handle.is_null() {
                return Err(io::Error::last_os_error());
            }
            let job = Job { handle };
            let mut info = ffi::ExtendedLimit::default();
            info.basic.limit_flags = ffi::JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            let size = std::mem::size_of::<ffi::ExtendedLimit>() as u32;
            check(ffi::SetInformationJobObject(handle, ffi::EXTENDED_LIMIT_INFORMATION, &mut info as *mut _ as *mut c_void, size))?;
            Ok(job)
        }
    }

    /// Put a started process (and so everything it starts from now on) in the job.
    pub fn assign(&self, child: &Child) -> io::Result<()> {
        use std::os::windows::io::AsRawHandle;
        // SAFETY: the child's handle is open for as long as `child` lives.
        unsafe { check(ffi::AssignProcessToJobObject(self.handle, child.as_raw_handle() as ffi::Handle)) }
    }

    /// The same for a process started some other way (the Claude tab's, started in a pseudo-terminal), by its process handle.
    pub fn assign_handle(&self, process: std::os::windows::io::RawHandle) -> io::Result<()> {
        // SAFETY: the caller holds the process handle open for the call.
        unsafe { check(ffi::AssignProcessToJobObject(self.handle, process as ffi::Handle)) }
    }

    /// End every process in the job.
    pub fn terminate(&self) -> io::Result<()> {
        // SAFETY: the job handle is open until drop.
        unsafe { check(ffi::TerminateJobObject(self.handle, 1)) }
    }

    /// How many processes in the job are running (the tests count with it).
    #[cfg_attr(not(test), allow(dead_code))]
    pub fn active_processes(&self) -> io::Result<u32> {
        use std::ffi::c_void;
        let mut info = ffi::BasicAccounting::default();
        let size = std::mem::size_of::<ffi::BasicAccounting>() as u32;
        // SAFETY: as in new().
        unsafe {
            check(ffi::QueryInformationJobObject(self.handle, ffi::BASIC_ACCOUNTING_INFORMATION, &mut info as *mut _ as *mut c_void, size, std::ptr::null_mut()))?;
        }
        Ok(info.active_processes)
    }
}

#[cfg(windows)]
impl Drop for Job {
    fn drop(&mut self) {
        // SAFETY: the handle was opened by CreateJobObjectW and is closed once. With KILL_ON_JOB_CLOSE this ends the job's processes.
        unsafe {
            ffi::CloseHandle(self.handle);
        }
    }
}

#[cfg(not(windows))]
impl Job {
    pub fn new() -> io::Result<Job> {
        Ok(Job {})
    }
    pub fn assign(&self, _child: &Child) -> io::Result<()> {
        Ok(())
    }
    pub fn terminate(&self) -> io::Result<()> {
        Ok(())
    }
    #[allow(dead_code)]
    pub fn active_processes(&self) -> io::Result<u32> {
        Ok(0)
    }
}

#[cfg(all(test, windows))]
mod tests {
    use super::*;
    use std::process::{Command, Stdio};
    use std::thread::sleep;
    use std::time::{Duration, Instant};

    /// cmd.exe running ping.exe: a process with a child, as `fy ui` with an action running.
    fn tree() -> Child {
        Command::new("cmd")
            .args(["/c", "ping -n 60 127.0.0.1 >NUL"])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap()
    }

    fn until(job: &Job, n: u32) -> u32 {
        let t = Instant::now();
        loop {
            let a = job.active_processes().unwrap();
            if a == n || t.elapsed() > Duration::from_secs(10) {
                return a;
            }
            sleep(Duration::from_millis(50));
        }
    }

    #[test]
    fn terminating_the_job_ends_the_process_and_its_children() {
        let job = Job::new().unwrap();
        let mut child = tree();
        job.assign(&child).unwrap();
        assert_eq!(until(&job, 2), 2, "cmd and the ping it started are both in the job");
        job.terminate().unwrap();
        assert_eq!(until(&job, 0), 0);
        child.wait().unwrap();
    }

    #[test]
    fn closing_the_last_handle_ends_them_too() {
        let job = Job::new().unwrap();
        let mut child = tree();
        job.assign(&child).unwrap();
        assert_eq!(until(&job, 2), 2);
        drop(job); // as when the shell exits or crashes: the last handle closes
        let t = Instant::now();
        while child.try_wait().unwrap().is_none() {
            assert!(t.elapsed() < Duration::from_secs(10), "the process outlived its job");
            sleep(Duration::from_millis(50));
        }
    }
}
