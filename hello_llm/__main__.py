"""让 `python -m hello_llm` 能直接跑起来。"""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
