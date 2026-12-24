//! Command-line wrapper around the proved functions. This file is not proved:
//! it only reads numbers and prints results.
//!
//!   oracle step PHASE BAD QUIET EV   prints "ACTION PHASE BAD QUIET"
//!   oracle account N LAST            prints 1 or 0
//!   oracle amount C                  prints 1 or 0

fn number(text: &str) -> usize {
    let mut value: usize = 0;
    if text.is_empty() {
        panic!("not a number")
    }
    for c in text.bytes() {
        if c < b'0' || c > b'9' {
            panic!("not a number")
        }
        value = value * 10 + (c - b'0') as usize;
    }
    value
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let command = words[1].as_str();
    if command == "step" {
        let phase = number(words[2].as_str());
        let bad = number(words[3].as_str());
        let quiet = number(words[4].as_str());
        let given = number(words[5].as_str());
        // Every number above 11 is no event at all, so 255 stands for those that don't fit a byte.
        let ev = if given > 255 { 255u8 } else { given as u8 };
        let action = vbt2::action(phase, bad, quiet, ev);
        let next = vbt2::next(phase, bad, quiet, ev);
        let nextbad = vbt2::nextbad(phase, bad, ev);
        let nextquiet = vbt2::nextquiet(phase, quiet, ev);
        println!("{action} {next} {nextbad} {nextquiet}");
    } else if command == "account" {
        println!("{}", vbt2::validaccount(number(words[2].as_str()), number(words[3].as_str())));
    } else if command == "amount" {
        println!("{}", vbt2::validamount(number(words[2].as_str())));
    } else {
        panic!("unknown command")
    }
}
