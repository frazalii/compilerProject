# SmartLang Compiler Front-End

Compiler Construction (CS426) term project. A front-end compiler for **SmartLang**, a small C-like language, written in plain Python 3 (no external libraries).

**Input:** one SmartLang source file (`.sl`)
**Output:** tokens, parse tree, scoped symbol tables, lexical/syntax/semantic error report and Three Address Code.

## Run

Python 3.6 or newer, nothing to install.

```bash
python main.py tests/02_valid_full.sl
python run_all_tests.py        # runs all tests, saves outputs in outputs/
```

## Folder structure

```
SmartLang_Compiler/
|-- lexer.py              lexical analyzer
|-- syntax_parser.py      recursive descent parser (parse tree + error recovery)
|-- symbol_table.py       scoped symbol table
|-- semantic.py           semantic analyzer (types, scopes, functions)
|-- tac_generator.py      three address code generator
|-- main.py               driver: runs all phases on one file
|-- run_all_tests.py      runs every test program and saves the outputs
|-- grammar.txt           complete CFG and precedence table
|-- README.md
|-- tests/                8 SmartLang test programs (3 valid, 5 with errors)
|-- outputs/              saved output of every test program
`-- report/
    |-- SmartLang_Technical_Report.docx          technical report (Word)
    |-- SmartLang_Technical_Report_preview.pdf   PDF preview of the report
    `-- diagrams/                                 figures used in the report
```

## Test programs

| File | Shows | Result |
|---|---|---|
| `01_valid_basic.sl` | types, constants, precedence, logical operators | 0 errors, TAC |
| `02_valid_full.sl` | functions, recursion, if / else-if / else, while, nested scopes | 0 errors, TAC |
| `03_error_lexical.sl` | invalid tokens with line numbers | 6 lexical errors |
| `04_error_syntax.sl` | syntax errors with recovery | 8 syntax errors |
| `05_error_semantic_types.sl` | type checking | 10 semantic errors |
| `06_error_semantic_scope.sl` | undeclared, redeclared, constants, scope | 6 semantic errors |
| `07_error_semantic_functions.sl` | return types, argument count and types | 11 semantic errors |
| `08_valid_edge_cases.sl` | shadowing, int to float, returns in if-else | 0 errors, TAC |

## SmartLang example

```c
int factorial(int n) {
    int result = 1;
    if (n > 1) {
        result = n * factorial(n - 1);
    }
    return result;
}

int main() {
    int i = 0;
    while (i < 5) {
        i = i + 1;
    }
    return factorial(i);
}
```

Supported: `int float char bool const`, `+ - * / %`, `< > <= >= == !=`, `&& || !`, `if / else if / else`, `while`, functions with parameters, calls and recursion, and `//` comments.

## References

The design follows standard textbook techniques:

- A. V. Aho, M. S. Lam, R. Sethi, J. D. Ullman, *Compilers: Principles, Techniques, and Tools*, 2nd ed. (chapter 4: recursive descent parsing and removing left recursion; chapter 6: three address code)
- R. Nystrom, *Crafting Interpreters* (recursive descent parser and panic-mode error recovery with `synchronize()`)
