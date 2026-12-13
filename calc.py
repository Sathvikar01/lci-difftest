import os  # noqa: F401  (planted: unused import)


def add(a, b):
    return a + b


def mean(xs):
    # planted bug: off by one in the divisor
    return sum(xs) / (len(xs) + 1)
