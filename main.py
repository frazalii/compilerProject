import os
import sys
from lexer import tokenize, print_tokens
from syntax_parser import parse, print_tree
from semantic import analyze
from symbol_table import print_tables
from tac_generator import generate


def heading(title):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def show_errors(title, errs):
    print(title + " (" + str(len(errs)) + ")")
    if len(errs) == 0:
        print("  None")
    for e in errs:
        print("  " + e)


def compile_file(filename):
    if not os.path.isfile(filename):
        print("Error: could not open file '" + filename + "'")
        return

    f = open(filename, "r", encoding="utf-8-sig")  # utf-8-sig removes the BOM that some windows editors add
    try:
        src = f.read()
    except UnicodeDecodeError:
        print("Error: '" + filename + "' is not a UTF-8 text file")
        return
    finally:
        f.close()

    heading("SOURCE CODE: " + filename)
    lines = src.split("\n")
    for i in range(len(lines)):
        print(str(i + 1).rjust(3) + " | " + lines[i])

    tokens, lex_errors = tokenize(src)
    heading("1. TOKENS")
    print_tokens(tokens)

    tree, syn_errors = parse(tokens)
    heading("2. PARSE TREE")
    if len(syn_errors) > 0:
        print("(partial tree, syntax errors were found)")
    print_tree(tree)

    # semantic analysis needs a clean token list and a complete tree:
    # a dropped invalid token (like the _ in _a) could cause fake semantic errors
    sem_errors = []
    heading("3. SYMBOL TABLES")
    if len(syn_errors) > 0:
        print("Not built because of syntax errors")
    elif len(lex_errors) > 0:
        print("Not built because of lexical errors")
    else:
        sem_errors = analyze(tree)
        print_tables()

    heading("4. ERROR REPORT")
    show_errors("Lexical Errors", lex_errors)
    show_errors("Syntax Errors", syn_errors)
    if len(syn_errors) > 0:
        print("Semantic Errors: not checked (fix syntax errors first)")
    elif len(lex_errors) > 0:
        print("Semantic Errors: not checked (fix lexical errors first)")
    else:
        show_errors("Semantic Errors", sem_errors)

    total = len(lex_errors) + len(syn_errors) + len(sem_errors)
    heading("5. THREE ADDRESS CODE")
    if total == 0:
        for line in generate(tree):
            print(line)
    else:
        print("Not generated because the program has " + str(total) + " error(s)")

    heading("RESULT")
    if total == 0:
        print("Compilation successful: no errors found")
    else:
        print("Compilation failed: " + str(total) + " error(s) found")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <source_file.sl>")
    else:
        compile_file(sys.argv[1])
