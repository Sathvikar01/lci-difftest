fn main() {
    let unused = 5;
    println!("built={} cfg={}", env!("LR_BUILT"), cfg!(lrcfg));
}
