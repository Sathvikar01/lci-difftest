package lj;
public class App {
  public static void main(String[] args) {
    System.out.println("DIFF::app_args=" + args.length + ":" + String.join("|", args));
    System.out.println("DIFF::app_cwd_has_dir=" + new java.io.File("data.txt").exists());
    if (args.length > 0 && args[0].equals("fail")) { System.err.println("failing on purpose"); System.exit(3); }
  }
}
