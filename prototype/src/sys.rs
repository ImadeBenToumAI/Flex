//! The operating-system layer. All `unsafe` code of the gate is in this file.
//!
//! It gives the core four things the Rust standard library does not: opening a path one
//! component at a time without following symlinks, removing a file relative to an open
//! directory, running a proof in its own session with a hard timeout, and turning Ctrl-C and
//! SIGTERM into a flag the core can poll.

use crate::rules::repo_path;
use crate::GateError;
use std::ffi::{c_char, c_int, CString};
use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt};
use std::os::unix::process::{CommandExt, ExitStatusExt};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::time::{Duration, Instant};

#[cfg(target_os = "macos")]
mod flags {
    use std::ffi::c_int;
    pub const O_NONBLOCK: c_int = 0x0004;
    pub const O_NOFOLLOW: c_int = 0x0100;
    pub const O_DIRECTORY: c_int = 0x0010_0000;
    pub const O_CLOEXEC: c_int = 0x0100_0000;
}

#[cfg(all(target_os = "linux", any(target_arch = "x86_64", target_arch = "x86")))]
mod flags {
    use std::ffi::c_int;
    pub const O_NONBLOCK: c_int = 0o4000;
    pub const O_NOFOLLOW: c_int = 0o400000;
    pub const O_DIRECTORY: c_int = 0o200000;
    pub const O_CLOEXEC: c_int = 0o2000000;
    pub const O_NODE_ONLY: c_int = 0o10000000 | O_NOFOLLOW; // O_PATH | O_NOFOLLOW
}

#[cfg(all(target_os = "linux", any(target_arch = "aarch64", target_arch = "arm")))]
mod flags {
    use std::ffi::c_int;
    pub const O_NONBLOCK: c_int = 0o4000;
    pub const O_NOFOLLOW: c_int = 0o100000;
    pub const O_DIRECTORY: c_int = 0o40000;
    pub const O_CLOEXEC: c_int = 0o2000000;
    pub const O_NODE_ONLY: c_int = 0o10000000 | O_NOFOLLOW; // O_PATH | O_NOFOLLOW
}

use flags::*;

const SIGINT: c_int = 2;
const SIGKILL: c_int = 9;
const SIGTERM: c_int = 15;

#[cfg(target_os = "macos")]
extern "C" {
    // On Intel Macs the unsuffixed symbol is the old 32-bit-inode variant.
    #[cfg_attr(target_arch = "x86_64", link_name = "fstatat$INODE64")]
    fn fstatat(directory: c_int, path: *const c_char, buffer: *mut u64, flags: c_int) -> c_int;
}

extern "C" {
    fn openat(directory: c_int, path: *const c_char, flags: c_int, ...) -> c_int;
    fn unlinkat(directory: c_int, path: *const c_char, flags: c_int) -> c_int;
    fn kill(pid: c_int, signal: c_int) -> c_int;
    fn setsid() -> c_int;
    fn signal(signal: c_int, handler: extern "C" fn(c_int)) -> usize;
}

static INTERRUPTED: AtomicBool = AtomicBool::new(false);

extern "C" fn note_interrupt(_signal: c_int) {
    INTERRUPTED.store(true, Ordering::SeqCst);
}

/// Record Ctrl-C and SIGTERM instead of dying, so the finaliser still runs.
pub fn install_interrupt_handlers() {
    // SAFETY: the handler only stores to an atomic, which is async-signal-safe.
    unsafe {
        signal(SIGINT, note_interrupt);
        signal(SIGTERM, note_interrupt);
    }
}

pub fn interrupted() -> bool {
    INTERRUPTED.load(Ordering::SeqCst)
}

fn open_at(directory: &OwnedFd, name: &str, flags: c_int) -> io::Result<OwnedFd> {
    let name = CString::new(name).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "embedded null byte"))?;
    // SAFETY: `name` is a valid C string and `directory` is an open descriptor for the call.
    let descriptor = unsafe { openat(directory.as_raw_fd(), name.as_ptr(), flags | O_CLOEXEC) };
    if descriptor < 0 {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: `openat` returned a new descriptor that nothing else owns.
    Ok(unsafe { OwnedFd::from_raw_fd(descriptor) })
}

/// Whether `leaf` in `directory` is a regular file, without following a symlink and without
/// needing permission to read it (`lstat` relative to the directory).
#[cfg(target_os = "macos")]
fn is_regular_file(directory: &OwnedFd, leaf: &CString) -> io::Result<bool> {
    const AT_SYMLINK_NOFOLLOW: c_int = 0x0020;
    // `struct stat` is 144 bytes here; `st_mode` is the 16-bit field at byte 4.
    let mut buffer = [0u64; 32];
    // SAFETY: the buffer is larger than `struct stat` and aligned for it; `leaf` is a C string.
    if unsafe { fstatat(directory.as_raw_fd(), leaf.as_ptr(), buffer.as_mut_ptr(), AT_SYMLINK_NOFOLLOW) } != 0 {
        return Err(io::Error::last_os_error());
    }
    let mode = (u64::from_le(buffer[0]) >> 32) as u16;
    Ok(mode & 0o170000 == 0o100000)
}

/// Whether `leaf` in `directory` is a regular file, without following a symlink and without
/// needing permission to read it (an `O_PATH` descriptor, then `fstat`).
#[cfg(target_os = "linux")]
fn is_regular_file(directory: &OwnedFd, leaf: &CString) -> io::Result<bool> {
    let leaf = leaf.to_str().map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "path is not UTF-8"))?;
    let node = File::from(open_at(directory, leaf, O_NODE_ONLY)?);
    Ok(node.metadata()?.file_type().is_file())
}

/// A directory tree read without ever following a symlink below its root.
pub struct Tree {
    root: PathBuf,
}

impl Tree {
    pub fn new(root: &Path) -> Result<Tree, GateError> {
        Ok(Tree { root: fs::canonicalize(root)? })
    }

    /// Open the directory that holds `name`, walking one component at a time.
    fn parent<'a>(&self, name: &'a str) -> Result<(OwnedFd, &'a str), GateError> {
        let mut parts: Vec<&str> = repo_path(name)?.split('/').collect();
        let leaf = parts.pop().expect("repo_path rejects empty paths");
        let mut directory: OwnedFd = OpenOptions::new()
            .read(true)
            .custom_flags(O_DIRECTORY | O_NOFOLLOW)
            .open(&self.root)?
            .into();
        for part in parts {
            directory = open_at(&directory, part, O_DIRECTORY | O_NOFOLLOW)?;
        }
        Ok((directory, leaf))
    }

    /// Contents and permission bits of a regular file.
    pub fn read(&self, name: &str) -> Result<(Vec<u8>, u32), GateError> {
        let (directory, leaf) = self.parent(name)?;
        let mut file = File::from(open_at(&directory, leaf, O_NOFOLLOW | O_NONBLOCK)?);
        let info = file.metadata()?;
        if !info.is_file() {
            return Err(GateError::Value(format!("Expected a regular file: {name}")));
        }
        let mut data = Vec::new();
        file.read_to_end(&mut data)?;
        Ok((data, info.permissions().mode() & 0o777))
    }

    /// Remove one regular file. A missing file or missing parent is a success.
    pub fn cleanup(&self, name: &str) -> Result<&'static str, GateError> {
        match self.remove_regular_file(name) {
            Err(GateError::Os(error)) if error.kind() == io::ErrorKind::NotFound => Ok("already absent"),
            other => other.map(|()| "removed"),
        }
    }

    fn remove_regular_file(&self, name: &str) -> Result<(), GateError> {
        let (directory, leaf) = self.parent(name)?;
        let leaf = CString::new(leaf).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "embedded null byte"))?;
        if !is_regular_file(&directory, &leaf)? {
            return Err(GateError::Value(format!("Finalizer target must be a regular file: {name}")));
        }
        // SAFETY: `leaf` is a valid C string and `directory` is an open descriptor for the call.
        if unsafe { unlinkat(directory.as_raw_fd(), leaf.as_ptr(), 0) } != 0 {
            return Err(io::Error::last_os_error().into());
        }
        Ok(())
    }
}

/// A private scratch directory, removed when dropped.
struct TempDir {
    path: PathBuf,
}

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

fn random_suffix() -> String {
    let mut bytes = [0u8; 8];
    let from_kernel = File::open("/dev/urandom").and_then(|mut source| source.read_exact(&mut bytes));
    if from_kernel.is_err() {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|elapsed| elapsed.as_nanos() as u64)
            .unwrap_or(0);
        bytes = (nanos ^ ((std::process::id() as u64) << 32)).to_le_bytes();
    }
    let counter = TEMP_COUNTER.fetch_add(1, Ordering::SeqCst);
    format!("{}{counter:x}", bytes.iter().map(|byte| format!("{byte:02x}")).collect::<String>())
}

impl TempDir {
    fn new(prefix: &str) -> io::Result<TempDir> {
        for _ in 0..100 {
            let path = std::env::temp_dir().join(format!("{prefix}{}", random_suffix()));
            match fs::DirBuilder::new().mode(0o700).create(&path) {
                Ok(()) => return Ok(TempDir { path }),
                Err(error) if error.kind() == io::ErrorKind::AlreadyExists => continue,
                Err(error) => return Err(error),
            }
        }
        Err(io::Error::new(io::ErrorKind::AlreadyExists, "no free temporary directory name"))
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

/// An unnamed scratch file for proof output.
fn anonymous_file() -> io::Result<File> {
    let holder = TempDir::new("delivery-output-")?;
    let path = holder.path.join("output");
    OpenOptions::new().read(true).write(true).create_new(true).mode(0o600).open(path)
}

pub struct ProofRun {
    /// Exit code, or the negated signal number when a signal ended the proof.
    pub exit_code: Option<i64>,
    /// Why the proof did not finish: a timeout or a failure to start it.
    pub error: Option<String>,
    /// The first 4096 bytes written to stdout and stderr together.
    pub output: String,
}

/// Run one proof on a private copy of the snapshot.
///
/// The command gets no stdin, starts its own session, and is killed with its whole process
/// group when `timeout` passes or the gate is interrupted.
pub fn run_proof(argv: &[String], files: &[(&str, &[u8], u32)], timeout: f64) -> Result<ProofRun, GateError> {
    let workdir = TempDir::new("delivery-proof-")?;
    for (name, data, mode) in files {
        let path = workdir.path.join(name);
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        File::create(&path)?.write_all(data)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(*mode))?;
    }
    let mut output = anonymous_file()?;
    let mut command = Command::new(&argv[0]);
    command
        .args(&argv[1..])
        .current_dir(&workdir.path)
        .stdin(Stdio::null())
        .stdout(output.try_clone()?)
        .stderr(output.try_clone()?);
    // SAFETY: `setsid` is async-signal-safe and is the only thing done between fork and exec.
    unsafe {
        command.pre_exec(|| {
            setsid();
            Ok(())
        });
    }

    let mut run = ProofRun { exit_code: None, error: None, output: String::new() };
    match command.spawn() {
        Err(error) => run.error = Some(error.to_string()),
        Ok(mut child) => {
            let limit = Duration::try_from_secs_f64(timeout).unwrap_or(Duration::MAX);
            let deadline = Instant::now().checked_add(limit);
            let mut pause = Duration::from_micros(500);
            let status = loop {
                if let Some(status) = child.try_wait()? {
                    break Some(status);
                }
                let late = deadline.is_some_and(|deadline| Instant::now() >= deadline);
                if late || interrupted() {
                    // SAFETY: the child leads its own process group, so this reaches only the
                    // proof and what it started. It has not been reaped, so the id is still its own.
                    unsafe { kill(-(child.id() as c_int), SIGKILL) };
                    child.wait()?;
                    if !late {
                        return Err(GateError::Interrupted);
                    }
                    break None;
                }
                std::thread::sleep(pause);
                pause = (pause * 2).min(Duration::from_millis(20));
            };
            match status {
                None => run.error = Some("proof timed out".to_string()),
                Some(status) => {
                    let code = status.code().map(i64::from);
                    run.exit_code = code.or_else(|| status.signal().map(|signal| -i64::from(signal)));
                }
            }
        }
    }
    let mut head = Vec::new();
    output.seek(SeekFrom::Start(0))?;
    output.take(4096).read_to_end(&mut head)?;
    run.output = String::from_utf8_lossy(&head).into_owned();
    Ok(run)
}
