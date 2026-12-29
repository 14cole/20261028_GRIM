# GHOST independent investigation 2

Use only GRIM commit fa05ec33a64eaa92e19c48f14e9de294d378a9a5 and its requirements. No package in this branch is part of GRIM. This branch starts from an empty repository. The working directories grim, bench, home and venv are siblings. In their parent on Linux run

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
cd bench
```

Python 3.12, 4 shared logical CPUs of quota, 16 GiB cgroup. No timing claims on this machine. For details, scripts and limitations see [2-D Automatic and subtraction](plane/README.md), [round bodies](round/README.md), [weak fields](weak/README.md), [slanted incidence](oblique/README.md), [model selection](layers/README.md), [mutation results](mutations/README.md), [reference fixtures](fixtures/README.md), [groove reference](groove/README.md), and [FMM sampling](sampling/README.md). Each experiment has its own scope. Every dB comparison is at the stated angle and uses the unfloored physical amplitude unless noted.
