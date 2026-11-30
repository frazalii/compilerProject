import os
import sys
from main import compile_file

os.chdir(os.path.dirname(os.path.abspath(__file__)))
if not os.path.exists("outputs"):
    os.makedirs("outputs")

for name in sorted(os.listdir("tests")):
    if not name.endswith(".sl"):
        continue

    out_path = os.path.join("outputs", name.replace(".sl", ".txt"))
    f = open(out_path, "w", encoding="utf-8")
    sys.stdout = f
    compile_file(os.path.join("tests", name))
    sys.stdout = sys.__stdout__
    f.close()

    f = open(out_path, "r", encoding="utf-8")
    res = f.read().strip().split("\n")
    f.close()
    print(name.ljust(35) + res[-1])

print()
print("Full outputs saved in the outputs folder")
