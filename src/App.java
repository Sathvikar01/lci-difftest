public class App {
    static int add(int a, int b) {
        return a + b;
    }

    public static void main(String[] args) {
        String mode = args.length > 0 ? args[0] : "ok";
        System.out.println("DIFF::java_feature=" + Runtime.version().feature());
        System.out.println("DIFF::java_ci=" + System.getenv().getOrDefault("CI", "unset"));
        System.out.println("DIFF::java_home_set=" + (System.getenv("JAVA_HOME") != null));
        System.out.println("DIFF::file_encoding=" + System.getProperty("file.encoding"));
        System.out.println("DIFF::line_sep_len=" + System.lineSeparator().length());
        if (mode.equals("test")) {
            // Planted bug: expects 5 from add(2, 2).
            int got = add(2, 2);
            if (got != 5) {
                System.err.println("FAIL: add(2,2) = " + got);
                System.exit(3);
            }
        }
        if (mode.equals("throw")) {
            throw new IllegalStateException("planted exception");
        }
    }
}
