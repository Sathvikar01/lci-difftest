def add(a, b):
    return a + b


def mean(xs):
    # planted bug: integer division
    return sum(xs) // len(xs)
