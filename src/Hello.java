public class Hello {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 1; i <= 10; i++) {
            sum += i;
        }
        System.out.println("DIFF::hello_sum=" + sum);
        System.out.println("DIFF::hello_feature=" + Runtime.version().feature());
    }
}
