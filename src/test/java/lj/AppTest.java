package lj;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class AppTest {
  @Test void adds() { assertEquals(3, App.add(1, 2)); }
  @Test void adds2() { assertEquals(0, App.add(0, 0)); }
  @Test void planted() { assertTrue(System.getProperty("lj.fail", "").isEmpty(), "planted failure"); }
}
