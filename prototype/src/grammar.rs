//! Parser for the prototype subset of Flex. Mirrors the original `grammar.py` (tag `python-prototype`) line for line:
//! one goal, one contract with clauses, one finaliser, one phase with proof-bearing steps, and
//! one release gated by the agent tier.

use crate::json::parse_string_literal;
use crate::{py_repr, GateError};

#[derive(Clone, Debug, PartialEq)]
pub struct Program {
    pub goal: String,
    pub contract: String,
    /// (description, check name)
    pub clauses: Vec<(String, String)>,
    pub finalizer: String,
    pub phase: String,
    /// (step name, body, check name)
    pub steps: Vec<(String, String, String)>,
    pub release: String,
}

/// Characters Python's `str.strip()` removes: Unicode white space plus the four ASCII
/// information separators.
fn is_py_space(ch: char) -> bool {
    ch.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&ch)
}

/// Split like Python's `str.splitlines()`.
fn split_lines(source: &str) -> Vec<&str> {
    let mut lines = Vec::new();
    let mut start = 0;
    let mut chars = source.char_indices().peekable();
    while let Some((index, ch)) = chars.next() {
        let is_break = matches!(
            ch,
            '\n' | '\r' | '\u{b}' | '\u{c}' | '\u{1c}' | '\u{1d}' | '\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}'
        );
        if !is_break {
            continue;
        }
        lines.push(&source[start..index]);
        let mut end = index + ch.len_utf8();
        if ch == '\r' {
            if let Some(&(next, '\n')) = chars.peek() {
                chars.next();
                end = next + 1;
            }
        }
        start = end;
    }
    if start < source.len() {
        lines.push(&source[start..]);
    }
    lines
}

/// A cursor over one statement. Each `take_*` consumes a token or fails.
struct Scan<'a> {
    rest: &'a str,
}

impl<'a> Scan<'a> {
    fn word(&mut self, word: &str) -> Option<()> {
        self.rest = self.rest.strip_prefix(word)?;
        Some(())
    }

    /// `[a-z][a-z0-9-]*`
    fn name(&mut self) -> Option<&'a str> {
        let bytes = self.rest.as_bytes();
        if !bytes.first()?.is_ascii_lowercase() {
            return None;
        }
        let length = bytes
            .iter()
            .take_while(|byte| byte.is_ascii_lowercase() || byte.is_ascii_digit() || **byte == b'-')
            .count();
        let (name, rest) = self.rest.split_at(length);
        self.rest = rest;
        Some(name)
    }

    /// `` `name` ``
    fn check(&mut self) -> Option<&'a str> {
        self.word("`")?;
        let name = self.name()?;
        self.word("`")?;
        Some(name)
    }

    /// `"(?:[^"\\]|\\.)*"`: the raw literal, quotes included.
    fn string(&mut self) -> Option<&'a str> {
        let mut chars = self.rest.char_indices();
        if chars.next()?.1 != '"' {
            return None;
        }
        while let Some((index, ch)) = chars.next() {
            match ch {
                '"' => {
                    let (literal, rest) = self.rest.split_at(index + 1);
                    self.rest = rest;
                    return Some(literal);
                }
                '\\' => {
                    chars.next()?;
                }
                _ => {}
            }
        }
        None
    }

    fn end(&self) -> Option<()> {
        self.rest.is_empty().then_some(())
    }
}

fn unsupported(line: &str) -> GateError {
    GateError::Value(format!("Unsupported delivery statement: {}", py_repr(line)))
}

fn decode(literal: &str) -> Result<String, GateError> {
    parse_string_literal(literal).map_err(|reason| GateError::Value(format!("Invalid string {literal}: {reason}")))
}

pub fn parse(source: &str) -> Result<Program, GateError> {
    let lines: Vec<&str> = split_lines(source)
        .into_iter()
        .map(|line| line.trim_matches(is_py_space))
        .filter(|line| !line.is_empty() && !line.starts_with('#'))
        .collect();
    let mut position = 0;
    let current = |position: usize| lines.get(position).copied().unwrap_or("");

    // Each statement is matched whole, like `re.fullmatch` in the Python parser.
    macro_rules! statement {
        ($scan:ident => $body:expr) => {{
            let line = current(position);
            let mut $scan = Scan { rest: line };
            let parsed = (|| {
                let value = $body;
                $scan.end()?;
                Some(value)
            })();
            position += 1;
            parsed.ok_or_else(|| unsupported(line))?
        }};
    }

    let goal = statement!(scan => { scan.word("goal ")?; scan.string()? });
    let contract = statement!(scan => { scan.word("contract ")?; scan.name()? });
    let mut clauses = Vec::new();
    while current(position).starts_with("clause ") {
        let (description, check) = statement!(scan => {
            scan.word("clause ")?;
            let description = scan.string()?;
            scan.word(" check ")?;
            (description, scan.check()?)
        });
        clauses.push((decode(description)?, check.to_string()));
    }
    let finalizer = statement!(scan => { scan.word("always ")?; scan.string()? });
    let phase = statement!(scan => { scan.word("phase 1 ")?; scan.string()? });
    let mut steps = Vec::new();
    while current(position).starts_with("step ") {
        let (name, body) = statement!(scan => {
            scan.word("step ")?;
            let name = scan.name()?;
            scan.word(" ")?;
            (name, scan.string()?)
        });
        let check = statement!(scan => { scan.word("proof ")?; scan.check()? });
        steps.push((name.to_string(), decode(body)?, check.to_string()));
    }
    let release = statement!(scan => {
        scan.word("release ")?;
        let name = scan.name()?;
        scan.word(" gate agent")?;
        name
    });

    let unique_steps = steps.iter().enumerate().all(|(index, step)| steps[..index].iter().all(|other| other.0 != step.0));
    if !current(position).is_empty() || clauses.is_empty() || steps.is_empty() || !unique_steps {
        return Err(GateError::Value("Expected one complete phase and unique step names".to_string()));
    }
    let clause_checks_have_steps = clauses.iter().all(|clause| steps.iter().any(|step| step.2 == clause.1));
    let step_checks_have_clauses = steps.iter().all(|step| clauses.iter().any(|clause| clause.1 == step.2));
    if !clause_checks_have_steps || !step_checks_have_clauses {
        return Err(GateError::Value("Every contract check must have a step proof and vice versa".to_string()));
    }
    Ok(Program {
        goal: decode(goal)?,
        contract: contract.to_string(),
        clauses,
        finalizer: decode(finalizer)?,
        phase: decode(phase)?,
        steps,
        release: release.to_string(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const PROGRAM: &str = "goal \"Deliver a checked artifact.\"\ncontract artifact\n  clause \"Artifact has the required contents.\" check `verify`\n# a comment\n\nalways \"stop-preview\"\nphase 1 \"Check\"\n  step artifact \"Verify the \\\"artifact\\\".\"\n    proof `verify`\n  release verified gate agent\n";

    #[test]
    fn parses_the_test_program() {
        let program = parse(PROGRAM).unwrap();
        assert_eq!(program.goal, "Deliver a checked artifact.");
        assert_eq!(program.contract, "artifact");
        assert_eq!(program.clauses, vec![("Artifact has the required contents.".to_string(), "verify".to_string())]);
        assert_eq!(program.finalizer, "stop-preview");
        assert_eq!(program.steps[0].1, "Verify the \"artifact\".");
        assert_eq!(program.release, "verified");
        assert_eq!(parse(&PROGRAM.replace('\n', "\r\n")).unwrap(), program);
    }

    #[test]
    fn rejects_what_python_rejects() {
        for (from, to) in [
            ("gate agent", "gate one"),
            ("phase 1", "phase 2"),
            ("contract artifact", "contract Artifact"),
            ("proof `verify`", "proof `other`"),
            ("release verified gate agent", "release verified gate agent\nextra"),
            ("\"Check\"", "\"Che\\qck\""),
        ] {
            assert!(parse(&PROGRAM.replace(from, to)).is_err(), "{to} should be rejected");
        }
        let duplicate = PROGRAM.replace(
            "  release",
            "  step artifact \"Again.\"\n    proof `verify`\n  release",
        );
        assert!(parse(&duplicate).is_err());
        assert!(parse("").is_err());
    }
}
