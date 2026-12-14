pub fn g()->i32{1}
#[test] fn tb(){assert_eq!(g(),1);}
#[test] #[ignore] fn tb2(){panic!()}
