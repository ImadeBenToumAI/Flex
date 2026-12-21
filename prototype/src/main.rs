//! Run named proofs against a snapshot, then apply a declared finalizer.
//!
//! Command-line front end. Prints a JSON report and exits 0 (accepted), 1 (refused) or
//! 2 (configuration, execution or cleanup error), like the original Python gate.

use flex_gate::gate::submit;
use flex_gate::json::{dumps_indent, Json};
use flex_gate::sys::{install_interrupt_handlers, Tree};
use flex_gate::GateError;
use std::io::Write;
use std::path::PathBuf;
use std::process::ExitCode;

const USAGE: &str = "usage: flex-gate [-h] [--root ROOT] [--policy-root POLICY_ROOT] [--program PROGRAM] [--registry REGISTRY]";

const HELP: &str = "
Run named proofs against a snapshot, then apply a declared finalizer.

options:
  -h, --help            show this help message and exit
  --root ROOT           repository root
  --policy-root POLICY_ROOT
                        trusted policy checkout, defaults to --root
  --program PROGRAM     program path relative to the policy root
  --registry REGISTRY   registry path relative to the policy root";

struct Args {
    root: PathBuf,
    policy_root: Option<PathBuf>,
    program: String,
    registry: String,
}

fn parse_args() -> Result<Option<Args>, String> {
    let mut args = Args {
        root: PathBuf::from("."),
        policy_root: None,
        program: "delivery.dl".to_string(),
        registry: "delivery.json".to_string(),
    };
    let mut words = std::env::args_os().skip(1).map(|word| word.into_string());
    while let Some(word) = words.next() {
        let word = word.map_err(|_| "arguments must be valid UTF-8".to_string())?;
        if word == "-h" || word == "--help" {
            return Ok(None);
        }
        let (name, inline) = match word.split_once('=') {
            Some((name, value)) => (name.to_string(), Some(value.to_string())),
            None => (word.clone(), None),
        };
        if !matches!(name.as_str(), "--root" | "--policy-root" | "--program" | "--registry") {
            return Err(format!("unrecognized arguments: {word}"));
        }
        let value = match inline.map(Ok).or_else(|| words.next()) {
            Some(Ok(value)) => value,
            Some(Err(_)) => return Err("arguments must be valid UTF-8".to_string()),
            None => return Err(format!("argument {name}: expected one argument")),
        };
        match name.as_str() {
            "--root" => args.root = PathBuf::from(value),
            "--policy-root" => args.policy_root = Some(PathBuf::from(value)),
            "--program" => args.program = value,
            _ => args.registry = value,
        }
    }
    Ok(Some(args))
}

fn run(args: &Args) -> Result<Json, GateError> {
    let tree = Tree::new(&args.root)?;
    let policy = match &args.policy_root {
        Some(root) => Tree::new(root)?,
        None => Tree::new(&args.root)?,
    };
    submit(&tree, &policy, &args.program, &args.registry)
}

fn main() -> ExitCode {
    let args = match parse_args() {
        Ok(Some(args)) => args,
        Ok(None) => {
            println!("{USAGE}\n{HELP}");
            return ExitCode::SUCCESS;
        }
        Err(problem) => {
            eprintln!("{USAGE}\nflex-gate: error: {problem}");
            return ExitCode::from(2);
        }
    };
    install_interrupt_handlers();
    let report = run(&args).unwrap_or_else(|error| {
        Json::Obj(vec![
            ("status".to_string(), Json::Str("error".to_string())),
            ("error".to_string(), Json::Str(error.message())),
        ])
    });
    // A closed stdout must not turn a verdict into a crash: the exit code still carries it.
    let _ = writeln!(std::io::stdout(), "{}", dumps_indent(&report));
    match report.get("status").and_then(Json::as_str) {
        Some("accepted") => ExitCode::SUCCESS,
        Some("refused") => ExitCode::from(1),
        _ => ExitCode::from(2),
    }
}
