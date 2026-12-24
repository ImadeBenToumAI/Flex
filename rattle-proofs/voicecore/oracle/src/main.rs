//! Command-line wrapper around the proved voice-bot machine. This file is not proved: it only
//! reads decimal arguments, calls the proved functions with the state before the event, and prints.
//!
//!   oracle step <phase> <bad> <quiet> <event>   prints: <action> <phase> <bad> <quiet>
//!   oracle account <first eight digits as a number> <last two digits as a number>   prints 1 or 0
//!   oracle amount <cents>   prints 1 or 0

fn number(text: &str) -> usize {
    text.parse::<usize>().expect("not a number")
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    let task = words[1].as_str();
    if task == "step" {
        let phase = number(words[2].as_str());
        let bad = number(words[3].as_str());
        let quiet = number(words[4].as_str());
        let event = number(words[5].as_str());
        if event > 11 {
            panic!("not an event");
        }
        let ev = event as u8;
        let action = voicecore::action(phase, bad, quiet, ev);
        let next = voicecore::next(phase, bad, quiet, ev);
        let nextbad = voicecore::nextbad(phase, bad, ev);
        let nextquiet = voicecore::nextquiet(phase, quiet, ev);
        println!("{action} {next} {nextbad} {nextquiet}");
    } else if task == "account" {
        println!("{}", voicecore::validaccount(number(words[2].as_str()), number(words[3].as_str())));
    } else {
        println!("{}", voicecore::validamount(number(words[2].as_str())));
    }
}
