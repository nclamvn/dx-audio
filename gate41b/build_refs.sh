#!/bin/bash
set -euo pipefail
root=$PWD
mkdir -p bin bo lo
if [ "$1" = brunsli ];then
 cd brunsli
 mkdir -p ../bo/include/brunsli;echo "#define BRUNSLI_EXPORT" >../bo/include/brunsli/brunsli_export.h
 for f in c/{common,dec,enc}/*.cc;do echo "$f";done |xargs -P3 -n1 bash -c 'g++ -std=c++17 -O3 -DNDEBUG -I../bo/include -Ic/include -c "$0" -o "../bo/${0//\//_}.o"'
 for n in cbrunsli dbrunsli;do g++ -O3 -std=c++17 -DNDEBUG -I../bo/include -Ic/include "c/tools/$n.cc" ../bo/*.o -lbrotlienc -lbrotlidec -lbrotlicommon -o "../bin/$n";done
else
 cd lepton
 echo "#define GIT_REVISION \"$(git rev-parse --short HEAD)\"" > ../lo/version.hh
 gcc -O3 -c dependencies/md5/md5.c -o ../lo/md5.o
 sed -n '/^lepton_SOURCES =/,/^$/p' Makefile.am |awk '$1 ~ /\.cc$/ {print $1}' | xargs -P3 -n1 bash -c 'g++ -std=c++14 -msse4.2 -O3 -DNDEBUG -fno-exceptions -fno-rtti -DDEFAULT_SINGLE_THREAD -I../lo -Idependencies -Isrc/vp8/util -Isrc/vp8/model -Isrc/vp8/decoder -Isrc/vp8/encoder -include cstdint -c "$0" -o "../lo/${0//\//_}.o"'
 g++ ../lo/*.o -lz -lbrotlienc -lbrotlidec -lbrotlicommon -pthread -o ../bin/lepton
fi
