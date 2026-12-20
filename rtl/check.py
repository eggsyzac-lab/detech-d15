"""Offline optional tool entry point. Run python rtl/check.py from the root."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def call(*args):
    print('+', *args, flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    (ROOT / 'build').mkdir(exist_ok=True)
    call(sys.executable, '-m', 'd15', 'export', '--out', 'build/vectors.txt',
         '--seed', '42', '--count', '10000')
    dut = 'rtl/d15_admit.sv'
    if shutil.which('verilator'):
        call('verilator', '--lint-only', '-Wall', dut)
    else:
        print('SKIP Verilator lint')
    if shutil.which('iverilog') and shutil.which('vvp'):
        ivl = os.environ.get('IVL_ROOT')
        compile_flags = ['-B', ivl] if ivl else []
        run_flags = ['-M', '-'] if ivl else []
        call('iverilog', *compile_flags, '-g2012', '-Wall', '-s', 'tb_d15_admit', '-o', 'build/d15.vvp',
             dut, 'verification/tb_d15_admit.sv')
        call('vvp', *run_flags, 'build/d15.vvp', '+VECTORS=build/vectors.txt')
    else:
        print('SKIP Icarus simulation')
    yosys = 'yosys' if shutil.which('yosys') else 'yowasp-yosys'
    if shutil.which(yosys):
        if yosys == 'yowasp-yosys':
            os.environ.setdefault('YOWASP_MOUNT', '/=.')
        call(yosys, '-s', 'rtl/synth.ys')
        call(yosys, '-s', 'verification/formal.ys')
    else:
        print('SKIP Yosys synthesis and bounded checks')


if __name__ == '__main__':
    main()
