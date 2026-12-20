set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p logs
printf '%s\n' scripts/*.py | xargs -P 4 -n1 sh -c 'python "$0" > "logs/$(basename "$0" .py).txt"'
