from __future__ import annotations

import runpy
import sys
from pathlib import Path


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker-script":
        script = Path(sys.argv[2])
        if str(script.parent) not in sys.path:
            sys.path.insert(0, str(script.parent))
        sys.argv = [str(script), *sys.argv[3:]]
        runpy.run_path(str(script), run_name="__main__")
        raise SystemExit(0)
    from alas_classic import main
    raise SystemExit(main())
