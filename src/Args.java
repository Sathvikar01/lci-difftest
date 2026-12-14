public class Args { public static void main(String[] a){
  StringBuilder sb = new StringBuilder("DIFF::n=" + a.length + "\n");
  for (int i = 0; i < a.length; i++) {
    StringBuilder cps = new StringBuilder();
    a[i].codePoints().forEach(c -> cps.append(Integer.toHexString(c)).append(','));
    sb.append("DIFF::arg" + i + "=" + cps + "\n");
  }
  System.out.print(sb);
} }
