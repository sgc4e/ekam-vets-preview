#!/bin/bash
# ./push-file.sh <dist-relative-path>  (fallback when deploy.sh rsync drops; run after python3 build.py ekamvets.com)
#: upload one file to Hostinger in 1500-byte chunks, atomic swap after size check
f="$1"; R=domains/ekamvets.com/public_html
K(){ for t in 1 2 3 4; do out=$(ssh -n -i ~/.ssh/wearec4e_hostinger -p 65002 u716426288@145.79.210.56 "$1" 2>/dev/null) && { echo "$out"; return 0; }; sleep 3; done; return 1; }
size=$(wc -c < "dist/$f" | tr -d ' ')
b64=$(gzip -9c "dist/$f" | base64 | tr -d '\n')
tmp="$R/.up.$$"
K "rm -f $tmp.*" >/dev/null
i=0; for ((o=0; o<${#b64}; o+=1500)); do c=${b64:o:1500}; i=$((i+1))
  r=$(K "printf %s '$c' > $tmp.$i && wc -c < $tmp.$i" | tr -d ' ')
  [ "$r" = "${#c}" ] || { echo "FAIL chunk $i of $f"; exit 1; }
done
parts=$(seq -f "$tmp.%g" 1 $i | tr '\n' ' ')
K "cat $parts | base64 -d | gunzip > $tmp.out && [ \$(wc -c < $tmp.out) -eq $size ] && mv $tmp.out $R/$f && rm -f $parts && echo OK" | grep -q OK && echo "OK $f ($i chunks)" || echo "FAIL assemble $f"
