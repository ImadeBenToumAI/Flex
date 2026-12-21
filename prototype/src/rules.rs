//! The gate's rules that are pure computation: what a repository path may be, when two paths
//! overlap, and how a snapshot is identified. Nothing here touches the operating system.

use crate::json::{self, Json};
use crate::{sha256, GateError};
use std::collections::BTreeMap;

/// Contents and permission bits, by repository path.
pub type Files = BTreeMap<String, (Vec<u8>, u32)>;

/// A relative repository path: no empty, `.`, `..` or `.git` component, no backslash or NUL.
pub fn repo_path(value: &str) -> Result<&str, GateError> {
    let bad_part = value.split('/').any(|part| matches!(part, "" | "." | ".." | ".git"));
    if value.is_empty() || value.contains('\\') || value.contains('\0') || bad_part {
        return Err(GateError::Value(format!(
            "Expected a relative repository file path: {}",
            crate::py_repr(value)
        )));
    }
    Ok(value)
}

/// Whether one path is the other or lies inside it.
pub fn overlaps(left: &str, right: &str) -> bool {
    left == right || left.starts_with(&format!("{right}/")) || right.starts_with(&format!("{left}/"))
}

/// SHA-256 over `json.dumps([[name, mode, sha256(data)], ...])`, sorted by name: the same
/// bytes the Python gate hashes, so both report the same snapshot identifier.
pub fn digest(files: &Files) -> String {
    let entries = files
        .iter()
        .map(|(name, (data, mode))| {
            Json::Arr(vec![Json::Str(name.clone()), Json::Int(i64::from(*mode)), Json::Str(sha256::hex(data))])
        })
        .collect();
    sha256::hex(json::dumps(&Json::Arr(entries)).as_bytes())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn path_rules() {
        for good in ["a", "src/a.txt", ".preview-running", "a b/c", "..a/b.."] {
            assert!(repo_path(good).is_ok(), "{good}");
        }
        for bad in ["", "/a", "a/", "a//b", ".", "a/./b", "../a", "a/..", ".git/config", "a/.git", "a\\b", "a\0b"] {
            assert!(repo_path(bad).is_err(), "{bad}");
        }
        assert!(overlaps("src", "src") && overlaps("src", "src/a") && overlaps("src/a", "src"));
        assert!(!overlaps("src", "src2") && !overlaps("src/a", "src/b"));
    }

    #[test]
    fn digest_matches_the_python_gate() {
        // hashlib.sha256(json.dumps([["a.txt", 420, sha256(b"ready").hexdigest()]]).encode()).hexdigest()
        let mut files = Files::new();
        files.insert("a.txt".to_string(), (b"ready".to_vec(), 0o644));
        assert_eq!(digest(&files), EXPECTED);
    }

    const EXPECTED: &str = "64f48acae5a3a6a97cdfe509e9b934c65d55ab5c8bfd80c53534f345bb6ff657";
}
