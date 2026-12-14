fn main() {
    println!("lrbin hello");
    if std::env::args().nth(1).as_deref() == Some("bt") {
        let v: Vec<i32> = vec![];
        let _ = v[3];
    }
}
