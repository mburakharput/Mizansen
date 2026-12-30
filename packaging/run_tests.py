from pathlib import Path
import subprocess,sys,os,tempfile
ROOT=Path(__file__).resolve().parents[1]
# Existing GUI modules create QApplication at import time. Run files in separate
# processes, with an empty private data directory and no live user archives.
for test in sorted((ROOT/'tests').rglob('test_*.py')):
    with tempfile.TemporaryDirectory(prefix='mizansen-ci-') as data:
        env=dict(os.environ,MIZANSEN_DATA_DIR=data,QT_QPA_PLATFORM='offscreen',PYTHONUTF8='1',PYTHONPATH=str(ROOT))
        result=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(test.parent),'-t',str(ROOT),'-p',test.name,'-v'],cwd=ROOT,env=env,timeout=180)
        if result.returncode:raise SystemExit(result.returncode)
