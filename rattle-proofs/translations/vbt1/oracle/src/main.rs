//! Command-line wrapper around the proved machine. This file is not proved:
//! it only reads decimal arguments and prints the answers.
//!
//!   oracle step PHASE BAD QUIET EV   prints "ACTION PHASE BAD QUIET" (the action, then the state after)
//!   oracle account N LAST            prints 1 or 0
//!   oracle amount C                  prints 1 or 0

fn number(text: &str) -> usize {
    let mut n: usize = 0;
    for &c in text.as_bytes() {
        if c < b'0' || c > b'9' {
            panic!("not a number")
        }
        n = n * 10 + ((c - b'0') as usize);
    }
    n
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let task = words[1].as_str();
    if task == "step" {
        let phase = number(words[2].as_str());
        let bad = number(words[3].as_str());
        let quiet = number(words[4].as_str());
        let e = number(words[5].as_str());
        let ev: u8 = if e > 255 { 255 } else { e as u8 };
        let a = vbt1::action(phase, bad, quiet, ev);
        let p = vbt1::next(phase, bad, quiet, ev);
        let b = vbt1::nextbad(phase, bad, ev);
        let q = vbt1::nextquiet(phase, quiet, ev);
        println!("{a} {p} {b} {q}");
    } else if task == "account" {
        let v = vbt1::validaccount(number(words[2].as_str()), number(words[3].as_str()));
        println!("{v}");
    } else {
        let v = vbt1::validamount(number(words[2].as_str()));
        println!("{v}");
    }
}
