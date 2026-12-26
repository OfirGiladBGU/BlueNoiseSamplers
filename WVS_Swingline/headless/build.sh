#!/bin/bash
# Build the headless Swingline binary (swingline_headless) next to this script.
# Needs gcc and the EGL / OpenGL headers (EGL/egl.h, EGL/eglext.h, GL/glcorearb.h):
#   - system packages (Debian/Ubuntu: libegl-dev libgl-dev; RHEL/Rocky: mesa-libEGL-devel mesa-libGL-devel), or
#   - the conda environment of ../scripts/swingline_environment.yml (activate it first), or
#   - any prefix holding them: SWINGLINE_GL_PREFIX=/path/to/prefix ./build.sh
# The binary links against the system libEGL / libGL at run time, which is what reaches the GPU driver.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
P="${SWINGLINE_GL_PREFIX:-$CONDA_PREFIX}"
INC=""; LIB=""
if [ -n "$P" ] && [ -f "$P/include/GL/glcorearb.h" ]; then INC="-I$P/include"; LIB="-L$P/lib"; fi
gcc -O2 -w -I"$HERE/../code" $INC "$HERE/swingline_headless.c" -o "$HERE/swingline_headless" $LIB -lEGL -lGL -lm
echo "built $HERE/swingline_headless"
