//! Unproved command-line wrapper around the proved decisions.
//!   oracle step PHASE BAD QUIET EV   -> "ACTION PHASE BAD QUIET"
//!   oracle account N LAST            -> 1 or 0
//!   oracle amount C                  -> 1 or 0

fn num(words: &Vec<String>, i: usize) -> usize {
    let mut n: usize = 0;
    for &c in words[i].as_str().as_bytes() {
        if c < b'0' || c > b'9' {
            panic!("not a number")
        }
        n = n * 10 + (c - b'0') as usize;
    }
    n
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let task = words[1].as_str();
    if task == "step" {
        let phase = num(&words, 2);
        let bad = num(&words, 3);
        let quiet = num(&words, 4);
        let ev = num(&words, 5) as u8;
        let a = vbt3::action(phase, bad, quiet, ev);
        let p = vbt3::next(phase, bad, quiet, ev);
        let b = vbt3::nextbad(phase, bad, ev);
        let q = vbt3::nextquiet(phase, quiet, ev);
        println!("{a} {p} {b} {q}");
    } else if task == "account" {
        let r = vbt3::validaccount(num(&words, 2), num(&words, 3));
        println!("{r}");
    } else {
        let r = vbt3::validamount(num(&words, 2));
        println!("{r}");
    }
}
