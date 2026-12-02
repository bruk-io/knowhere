"""Parse the settings without starting anything. Prints every problem and exits non-zero."""

import os
import sys

from app import parse_settings


def main() -> int:
    try:
        parse_settings(os.environ)
    except ValueError as problems:
        print(problems, file=sys.stderr)
        return 1
    print("configuration ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
