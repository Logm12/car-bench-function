import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

with open("car_bench_presentation.tex", "rb") as f:
    lines = f.readlines()

for idx in range(119, min(159, len(lines))):
    print(f"{idx+1}: {lines[idx].decode('utf-8', errors='ignore')}", end='')
