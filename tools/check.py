"""Tiny checker: 'ok' passes, 'src' finds a planted problem and exits 2."""
import sys


def main(argv):
    mode = argv[1] if len(argv) > 1 else "ok"
    if mode == "ok":
        print("DIFF::check.ok=pass")
        return 0
    print("DIFF::check.src=planted-problem")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
