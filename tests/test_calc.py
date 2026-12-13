import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import calc


def test_add():
    assert calc.add(2, 3) == 5


def test_mean():
    assert calc.mean([2, 4, 6]) == 4
