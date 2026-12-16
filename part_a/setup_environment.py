"""Create a separate course-project kernel without changing the lab environments."""
from pathlib import Path
import argparse
import subprocess
import sys
import venv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cpu', action='store_true', help='CPU preprocessing and validation only')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if not (3, 10) <= sys.version_info[:2] <= (3, 12):
        raise RuntimeError('Use Python 3.10, 3.11, or 3.12 to create this environment.')
    destination = root / '.venv'
    if not (destination / 'bin/python').exists():
        venv.EnvBuilder(with_pip=True).create(destination)
    python = str(destination / 'bin/python')
    subprocess.run([python, '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
    index = 'https://download.pytorch.org/whl/' + ('cpu' if args.cpu else 'cu121')
    subprocess.run([python, '-m', 'pip', 'install', 'torch==2.5.1', 'torchvision==0.20.1',
                    '--index-url', index], check=True)
    subprocess.run([python, '-m', 'pip', 'install', '-r', str(root / 'requirements.txt')], check=True)
    subprocess.run([python, '-m', 'pip', 'check'], check=True)
    subprocess.run([python, '-m', 'ipykernel', 'install', '--user', '--name', 'rocktnet-parta',
                    '--display-name', 'RoCktNet Part A (Python)'], check=True)
    print('\nEnvironment ready. Select the kernel named RoCktNet Part A (Python).')
    print('Interpreter:', python)


if __name__ == '__main__':
    main()
