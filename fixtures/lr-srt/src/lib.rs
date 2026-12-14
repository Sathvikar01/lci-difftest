pub fn f() -> i32 {
    let unused = 1;
    2
}
#[test] fn t() { assert_eq!(f(), 2); }
