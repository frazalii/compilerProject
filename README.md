# SmartLang Compiler Front-End

Compiler Construction (CS426) term project. A front-end compiler for **SmartLang**, a small C-like language, written in plain Python 3 (no external libraries).

**Input:** one SmartLang source file (`.sl`)
**Output:** tokens, parse tree, scoped symbol tables, lexical/syntax/semantic error report and Three Address Code.

## Run

```bash
python main.py tests/02_valid_full.sl
python run_all_tests.py        # runs all tests, saves outputs in outputs/
```

## Components

| File | Description |
|---|---|
| `lexer.py` | Lexical analyzer: tokens and invalid-token errors with line numbers |
| `syntax_parser.py` | Recursive descent parser: parse tree, syntax errors with panic-mode recovery |
| `symbol_table.py` | Scoped symbol table (stack of scopes) |
| `semantic.py` | Type checking, scope rules, function and return validation |
| `tac_generator.py` | Three Address Code generator |
| `main.py` | Runs all phases on one file |
| `grammar.txt` | The CFG and the precedence table |
| `STUDY_GUIDE.md` | Full explanation of the design and code, plus viva preparation |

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
