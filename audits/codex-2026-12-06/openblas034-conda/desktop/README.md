# Full application dependency resolution

The unmodified requirements.txt at b541b71 pins the desktop application and scientific packages. Both research locks cover those same versions on x86-64 Windows and Linux, including the Windows-only pywin32 dependency. The Linux GUI wheels require glibc 2.34 or newer. The scientific stack uses conda-forge packages, while GUI/runtime packages unavailable at these exact versions on conda-forge are supplied by their official PyPI wheels. Pixi resolves the whole environment together.

The 3.11 and 3.13 directories are alternate interpreter locks. Resolving these desktop locks does not test application launch or replace the numerical job qualification. The job environment and field references are one directory above.
