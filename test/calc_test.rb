require "minitest/autorun"
require "calc"

class CalcTest < Minitest::Test
  def test_add
    assert_equal 5, Calc.add(2, 3)
  end

  def test_mul
    assert_equal 6, Calc.mul(2, 3)
  end
end
