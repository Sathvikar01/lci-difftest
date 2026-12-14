public class Props { public static void main(String[] a){
 for (String k : new String[]{"file.encoding","native.encoding","stdout.encoding","stderr.encoding","sun.jnu.encoding","file.separator","path.separator","line.separator","java.vendor","java.specification.version","java.vm.name","os.name","lj.x"}) {
  String v = System.getProperty(k); System.out.println("DIFF::prop_" + k + "=" + (v==null?"null":v.replace("\r","CR").replace("\n","LF"))); }
 System.out.println("DIFF::env_X=" + System.getenv("LJ_X"));
 System.out.println("DIFF::home_eq=" + System.getProperty("java.home").replace('\\','/').equalsIgnoreCase(System.getenv("JAVA_HOME").replace('\\','/')));
 System.out.println("DIFF::cp=" + System.getProperty("java.class.path").replace('\\','/'));
} }
