//! The eleven behaviours of the original Python unit tests, exercised through the
//! command line with real processes. Where the Python tests patch `run_proof`, these use a
//! proof that really edits the checkout, and a real SIGTERM.

use flex_gate::json::{self, Json};
use std::fs;
use std::os::unix::fs::symlink;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::Duration;

const GATE: &str = env!("CARGO_BIN_EXE_flex-gate");
const PROGRAM: &str = "goal \"Deliver a checked artifact.\"\ncontract artifact\n  clause \"Artifact has the required contents.\" check `verify`\nalways \"stop-preview\"\nphase 1 \"Check\"\n  step artifact \"Verify the artifact.\"\n    proof `verify`\n  release verified gate agent\n";
const READY: &str = r#"["/bin/sh", "-c", "[ \"$(cat artifact.txt)\" = ready ]"]"#;

static COUNTER: AtomicU32 = AtomicU32::new(0);

/// A scratch checkout laid out like the Python tests' `setUp`, removed on drop.
struct Checkout {
    root: PathBuf,
}

impl Checkout {
    fn new() -> Checkout {
        let name = format!("flex-gate-test-{}-{}", std::process::id(), COUNTER.fetch_add(1, Ordering::SeqCst));
        let root = std::env::temp_dir().join(name);
        let _ = fs::remove_dir_all(&root);
        fs::create_dir_all(&root).unwrap();
        let checkout = Checkout { root: fs::canonicalize(root).unwrap() };
        checkout.write("delivery.dl", PROGRAM);
        checkout.write(".preview-running", "");
        checkout.write("artifact.txt", "ready");
        checkout.registry(READY, "");
        checkout
    }

    fn path(&self, name: &str) -> PathBuf {
        self.root.join(name)
    }

    fn write(&self, name: &str, text: &str) {
        fs::write(self.path(name), text).unwrap();
    }

    fn read(&self, name: &str) -> String {
        fs::read_to_string(self.path(name)).unwrap()
    }

    /// Write the registry with one check command and optional extra members.
    fn registry(&self, command: &str, extra: &str) {
        self.registry_with_finalizer(command, extra, ".preview-running");
    }

    fn registry_with_finalizer(&self, command: &str, extra: &str, target: &str) {
        self.write(
            "delivery.json",
            &format!(
                r#"{{"inputs": ["artifact.txt"], "checks": {{"verify": {command}}}, "finalizers": {{"stop-preview": {{"remove_file": "{target}"}}}}{extra}}}"#
            ),
        );
    }

    fn gate(&self) -> Command {
        let mut command = Command::new(GATE);
        command.arg("--root").arg(&self.root);
        command
    }

    fn submit(&self) -> (i32, Json) {
        report(self.gate().output().unwrap())
    }

    fn preview_exists(&self) -> bool {
        self.path(".preview-running").symlink_metadata().is_ok()
    }
}

impl Drop for Checkout {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}

fn report(output: Output) -> (i32, Json) {
    let parsed = json::parse(&output.stdout).unwrap_or_else(|error| {
        panic!("gate did not print JSON ({error}): {}", String::from_utf8_lossy(&output.stdout))
    });
    (output.status.code().unwrap(), parsed)
}

fn field<'a>(report: &'a Json, path: &[&str]) -> &'a str {
    let mut value = report;
    for key in path {
        value = value.get(key).unwrap_or_else(|| panic!("missing {key} in {report:?}"));
    }
    value.as_str().unwrap()
}

fn first_proof(report: &Json) -> &Json {
    match report.get("proofs") {
        Some(Json::Arr(proofs)) => &proofs[0],
        other => panic!("no proofs: {other:?}"),
    }
}

#[test]
fn accepts_verified_artifact_and_cleanup_is_idempotent() {
    let checkout = Checkout::new();
    let (first_code, first) = checkout.submit();
    let (second_code, second) = checkout.submit();
    assert_eq!((first_code, second_code), (0, 0));
    assert_eq!((field(&first, &["status"]), field(&second, &["status"])), ("accepted", "accepted"));
    assert_eq!(field(&first, &["snapshot_sha256"]), field(&second, &["snapshot_sha256"]));
    assert_eq!(field(&first, &["finalizer", "status"]), "removed");
    assert_eq!(field(&second, &["finalizer", "status"]), "already absent");
}

#[test]
fn refusal_still_runs_cleanup() {
    let checkout = Checkout::new();
    checkout.write("artifact.txt", "stale");
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (1, "refused"));
    assert_eq!(first_proof(&report).get("exit_code"), Some(&Json::Int(1)));
    assert!(!checkout.preview_exists());
}

#[test]
fn missing_input_runs_cleanup() {
    let checkout = Checkout::new();
    fs::remove_file(checkout.path("artifact.txt")).unwrap();
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (2, "error"));
    assert!(!checkout.preview_exists());
}

#[test]
fn proof_edits_remain_in_snapshot_copy() {
    let checkout = Checkout::new();
    checkout.registry(r#"["/bin/sh", "-c", "echo scratch > artifact.txt"]"#, "");
    assert_eq!(field(&checkout.submit().1, &["status"]), "accepted");
    assert_eq!(checkout.read("artifact.txt"), "ready");
}

#[test]
fn changed_repository_refuses_even_if_snapshot_proof_passed() {
    let checkout = Checkout::new();
    let real = checkout.path("artifact.txt");
    checkout.registry(&format!(r#"["/bin/sh", "-c", "echo edited > \"$0\"", "{}"]"#, real.display()), "");
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (1, "refused"));
    assert_eq!(first_proof(&report).get("passed"), Some(&Json::Bool(true)));
    assert!(field(&report, &["error"]).contains("changed"));
    assert!(!checkout.preview_exists());
}

#[test]
fn timeout_refuses_and_finalizes() {
    let checkout = Checkout::new();
    checkout.registry(r#"["/bin/sh", "-c", "sleep 20"]"#, r#", "timeout_seconds": 0.1"#);
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (1, "refused"));
    assert_eq!(field(first_proof(&report), &["error"]), "proof timed out");
    assert!(!checkout.preview_exists());
}

#[test]
fn interruption_still_runs_cleanup_and_stops_the_proof() {
    for signal in ["-TERM", "-INT"] {
        let checkout = Checkout::new();
        let started = checkout.path("proof-started");
        let marker = checkout.path("proof-survived");
        checkout.registry(
            &format!(
                r#"["/bin/sh", "-c", "touch \"$0\"; sleep 3; touch \"$1\"", "{}", "{}"]"#,
                started.display(),
                marker.display()
            ),
            "",
        );
        let child = checkout.gate().stdout(Stdio::piped()).spawn().unwrap();
        // Wait until the proof is really running: a fresh binary can be slow to start.
        for _ in 0..600 {
            if started.exists() {
                break;
            }
            std::thread::sleep(Duration::from_millis(50));
        }
        assert!(started.exists(), "the proof never started");
        assert!(Command::new("kill").arg(signal).arg(child.id().to_string()).status().unwrap().success());
        let (code, report) = report(child.wait_with_output().unwrap());
        assert_eq!((code, field(&report, &["status"]), field(&report, &["error"])), (2, "error", "interrupted"));
        assert_eq!(field(&report, &["finalizer", "status"]), "removed");
        assert!(!checkout.preview_exists());
        std::thread::sleep(Duration::from_millis(3200));
        assert!(!marker.exists(), "the proof kept running after {signal}");
    }
}

#[test]
fn cleanup_rejects_symlink_and_withholds_acceptance() {
    let checkout = Checkout::new();
    fs::remove_file(checkout.path(".preview-running")).unwrap();
    symlink(checkout.path("artifact.txt"), checkout.path(".preview-running")).unwrap();
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (2, "error"));
    assert_eq!(field(&report, &["finalizer", "status"]), "failed");
    assert_eq!(checkout.read("artifact.txt"), "ready");
    assert!(checkout.preview_exists());
}

#[test]
fn cleanup_rejects_declared_input() {
    let checkout = Checkout::new();
    checkout.registry_with_finalizer(READY, "", "artifact.txt");
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (2, "error"));
    assert!(field(&report, &["error"]).contains("overlaps"));
    assert_eq!(checkout.read("artifact.txt"), "ready");
}

#[test]
fn trusted_policy_wins_over_candidate_proof_script() {
    let checkout = Checkout::new();
    let policy = Checkout::new();
    for side in [&checkout, &policy] {
        side.registry(r#"["/bin/sh", "check.sh"]"#, r#", "proof_files": ["check.sh"]"#);
    }
    policy.write("check.sh", "exit 1\n");
    checkout.write("check.sh", "exit 0\n");
    let (code, report) = report(checkout.gate().arg("--policy-root").arg(&policy.root).output().unwrap());
    assert_eq!((code, field(&report, &["status"])), (1, "refused"));
    assert!(!checkout.preview_exists());
}

/// The shipped example, if `python3` is there to run its build and check scripts.
#[test]
fn example_refusal_then_acceptance() {
    let example = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/zip-kit");
    if Command::new("python3").arg("--version").output().is_err() || !example.exists() {
        eprintln!("skipped: the example's build and check scripts need python3");
        return;
    }
    let checkout = Checkout::new();
    fs::create_dir(checkout.path("src")).unwrap();
    for name in ["build.py", "verify_kit.py", "delivery.dl", "delivery.json", "src/version.txt", "src/notice.txt"] {
        fs::copy(example.join(name), checkout.path(name)).unwrap();
    }
    let build = || assert!(Command::new("python3").arg("build.py").current_dir(&checkout.root).status().unwrap().success());
    build();
    checkout.write("src/version.txt", "1.1\n");
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (1, "refused"));
    assert!(!checkout.preview_exists());

    build();
    checkout.write(".preview-running", "");
    let (code, report) = checkout.submit();
    assert_eq!((code, field(&report, &["status"])), (0, "accepted"));
    assert!(!checkout.preview_exists());
}
