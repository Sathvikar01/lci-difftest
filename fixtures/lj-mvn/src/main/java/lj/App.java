package lj;
public class App {
  public static int add(int a, int b) { return a + b; }
  public static void main(String[] args) {
    System.out.println("DIFF::app_args=" + args.length + ":" + String.join("|", args));
    if (args.length > 0 && args[0].equals("fail")) System.exit(3);
  }
}
