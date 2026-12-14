"""Tiny app: needs APP_MODE (set by the configure step with ::set-env::)."""
import os
import sys


def mode():
    return os.environ.get("APP_MODE", "")


def add(a, b):
    return a + b


if __name__ == "__main__":
    if mode() != "release":
        print("APP_MODE is %r, want 'release'" % mode())
        sys.exit(3)
    print("ok", add(2, 3))
