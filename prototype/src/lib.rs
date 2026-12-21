//! The Flex prototype gate, ported from the original Python (`delivery.py` and `grammar.py` at tag `python-prototype`).
//!
//! `grammar`, `json`, `sha256` and `rules` are pure computation in safe Rust. `gate` drives the
//! check and reaches the operating system only through `sys`, which holds all the `unsafe` code.

pub mod gate;
pub mod grammar;
pub mod json;
pub mod rules;
pub mod sha256;
pub mod sys;

/// The three failure kinds the Python prototype distinguishes.
#[derive(Debug)]
pub enum GateError {
    /// Python `ValueError`: a bad program, registry or path.
    Value(String),
    /// Python `OSError`.
    Os(std::io::Error),
    /// Python `KeyboardInterrupt` (Ctrl-C or SIGTERM).
    Interrupted,
}

impl GateError {
    pub fn message(&self) -> String {
        match self {
            GateError::Value(text) => text.clone(),
            GateError::Os(error) => error.to_string(),
            GateError::Interrupted => "interrupted".to_string(),
        }
    }
}

impl From<std::io::Error> for GateError {
    fn from(error: std::io::Error) -> Self {
        GateError::Os(error)
    }
}

/// Approximation of Python's `repr()` for a string, used only in error messages.
pub fn py_repr(text: &str) -> String {
    let quote = if text.contains('\'') && !text.contains('"') { '"' } else { '\'' };
    let mut out = String::new();
    out.push(quote);
    for ch in text.chars() {
        match ch {
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if c == quote => {
                out.push('\\');
                out.push(c);
            }
            c if (c as u32) < 0x20 || c as u32 == 0x7f => out.push_str(&format!("\\x{:02x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push(quote);
    out
}
