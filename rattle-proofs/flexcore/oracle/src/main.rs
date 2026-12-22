//! Command-line wrapper around the proved decisions. This file is not proved:
//! it only decodes hex arguments and prints one digit per argument.
//!
//!   oracle notes <hex> <hex> ...   prints 1 for a name that escapes, else 0
//!   oracle store <hex> <hex> ...   prints 1 for an allowed sort column, else 0

fn nibble(c: u8) -> u8 {
    if c >= b'0' && c <= b'9' {
        c - b'0'
    } else if c >= b'a' && c <= b'f' {
        c - b'a' + 10
    } else {
        panic!("not hex")
    }
}

fn decode(text: &str) -> Vec<u8> {
    let bytes = text.as_bytes();
    let mut out: Vec<u8> = Vec::new();
    let mut i = 0;
    while i + 1 < bytes.len() {
        out.push(nibble(bytes[i]) * 16 + nibble(bytes[i + 1]));
        i += 2;
    }
    out
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let task = words[1].as_str();
    let mut line = String::new();
    for word in &words[2..] {
        let input = if word.as_str() == "-" { Vec::new() } else { decode(word.as_str()) };
        let verdict = if task == "notes" {
            flexcore::escapes(&input)
        } else {
            flexcore::sortable(&input)
        };
        line.push(if verdict == 1 { '1' } else { '0' });
    }
    println!("{line}");
}
