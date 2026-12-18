import runpy
import sys
from pathlib import Path

RUNNER = Path(__file__).with_name('qwen3_native_narrate_01.py')
sys.argv[0] = str(RUNNER)
runpy.run_path(str(RUNNER), run_name='__main__')
