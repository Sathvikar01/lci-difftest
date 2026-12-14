public class Broken {
    public static void main(String[] args) {
        // Planted compile error: missing semicolon and wrong type.
        int x = "text"
        System.out.println(x);
    }
}
