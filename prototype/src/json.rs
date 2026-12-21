//! A small JSON reader and writer that follows Python's `json` module where the gate depends
//! on it: the same accepted grammar (including `NaN` and `Infinity`), and byte-identical output
//! for `json.dumps(value)` and `json.dumps(value, indent=2)` with `ensure_ascii=True`.

#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Int(i64),
    Num(f64),
    Str(String),
    Arr(Vec<Json>),
    /// Keys in source order. A repeated key keeps the last value, as in Python.
    Obj(Vec<(String, Json)>),
}

impl Json {
    pub fn get(&self, key: &str) -> Option<&Json> {
        match self {
            Json::Obj(items) => items.iter().rev().find(|(name, _)| name == key).map(|(_, value)| value),
            _ => None,
        }
    }

    pub fn as_str(&self) -> Option<&str> {
        match self {
            Json::Str(text) => Some(text),
            _ => None,
        }
    }

    /// Number of distinct keys, as `len(dict)` would report.
    pub fn distinct_keys(&self) -> Vec<&str> {
        let mut keys: Vec<&str> = Vec::new();
        if let Json::Obj(items) = self {
            for (name, _) in items {
                if !keys.contains(&name.as_str()) {
                    keys.push(name);
                }
            }
        }
        keys
    }

    /// Rough `repr()` of the value, for error messages only.
    pub fn py_repr(&self) -> String {
        match self {
            Json::Null => "None".to_string(),
            Json::Bool(true) => "True".to_string(),
            Json::Bool(false) => "False".to_string(),
            Json::Str(text) => crate::py_repr(text),
            other => dumps(other),
        }
    }
}

struct Parser<'a> {
    bytes: &'a [u8],
    at: usize,
}

/// Parse one JSON document. `bytes` must be UTF-8; a leading UTF-8 byte order mark is accepted.
pub fn parse(bytes: &[u8]) -> Result<Json, String> {
    let bytes = bytes.strip_prefix(b"\xef\xbb\xbf").unwrap_or(bytes);
    if std::str::from_utf8(bytes).is_err() {
        return Err("JSON text is not valid UTF-8".to_string());
    }
    let mut parser = Parser { bytes, at: 0 };
    parser.whitespace();
    let value = parser.value()?;
    parser.whitespace();
    if parser.at != bytes.len() {
        return Err(format!("Extra data at byte {}", parser.at));
    }
    Ok(value)
}

/// Parse a JSON string literal such as `"a\nb"`, as `json.loads` would.
pub fn parse_string_literal(text: &str) -> Result<String, String> {
    match parse(text.as_bytes())? {
        Json::Str(value) => Ok(value),
        _ => Err("Expected a JSON string".to_string()),
    }
}

impl Parser<'_> {
    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.at).copied()
    }

    fn whitespace(&mut self) {
        while matches!(self.peek(), Some(b' ' | b'\t' | b'\n' | b'\r')) {
            self.at += 1;
        }
    }

    fn literal(&mut self, word: &str) -> bool {
        if self.bytes[self.at..].starts_with(word.as_bytes()) {
            self.at += word.len();
            true
        } else {
            false
        }
    }

    fn value(&mut self) -> Result<Json, String> {
        match self.peek() {
            Some(b'{') => self.object(),
            Some(b'[') => self.array(),
            Some(b'"') => self.string().map(Json::Str),
            Some(b't') if self.literal("true") => Ok(Json::Bool(true)),
            Some(b'f') if self.literal("false") => Ok(Json::Bool(false)),
            Some(b'n') if self.literal("null") => Ok(Json::Null),
            Some(b'N') if self.literal("NaN") => Ok(Json::Num(f64::NAN)),
            Some(b'I') if self.literal("Infinity") => Ok(Json::Num(f64::INFINITY)),
            Some(b'-') if self.literal("-Infinity") => Ok(Json::Num(f64::NEG_INFINITY)),
            Some(b'-' | b'0'..=b'9') => self.number(),
            _ => Err(format!("Expecting value at byte {}", self.at)),
        }
    }

    fn object(&mut self) -> Result<Json, String> {
        self.at += 1;
        let mut items = Vec::new();
        self.whitespace();
        if self.peek() == Some(b'}') {
            self.at += 1;
            return Ok(Json::Obj(items));
        }
        loop {
            self.whitespace();
            if self.peek() != Some(b'"') {
                return Err(format!("Expecting property name at byte {}", self.at));
            }
            let key = self.string()?;
            self.whitespace();
            if self.peek() != Some(b':') {
                return Err(format!("Expecting ':' at byte {}", self.at));
            }
            self.at += 1;
            self.whitespace();
            items.push((key, self.value()?));
            self.whitespace();
            match self.peek() {
                Some(b',') => self.at += 1,
                Some(b'}') => {
                    self.at += 1;
                    return Ok(Json::Obj(items));
                }
                _ => return Err(format!("Expecting ',' at byte {}", self.at)),
            }
        }
    }

    fn array(&mut self) -> Result<Json, String> {
        self.at += 1;
        let mut items = Vec::new();
        self.whitespace();
        if self.peek() == Some(b']') {
            self.at += 1;
            return Ok(Json::Arr(items));
        }
        loop {
            self.whitespace();
            items.push(self.value()?);
            self.whitespace();
            match self.peek() {
                Some(b',') => self.at += 1,
                Some(b']') => {
                    self.at += 1;
                    return Ok(Json::Arr(items));
                }
                _ => return Err(format!("Expecting ',' at byte {}", self.at)),
            }
        }
    }

    fn hex4(&mut self) -> Result<u32, String> {
        let digits = self.bytes.get(self.at..self.at + 4).ok_or("Invalid \\u escape")?;
        let text = std::str::from_utf8(digits).map_err(|_| "Invalid \\u escape")?;
        if !text.bytes().all(|byte| byte.is_ascii_hexdigit()) {
            return Err("Invalid \\u escape".to_string());
        }
        self.at += 4;
        u32::from_str_radix(text, 16).map_err(|_| "Invalid \\u escape".to_string())
    }

    fn string(&mut self) -> Result<String, String> {
        self.at += 1;
        let mut out: Vec<u8> = Vec::new();
        loop {
            let byte = self.peek().ok_or("Unterminated string")?;
            self.at += 1;
            match byte {
                b'"' => break,
                b'\\' => {
                    let escape = self.peek().ok_or("Unterminated string")?;
                    self.at += 1;
                    let ch = match escape {
                        b'"' => '"',
                        b'\\' => '\\',
                        b'/' => '/',
                        b'b' => '\u{8}',
                        b'f' => '\u{c}',
                        b'n' => '\n',
                        b'r' => '\r',
                        b't' => '\t',
                        b'u' => {
                            let mut code = self.hex4()?;
                            if (0xd800..0xdc00).contains(&code) && self.bytes[self.at..].starts_with(b"\\u") {
                                let saved = self.at;
                                self.at += 2;
                                let low = self.hex4()?;
                                if (0xdc00..0xe000).contains(&low) {
                                    code = 0x10000 + ((code - 0xd800) << 10) + (low - 0xdc00);
                                } else {
                                    self.at = saved;
                                }
                            }
                            char::from_u32(code).ok_or("Unpaired surrogate in string")?
                        }
                        _ => return Err(format!("Invalid \\escape at byte {}", self.at - 1)),
                    };
                    let mut buffer = [0u8; 4];
                    out.extend_from_slice(ch.encode_utf8(&mut buffer).as_bytes());
                }
                control if control < 0x20 => {
                    return Err(format!("Invalid control character at byte {}", self.at - 1));
                }
                other => out.push(other),
            }
        }
        String::from_utf8(out).map_err(|_| "Invalid UTF-8 in string".to_string())
    }

    fn number(&mut self) -> Result<Json, String> {
        let start = self.at;
        if self.peek() == Some(b'-') {
            self.at += 1;
        }
        match self.peek() {
            Some(b'0') => self.at += 1,
            Some(b'1'..=b'9') => {
                while matches!(self.peek(), Some(b'0'..=b'9')) {
                    self.at += 1;
                }
            }
            _ => return Err(format!("Expecting value at byte {start}")),
        }
        let mut integral = true;
        if self.peek() == Some(b'.') && matches!(self.bytes.get(self.at + 1), Some(b'0'..=b'9')) {
            integral = false;
            self.at += 1;
            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.at += 1;
            }
        }
        if matches!(self.peek(), Some(b'e' | b'E')) {
            let mut end = self.at + 1;
            if matches!(self.bytes.get(end), Some(b'+' | b'-')) {
                end += 1;
            }
            if matches!(self.bytes.get(end), Some(b'0'..=b'9')) {
                integral = false;
                self.at = end;
                while matches!(self.peek(), Some(b'0'..=b'9')) {
                    self.at += 1;
                }
            }
        }
        let text = std::str::from_utf8(&self.bytes[start..self.at]).map_err(|_| "Invalid number")?;
        if integral {
            if let Ok(value) = text.parse::<i64>() {
                return Ok(Json::Int(value));
            }
        }
        text.parse::<f64>().map(Json::Num).map_err(|_| "Invalid number".to_string())
    }
}

fn write_string(text: &str, out: &mut String) {
    out.push('"');
    for ch in text.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{8}' => out.push_str("\\b"),
            '\u{c}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 || (c as u32) > 0x7e => {
                let mut units = [0u16; 2];
                for unit in c.encode_utf16(&mut units) {
                    out.push_str(&format!("\\u{unit:04x}"));
                }
            }
            c => out.push(c),
        }
    }
    out.push('"');
}

fn write_scalar(value: &Json, out: &mut String) {
    match value {
        Json::Null => out.push_str("null"),
        Json::Bool(flag) => out.push_str(if *flag { "true" } else { "false" }),
        Json::Int(number) => out.push_str(&number.to_string()),
        Json::Num(number) if number.is_nan() => out.push_str("NaN"),
        Json::Num(number) if number.is_infinite() => {
            out.push_str(if *number > 0.0 { "Infinity" } else { "-Infinity" })
        }
        Json::Num(number) => out.push_str(&format!("{number:?}")),
        Json::Str(text) => write_string(text, out),
        Json::Arr(_) | Json::Obj(_) => unreachable!("containers are written by the callers"),
    }
}

fn write(value: &Json, indent: Option<usize>, level: usize, out: &mut String) {
    let (open, close, items): (char, char, Vec<(Option<&str>, &Json)>) = match value {
        Json::Arr(items) => ('[', ']', items.iter().map(|item| (None, item)).collect()),
        Json::Obj(items) => {
            // Python keeps the first position of a repeated key and its last value.
            let mut merged: Vec<(Option<&str>, &Json)> = Vec::new();
            for (name, item) in items {
                match merged.iter_mut().find(|(key, _)| *key == Some(name.as_str())) {
                    Some(slot) => slot.1 = item,
                    None => merged.push((Some(name.as_str()), item)),
                }
            }
            ('{', '}', merged)
        }
        scalar => return write_scalar(scalar, out),
    };
    out.push(open);
    if items.is_empty() {
        out.push(close);
        return;
    }
    for (index, (key, item)) in items.iter().enumerate() {
        if index > 0 {
            out.push(',');
            if indent.is_none() {
                out.push(' ');
            }
        }
        if let Some(width) = indent {
            out.push('\n');
            out.push_str(&" ".repeat(width * (level + 1)));
        }
        if let Some(name) = key {
            write_string(name, out);
            out.push_str(": ");
        }
        write(item, indent, level + 1, out);
    }
    if let Some(width) = indent {
        out.push('\n');
        out.push_str(&" ".repeat(width * level));
    }
    out.push(close);
}

/// Same bytes as Python's `json.dumps(value)`.
pub fn dumps(value: &Json) -> String {
    let mut out = String::new();
    write(value, None, 0, &mut out);
    out
}

/// Same bytes as Python's `json.dumps(value, indent=2)`.
pub fn dumps_indent(value: &Json) -> String {
    let mut out = String::new();
    write(value, Some(2), 0, &mut out);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_what_python_reads() {
        let value = parse(br#"{"a": [1, -2.5, 1e3, true, null, "x\u00e9\ud83d\ude00\n"], "a": 2}"#).unwrap();
        assert_eq!(value.get("a"), Some(&Json::Int(2)));
        assert!(matches!(parse(b"NaN").unwrap(), Json::Num(number) if number.is_nan()));
        assert_eq!(parse(b"-Infinity").unwrap(), Json::Num(f64::NEG_INFINITY));
        assert!(parse(b"\"a\tb\"").is_err());
        assert!(parse(br#""\q""#).is_err());
        assert!(parse(b"[1,]").is_err());
        assert!(parse(b"01").is_err());
        assert!(parse(b"{} x").is_err());
    }

    #[test]
    fn writes_what_python_writes() {
        let value = Json::Arr(vec![Json::Arr(vec![
            Json::Str("src/é\"\\\n\u{7f}😀".to_string()),
            Json::Int(420),
            Json::Str("ab".to_string()),
        ])]);
        assert_eq!(dumps(&value), r#"[["src/\u00e9\"\\\n\u007f\ud83d\ude00", 420, "ab"]]"#);
        let report = Json::Obj(vec![
            ("status".to_string(), Json::Str("accepted".to_string())),
            ("proofs".to_string(), Json::Arr(vec![])),
            ("finalizer".to_string(), Json::Obj(vec![("path".to_string(), Json::Str("p".to_string()))])),
        ]);
        assert_eq!(
            dumps_indent(&report),
            "{\n  \"status\": \"accepted\",\n  \"proofs\": [],\n  \"finalizer\": {\n    \"path\": \"p\"\n  }\n}"
        );
    }
}
