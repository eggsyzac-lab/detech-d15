"""Exercise two intentionally wrong datapaths in temporary isolated directories."""
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = {
    'release_on_seven': ('if state.cool == 7:', 'if state.cool == 6:'),
    'wrapped_deadline_difference': ('x.D - later if x.D > later else 0',
                                    '(x.D - later) & 0xffffffff'),
}


def main():
    original = (ROOT/'d15/controller.py').read_text(encoding='utf-8')
    for name, pair in [('baseline', None), *MUTANTS.items()]:
        code = original
        if pair:
            if original.count(pair[0]) != 1:
                raise RuntimeError(f'{name} needs a new injection site')
            code = original.replace(*pair)
        with tempfile.TemporaryDirectory(prefix='d15 tests ') as folder:
            tmp = Path(folder)
            for sub in ('tests','data','d15'):
                (tmp/sub).mkdir()
            for rel in ('tests/test_controller.py','data/controller-vectors.csv'):
                copyfile(ROOT/rel, tmp/rel)
            (tmp/'d15/__init__.py').touch()
            (tmp/'d15/controller.py').write_text(code, encoding='utf-8')
            # -E prevents an inherited PYTHONPATH selecting production code.
            run = subprocess.run([sys.executable,'-E','-B','-m','unittest','discover',
                                  '-s','tests','-v'], cwd=tmp, capture_output=True, text=True)
            failures = [line.split()[1] for line in run.stderr.splitlines()
                        if line.startswith('FAIL: ')]
            if ('ERROR' in run.stderr or bool(run.returncode) != bool(pair) or
                    bool(failures) != bool(pair) or 'Ran 5 tests' not in run.stderr):
                raise RuntimeError(run.stderr)
            print(name, 'DETECTED' if pair else 'PASS', ', '.join(failures))
            for line in run.stderr.splitlines():
                if 'seed=' in line and 'step=' in line and 'AssertionError' in line:
                    print(' ', line.split('prior=')[0].strip())


if __name__ == '__main__':
    main()
