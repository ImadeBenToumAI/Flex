//! The gate: load the program and registry, snapshot the declared files, run every proof on a
//! private copy, always run the finaliser, and accept only if nothing moved meanwhile.
//! Mirrors `load` and `submit` of the original Python gate (`delivery.py` at tag `python-prototype`).

use crate::grammar::{self, Program};
use crate::json::{self, Json};
use crate::rules::{digest, overlaps, repo_path, Files};
use crate::sys::{self, Tree};
use crate::{py_repr, GateError};

#[derive(Clone, Copy, PartialEq)]
enum Side {
    /// The checkout being released.
    Release,
    /// The trusted checkout that holds the program, the registry and the proof scripts.
    Policy,
}

struct Loaded {
    program: Program,
    /// The program and registry files as first read.
    controls: Vec<(String, (Vec<u8>, u32))>,
    /// Every path in the snapshot, in capture order.
    paths: Vec<(String, Side)>,
    /// One command per step, in step order.
    commands: Vec<Vec<String>>,
    target: String,
    timeout: f64,
}

fn value_error<T>(text: impl Into<String>) -> Result<T, GateError> {
    Err(GateError::Value(text.into()))
}

fn path_of(value: &Json) -> Result<String, GateError> {
    match value {
        Json::Str(text) => repo_path(text).map(str::to_string),
        other => value_error(format!("Expected a relative repository file path: {}", other.py_repr())),
    }
}

fn load(policy: &Tree, program_path: &str, registry_path: &str) -> Result<Loaded, GateError> {
    if program_path == registry_path {
        return value_error("Program and registry must be separate files");
    }
    let controls = vec![
        (program_path.to_string(), policy.read(program_path)?),
        (registry_path.to_string(), policy.read(registry_path)?),
    ];
    let source = std::str::from_utf8(&controls[0].1 .0)
        .map_err(|error| GateError::Value(format!("Program is not valid UTF-8: {error}")))?;
    let program = grammar::parse(source)?;
    let registry = json::parse(&controls[1].1 .0).map_err(GateError::Value)?;
    if !matches!(registry, Json::Obj(_)) {
        return value_error("Expected a JSON registry object");
    }
    let empty = Json::Arr(Vec::new());
    let proof_files = registry.get("proof_files").unwrap_or(&empty);
    let inputs = match registry.get("inputs") {
        Some(Json::Arr(items)) if !items.is_empty() => items,
        _ => return value_error("Registry inputs must be a nonempty array of file paths"),
    };
    let Json::Arr(proof_files) = proof_files else {
        return value_error("Registry proof_files must be an array of file paths");
    };
    let (Some(checks @ Json::Obj(_)), Some(finalizers @ Json::Obj(_))) =
        (registry.get("checks"), registry.get("finalizers"))
    else {
        return value_error("Registry checks and finalizers must be objects");
    };
    let timeout = match registry.get("timeout_seconds") {
        None => 30.0,
        Some(Json::Int(seconds)) => *seconds as f64,
        Some(Json::Num(seconds)) => *seconds,
        Some(_) => f64::NAN,
    };
    if !timeout.is_finite() || timeout <= 0.0 {
        return value_error("Registry timeout_seconds must be finite and positive");
    }

    let mut paths: Vec<(String, Side)> = Vec::new();
    for item in inputs {
        paths.push((path_of(item)?, Side::Release));
    }
    paths.push((program_path.to_string(), Side::Policy));
    paths.push((registry_path.to_string(), Side::Policy));
    for item in proof_files {
        paths.push((path_of(item)?, Side::Policy));
    }
    for (index, (left, _)) in paths.iter().enumerate() {
        if paths[index + 1..].iter().any(|(right, _)| overlaps(left, right)) {
            return value_error("Input and policy paths must be distinct and nonoverlapping");
        }
    }

    let mut commands = Vec::new();
    for (_, _, check) in &program.steps {
        let argv: Option<Vec<String>> = match checks.get(check) {
            Some(Json::Arr(items)) => items.iter().map(|item| item.as_str().map(str::to_string)).collect(),
            _ => None,
        };
        match argv {
            Some(argv) if !argv.is_empty() && !argv[0].is_empty() && argv.iter().all(|arg| !arg.contains('\0')) => {
                commands.push(argv)
            }
            _ => return value_error(format!("Proof {} needs a nonempty argument array", py_repr(check))),
        }
    }

    let cleanup = finalizers.get(&program.finalizer);
    let target = match cleanup {
        Some(entry @ Json::Obj(_)) if entry.distinct_keys() == ["remove_file"] => {
            path_of(entry.get("remove_file").expect("the key was just listed"))?
        }
        _ => {
            return value_error(format!(
                "Finalizer {} needs a remove_file path",
                py_repr(&program.finalizer)
            ))
        }
    };
    if paths.iter().any(|(name, _)| overlaps(&target, name)) {
        return value_error("Finalizer target overlaps an input or a control file");
    }
    Ok(Loaded { program, controls, paths, commands, target, timeout })
}

fn capture(loaded: &Loaded, tree: &Tree, policy: &Tree) -> Result<Files, GateError> {
    let mut files = Files::new();
    for (name, side) in &loaded.paths {
        if sys::interrupted() {
            return Err(GateError::Interrupted);
        }
        let source = if *side == Side::Release { tree } else { policy };
        files.insert(name.clone(), source.read(name)?);
    }
    Ok(files)
}

fn text(value: &str) -> Json {
    Json::Str(value.to_string())
}

/// The report, with keys in the order the Python gate writes them.
struct Report {
    release: String,
    status: &'static str,
    proofs: Vec<Json>,
    snapshot: Option<String>,
    error: Option<String>,
    finalizer: Vec<(String, Json)>,
    /// A refusal reason found after the finaliser ran.
    late_error: Option<String>,
}

impl Report {
    fn into_json(self) -> Json {
        let mut items = vec![
            ("release".to_string(), Json::Str(self.release)),
            ("status".to_string(), text(self.status)),
            ("proofs".to_string(), Json::Arr(self.proofs)),
        ];
        if let Some(snapshot) = self.snapshot {
            items.push(("snapshot_sha256".to_string(), Json::Str(snapshot)));
        }
        if let Some(error) = self.error {
            items.push(("error".to_string(), Json::Str(error)));
        }
        items.push(("finalizer".to_string(), Json::Obj(self.finalizer)));
        if let Some(error) = self.late_error {
            items.push(("error".to_string(), Json::Str(error)));
        }
        Json::Obj(items)
    }
}

fn check_snapshot(loaded: &Loaded, tree: &Tree, policy: &Tree, report: &mut Report) -> Result<Files, GateError> {
    let submitted = capture(loaded, tree, policy)?;
    if loaded.controls.iter().any(|(name, original)| submitted.get(name) != Some(original)) {
        return value_error("Program or registry changed while loading");
    }
    report.snapshot = Some(digest(&submitted));
    let files: Vec<(&str, &[u8], u32)> =
        submitted.iter().map(|(name, (data, mode))| (name.as_str(), data.as_slice(), *mode)).collect();
    let mut all_passed = true;
    for ((step, _, check), argv) in loaded.program.steps.iter().zip(&loaded.commands) {
        if sys::interrupted() {
            return Err(GateError::Interrupted);
        }
        let run = sys::run_proof(argv, &files, loaded.timeout)?;
        let passed = run.exit_code == Some(0);
        all_passed &= passed;
        let mut proof = vec![
            ("step".to_string(), text(step)),
            ("check".to_string(), text(check)),
            ("passed".to_string(), Json::Bool(passed)),
        ];
        match (run.exit_code, run.error) {
            (Some(code), _) => proof.push(("exit_code".to_string(), Json::Int(code))),
            (None, error) => proof.push(("error".to_string(), Json::Str(error.unwrap_or_default()))),
        }
        proof.push(("output".to_string(), Json::Str(run.output)));
        report.proofs.push(Json::Obj(proof));
    }
    report.status = if all_passed { "accepted" } else { "refused" };
    Ok(submitted)
}

/// Check one release. `Err` means the program or registry could not be loaded, in which case
/// nothing was run and nothing was cleaned up.
pub fn submit(tree: &Tree, policy: &Tree, program_path: &str, registry_path: &str) -> Result<Json, GateError> {
    let loaded = load(policy, program_path, registry_path)?;
    let mut report = Report {
        release: loaded.program.release.clone(),
        status: "error",
        proofs: Vec::new(),
        snapshot: None,
        error: None,
        finalizer: Vec::new(),
        late_error: None,
    };
    let submitted = match check_snapshot(&loaded, tree, policy, &mut report) {
        Ok(submitted) => Some(submitted),
        Err(error) => {
            report.status = "error";
            report.error = Some(error.message());
            None
        }
    };

    // The finaliser runs whatever happened above.
    report.finalizer.push(("path".to_string(), text(&loaded.target)));
    match tree.cleanup(&loaded.target) {
        Ok(status) => report.finalizer.push(("status".to_string(), text(status))),
        Err(error) => {
            report.finalizer.push(("status".to_string(), text("failed")));
            report.finalizer.push(("error".to_string(), Json::Str(error.message())));
            report.status = "error";
        }
    }

    if report.status == "accepted" {
        let moved = match capture(&loaded, tree, policy) {
            Err(GateError::Interrupted) => Some("Could not verify the current snapshot: ".to_string()),
            Err(error) => Some(format!("Could not verify the current snapshot: {}", error.message())),
            Ok(current) if Some(&current) != submitted.as_ref() => {
                Some("Inputs or control files changed after the snapshot".to_string())
            }
            Ok(_) => None,
        };
        if let Some(reason) = moved {
            report.status = "refused";
            report.late_error = Some(reason);
        }
    }
    Ok(report.into_json())
}
