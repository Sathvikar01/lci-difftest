fn main() {
    println!("cargo:warning=planted build warning");
    println!("cargo:rustc-env=LR_BUILT=yes");
    println!("cargo:rustc-cfg=lrcfg");
    println!("cargo:rerun-if-changed=build.rs");
}
