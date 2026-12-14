fn main() {
    let a: Vec<String> = std::env::args().collect();
    match a.get(1).map(|s| s.as_str()) {
        Some("exit7") => std::process::exit(7),
        Some("panic") => panic!("boom"),
        Some("abort") => std::process::abort(),
        Some("crlf") => { print!("a\r\nb\n"); }
        _ => println!("ok"),
    }
}
#[cfg(test)]
mod tests {
    #[test] fn good() { assert_eq!(1 + 1, 2); }
    #[test] fn bad() { println!("NOCAPTURE-MARK"); assert_eq!(1 + 1, 3, "planted"); }
}
