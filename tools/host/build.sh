#!/bin/sh
# Builds jsfxhost (the JSFX test host) into tools/host/bin/. Needs g++.
set -e
cd "$(dirname "$0")"
mkdir -p bin obj
for f in nseel-compiler nseel-eval nseel-ram nseel-yylex nseel-cfunc nseel-caltab nseel-lextab; do
  [ obj/$f.o -nt WDL/eel2/$f.c ] || gcc -O2 -w -DEEL_TARGET_PORTABLE -c WDL/eel2/$f.c -o obj/$f.o
done
[ obj/fft.o -nt WDL/fft.c ] || gcc -O2 -w -DWDL_FFT_REALSIZE=8 -c WDL/fft.c -o obj/fft.o
g++ -O2 -w -DEEL_TARGET_PORTABLE -DWDL_FFT_REALSIZE=8 -I. jsfxhost.cpp obj/*.o -o bin/jsfxhost -lm -lpthread
