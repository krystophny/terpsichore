#!/bin/sh
# Copyright 2025 SPC-EPFL
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ----------------------------------------------------------------------

cd ../../srcs
make clean
make
cd ../tests/QAS3_fx_cur_bench_n1
rm -f tpr16_dat_pvi tpr16_dat_wall
cp ../../QAS3_fx_benchmark/fort.18 .
../../srcs/tpr_ap.x <  ../../QAS3_fx_benchmark/QAS3_fx_cur_bench_n1.data > QAS3_fx_cur_bench_n1.out
libso3=`ldd ../../srcs/tpr_ap.x  | grep libgfortran.so.3 | wc -l`
echo $libso3
if [ $libso3 -ge 1 ]
then
    # output seems fixed to all digits in older linux version as lac8, lac9
    echo "diff -b QAS3_fx_cur_bench_n1.out QAS3_fx_cur_bench_n1.out_reference # should yield only timings if with libgfortran.so.3"
    diff -b QAS3_fx_cur_bench_n1.out QAS3_fx_cur_bench_n1.out_reference
else
    # output different  at 1e-12 or so in consecutive runs, so check only main results
    sed -n '365,367p' QAS3_fx_cur_bench_n1.out > titi_out
    sed -n '941,981p' QAS3_fx_cur_bench_n1.out >> titi_out
    sed -n '365,367p' QAS3_fx_cur_bench_n1.out_reference > titi_out_reference
    sed -n '941,981p' QAS3_fx_cur_bench_n1.out_reference >> titi_out_reference
    echo "diff -b titi_out  titi_out_reference"
    diff -b titi_out  titi_out_reference
fi
