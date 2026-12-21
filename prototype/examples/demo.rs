//! Exercise both outcomes on a copy of the zip-kit example: a stale archive is refused, a
//! rebuilt one is accepted, and the preview marker is removed both times.
//!
//!     cargo run --release --example demo
//!
//! The gate needs no Python. This example's own build and check scripts do.

use flex_gate::gate::submit;
use flex_gate::json::{dumps_indent, Json};
use flex_gate::sys::Tree;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::{env, fs, process};

fn copy_tree(from: &Path, to: &Path) {
    fs::create_dir_all(to).unwrap();
    for entry in fs::read_dir(from).unwrap() {
        let entry = entry.unwrap();
        let target = to.join(entry.file_name());
        if entry.file_type().unwrap().is_dir() {
            copy_tree(&entry.path(), &target);
        } else {
            fs::copy(entry.path(), target).unwrap();
        }
    }
}

fn build(root: &Path) {
    let built = Command::new("python3").arg("build.py").current_dir(root).status();
    if !built.map(|status| status.success()).unwrap_or(false) {
        eprintln!("This example needs python3 to build its archive.");
        process::exit(2);
    }
}

fn submit_release(root: &Path, expected: &str) {
    let marker = root.join(".preview-running");
    fs::write(&marker, b"").unwrap();
    let tree = Tree::new(root).unwrap();
    let policy = Tree::new(root).unwrap();
    let report = submit(&tree, &policy, "delivery.dl", "delivery.json").unwrap_or_else(|error| {
        Json::Obj(vec![
            ("status".to_string(), Json::Str("error".to_string())),
            ("error".to_string(), Json::Str(error.message())),
        ])
    });
    println!("{}", dumps_indent(&report));
    if report.get("status").and_then(Json::as_str) != Some(expected) || marker.exists() {
        eprintln!("Unexpected result: wanted {expected}");
        process::exit(1);
    }
}

fn main() {
    let work: PathBuf = env::temp_dir().join(format!("delivery-demo-{}", process::id()));
    let root = work.join("kit");
    let _ = fs::remove_dir_all(&work);
    copy_tree(&Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/zip-kit"), &root);
    let _ = fs::remove_file(root.join("release.zip"));

    build(&root);
    fs::write(root.join("src/version.txt"), b"1.1\n").unwrap();
    submit_release(&root, "refused");

    build(&root);
    submit_release(&root, "accepted");
    let _ = fs::remove_dir_all(&work);
}
