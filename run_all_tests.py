# Runs every .sl file in the tests folder and saves each output in the outputs folder.
# Usage: python run_all_tests.py

import os
import sys
from main import compile_file

test_folder = "tests"
output_folder = "outputs"

if not os.path.exists(output_folder):
    os.makedirs(output_folder)

for filename in sorted(os.listdir(test_folder)):
    if not filename.endswith(".sl"):
        continue

    output_name = filename.replace(".sl", ".txt")
    output_path = os.path.join(output_folder, output_name)

    # send everything printed by compile_file into the output file
    output_file = open(output_path, "w", encoding="utf-8")
    sys.stdout = output_file
    compile_file(os.path.join(test_folder, filename))
    sys.stdout = sys.__stdout__
    output_file.close()

    # read the last line (the result) to show a short summary
    output_file = open(output_path, "r", encoding="utf-8")
    lines = output_file.read().strip().split("\n")
    output_file.close()
    print(filename.ljust(35) + lines[-1])

print()
print("Full outputs saved in the '" + output_folder + "' folder")
