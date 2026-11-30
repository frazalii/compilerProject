# SmartLang Compiler Front-End
# Usage: python main.py <source_file.sl>

import sys
from lexer import tokenize, print_tokens
from syntax_parser import Parser, print_tree
from semantic import SemanticAnalyzer
from tac_generator import TACGenerator


def print_heading(title):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def print_errors(title, errors):
    print(title + " (" + str(len(errors)) + ")")
    if len(errors) == 0:
        print("  None")
    for error in errors:
        print("  " + error)


def compile_file(filename):
    try:
        file = open(filename, "r", encoding="utf-8")
        source = file.read()
        file.close()
    except OSError:
        print("Error: could not open file '" + filename + "'")
        return

    print_heading("SOURCE CODE: " + filename)
    lines = source.split("\n")
    for i in range(len(lines)):
        print(str(i + 1).rjust(3) + " | " + lines[i])

    # phase 1: lexical analysis
    tokens, lexical_errors = tokenize(source)
    print_heading("1. TOKENS")
    print_tokens(tokens)

    # phase 2: syntax analysis
    parser = Parser(tokens)
    tree = parser.parse_program()
    syntax_errors = parser.errors
    print_heading("2. PARSE TREE")
    if len(syntax_errors) > 0:
        print("(partial tree, syntax errors were found)")
    print_tree(tree)

    # phase 3: semantic analysis, only when the syntax is correct
    semantic_errors = []
    print_heading("3. SYMBOL TABLES")
    if len(syntax_errors) == 0:
        analyzer = SemanticAnalyzer()
        analyzer.analyze(tree)
        semantic_errors = analyzer.errors
        analyzer.symbol_table.print_tables()
    else:
        print("Not built because of syntax errors")

    print_heading("4. ERROR REPORT")
    print_errors("Lexical Errors", lexical_errors)
    print_errors("Syntax Errors", syntax_errors)
    if len(syntax_errors) == 0:
        print_errors("Semantic Errors", semantic_errors)
    else:
        print("Semantic Errors: not checked (fix syntax errors first)")

    # phase 4: intermediate code, only for valid programs
    print_heading("5. THREE ADDRESS CODE")
    total_errors = len(lexical_errors) + len(syntax_errors) + len(semantic_errors)
    if total_errors == 0:
        generator = TACGenerator()
        code = generator.generate(tree)
        for line in code:
            print(line)
    else:
        print("Not generated because the program has " + str(total_errors) + " error(s)")

    print_heading("RESULT")
    if total_errors == 0:
        print("Compilation successful: no errors found")
    else:
        print("Compilation failed: " + str(total_errors) + " error(s) found")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <source_file.sl>")
    else:
        compile_file(sys.argv[1])
