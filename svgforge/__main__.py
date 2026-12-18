"""Allow `python -m svgforge`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
