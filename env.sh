# Source from bench after setting up the sibling venv and checkout
export HOME=$(realpath ../home) PATH=$(realpath ../venv/bin):$PATH PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH=$(realpath ../grim/tools/GHOST):$(realpath ../grim)
