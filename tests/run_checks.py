import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
tests = runpy.run_path(str(Path(__file__).with_name("test_engine.py")))
for name, test in tests.items():
    if name.startswith("test_"):
        test()
        print(name, "PASS")
