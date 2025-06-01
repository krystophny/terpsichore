#!/bin/sh
cd ../../srcs
make clean
make
cd ../tests/QAS3_fx_cur_bench_n1
rm -f tpr16_dat_pvi tpr16_dat_wall
cp ../../QAS3_fx_benchmark/fort.18 .
../../srcs/tpr_ap.x <  ../../QAS3_fx_benchmark/QAS3_fx_cur_bench_n1.data > QAS3_fx_cur_bench_n1.out
echo "diff -b out_QAS3_fx_cur_bench_n1.out QAS3_fx_cur_bench_n1.out_reference"
diff -b QAS3_fx_cur_bench_n1.out QAS3_fx_cur_bench_n1.out_reference
