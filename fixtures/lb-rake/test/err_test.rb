require "minitest/autorun"
class ErrTest < Minitest::Test
  def test_error
    raise "TEST_ERR"
  end
  def test_skip
    skip "SKIPPED_ONE"
  end
  def test_pass
    assert true
  end
end
