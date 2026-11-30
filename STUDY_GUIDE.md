# SmartLang Compiler: Study Guide

Is guide ko order mein parhein. Har section ek file explain karta hai: **kya hai, kyun hai, kaise kaam karta hai**, ek dry run ke saath, aur end mein viva questions.

---

## 0. How to run

```bash
python main.py tests/02_valid_full.sl      # one file
python run_all_tests.py                    # all tests, outputs saved in outputs/
```

Only Python 3 is needed. No external libraries are used.

### Project files

| File | Phase | Kaam |
|---|---|---|
| `lexer.py` | 1. Lexical | Characters → tokens, invalid tokens report |
| `grammar.txt` | — | Our CFG, precedence table |
| `syntax_parser.py` | 2. Syntax | Tokens → parse tree, syntax errors + recovery |
| `symbol_table.py` | (shared) | Scope stack, insert, lookup |
| `semantic.py` | 3. Semantic | Type checking, scope, function checks |
| `tac_generator.py` | 4. ICG | Parse tree → Three Address Code |
| `main.py` | Driver | Reads the file, runs all phases, prints the output |
| `run_all_tests.py` | Testing | Runs every test file, saves outputs |
| `tests/*.sl` | Testing | 2 valid + 5 invalid programs |
| `outputs/*.txt` | Results | Saved output of each test (for the report) |

> File ka naam `syntax_parser.py` hai, `parser.py` nahi, kyun ke purane Python versions mein `parser` naam ka built-in module hota hai jo humari file ki jagah import ho sakta tha.

---

## 1. Final language design decisions

| # | Decision | Reason (viva mein yehi bolna) |
|---|---|---|
| 1 | Data types: `int`, `float`, `char`, `bool` | Required by the PDF |
| 2 | Only `while` loop. `for` is a keyword but gives a syntax error "use while" | PDF says "for OR while". The while loop is simpler |
| 3 | No cast syntax. `int → float` is allowed (widening), `float → int` is an error | PDF says "float to int without cast" is an error. We have no cast, so it is always an error |
| 4 | No `void`. Every function returns a value and its **last statement must be `return`** | `void` is not in the keyword list, and the PDF says "statements ending on return" |
| 5 | Relational operators: `< > <= >= == !=`. Logical operators: `&& \|\| !` | Standard C-style operators |
| 6 | A program is a list of global variables, constants and functions. if/while/assignment go only inside functions. No `main` is required | Keeps the grammar simple |
| 7 | A function must be declared before it is called. Recursion is allowed | Single pass. The function is added to the symbol table before its body is checked |
| 8 | `//` single-line comments | Makes test files readable |
| 9 | Arithmetic only on int/float, `%` only on int, `&& \|\| !` only on bool, `== !=` on any matching types, `if`/`while` conditions must be bool | Strict type checking, which shows more semantic checks |
| 10 | Parameters and the function body share one scope. Every `{ }` block inside it creates a new scope. An inner scope may shadow an outer name | Same as C |
| 11 | A `const` must be initialized and can never be assigned again | Standard constant behavior |
| 12 | Semantic analysis runs only if there are 0 syntax errors. TAC is generated only if there are 0 errors in total | A broken tree would cause fake semantic errors. The PDF says TAC is "for valid programs" |
| 13 | A char literal is exactly one character, e.g. `'a'`. No escape sequences like `'\n'` | Simplicity (stated as a limitation) |

---

## 2. Big picture: the pipeline

```
 source.sl (text)
     |
     v
 [ lexer.py ]  tokenize(source)  --------> lexical errors
     |  tokens (list of dicts)
     v
 [ syntax_parser.py ]  Parser(tokens).parse_program()  ---> syntax errors
     |  parse tree (Node objects)
     v
 [ semantic.py ]  SemanticAnalyzer().analyze(tree)  ------> semantic errors
     |  uses symbol_table.py           ----> symbol tables printed
     v
 [ tac_generator.py ]  TACGenerator().generate(tree)
     |
     v
 Three Address Code (list of strings)
```

`main.py` sab ko is order mein call karta hai. **Har phase ka output agle phase ka input hai.**

---

## 3. Lexical Analyzer (`lexer.py`)

### Kya hai?
Lexer source code ko **character by character** parhta hai aur meaningful words, yani **tokens**, banata hai. Example: `int x = 5;` becomes 5 tokens.

- **Lexeme** = the actual text (`x`, `5`, `==`)
- **Token** = category + lexeme + line. We store it as a dict:
  `{"type": "IDENTIFIER", "value": "x", "line": 3}`

### Token categories

| Type | Examples |
|---|---|
| KEYWORD | int float char bool const if else for while return true false |
| IDENTIFIER | x, total, getGrade (a letter or `_`, then letters, digits, `_`) |
| INT_LITERAL | 10, 0 |
| FLOAT_LITERAL | 3.14 (digits.digits) |
| CHAR_LITERAL | 'A' |
| OPERATOR | + - * / % = == != < > <= >= && \|\| ! |
| DELIMITER | ( ) { } ; , |
| EOF | added at the end so the parser knows where to stop |

`true`/`false` are KEYWORD tokens, because the PDF lists them as keywords. The parser turns them into `BOOL_LITERAL` nodes.

### Main loop (`tokenize`)
One `while i < len(source)` loop. It looks at the current character `ch` and decides:

| If `ch` is... | Action |
|---|---|
| `\n` | `line_num += 1` (this is how we track line numbers) |
| space/tab | skip |
| `//` | skip till end of line (comment) |
| letter or `_` | read the whole word → keyword or identifier |
| digit | `read_number()` |
| `'` | `read_char()` |
| a 2-char operator (`==`, `<=`, `&&` ...) | one token, `i += 2` |
| a 1-char operator / delimiter | one token |
| anything else (`@`, `#`, `$`) | **invalid token error**, skip it |

**Why are 2-char operators checked first?** Otherwise `==` would become two `=` tokens. This is called the **longest match** (maximal munch) rule.

**`read_number` trick:** it reads digits, letters and dots together. So `2count` and `3.14.5` become one lexeme, which is then checked:
- all digits → INT
- exactly one dot with digits on both sides → FLOAT
- anything else → error "malformed number or identifier"

### Error handling
An invalid lexeme is **not added** to the token list. An error is recorded with its line number and scanning continues. This way we report all lexical errors in one run.

### Dry run: `int x1 = 5 @;`

| i points at | Decision | Token / Error |
|---|---|---|
| `int` | letter → word "int" is in KEYWORDS | KEYWORD int |
| `x1` | letter → word "x1" | IDENTIFIER x1 |
| `=` | is `= ` a 2-char op? no. 1-char op | OPERATOR = |
| `5` | digit → read_number → "5" all digits | INT_LITERAL 5 |
| `@` | nothing matches | **Line 1: Invalid token '@'** |
| `;` | delimiter | DELIMITER ; |
| end | | EOF |

### Viva Qs
- **Lexer ka output kya hai?** A list of tokens (type, value, line) and a list of lexical errors.
- **Keyword aur identifier mein farq kaise karte ho?** Read the full word, then check `if word in KEYWORDS`.
- **Why is `2count` an error?** An identifier cannot start with a digit. Our read_number reads `2count` as one lexeme, and it is neither an int nor a float.
- **Lexical error ke baad kya hota hai?** The bad lexeme is skipped and lexing continues. The parser still runs, so we may also see syntax errors caused by the missing token (see test 03).
- **Why is EOF added?** So the parser can check `at_end()` instead of checking the list index everywhere.

---

## 4. Grammar (`grammar.txt`)

### Kya hai?
A **CFG (Context Free Grammar)** is a set of rules that defines which token sequences are valid programs. Example: `while_stmt -> "while" "(" expression ")" block`

### 3 important grammar problems and how we solved them

**(a) Left recursion.** The rule `additive -> additive "+" term` would make `parse_additive()` call itself forever without reading a token (infinite recursion). We rewrote it as
`additive -> term additive_rest`, `additive_rest -> "+" term additive_rest | ε`.
In code, `additive_rest` becomes a `while` loop.

**(b) Precedence.** Each precedence level gets its **own rule/function**. A lower-precedence function calls the higher one:
`parse_or → parse_and → parse_equality → parse_relational → parse_additive → parse_term → parse_unary → parse_factor`.
The higher-precedence operator ends up **deeper in the tree**, so it is evaluated first.

**(c) Associativity.** The while loop does `left = binary_node(left, op, right)`. So `a - b - c` becomes `(a - b) - c`, which is **left associative**. Unary `!`/`-` call themselves (`parse_unary → parse_unary`), so they are right associative: `!!x` = `!(!x)`.

**(d) Left factoring.** Both a function and a global variable start with `type IDENTIFIER`. We read those two tokens first, then decide: `(` means function, otherwise variable. So one lookahead token is always enough (LL(1) style).

**Dangling else:** this is not an issue, because `{ }` are compulsory after if/else.

### Precedence table (high → low)
`! -(unary)` > `* / %` > `+ -` > `< > <= >=` > `== !=` > `&&` > `||`

---

## 5. Syntax Analyzer (`syntax_parser.py`)

### Kya hai? Recursive Descent kya hai?
The parser checks that the tokens follow the grammar, and builds a **parse tree**.
**Recursive descent** = a **top-down** parser where **every grammar rule is one function**. Functions call each other the same way the rules refer to each other. Rules are recursive (e.g. a block contains statements, a statement can contain a block), so the functions are recursive too.

### Helper functions (sab se important)

| Function | Kaam |
|---|---|
| `current()` | the token we are looking at |
| `advance()` | return the current token and move forward |
| `check(value)` | is the current token this keyword/operator/delimiter? (does not move) |
| `expect(value)` | if it matches, consume it and return a leaf node. Otherwise **syntax error** |
| `expect_identifier()` | same, for an IDENTIFIER |
| `error(msg)` | save the message and `raise ParseError` |
| `synchronize()` | **error recovery** (see below) |

### Node class (parse tree)
```python
Node(name, value, line)   # name = rule name like "IfStmt", or token type like "IDENTIFIER"
node.children = [...]
```
Leaf nodes hold tokens (`value` = lexeme). Inner nodes are grammar rules. The children order of every node is written as a comment above its parse function, e.g.
`# IfStmt children: "if", "(", expression, ")", Block, [ "else", Block or IfStmt ]`.
The semantic analyzer and TAC generator use these fixed positions (e.g. `node.children[2]` is the condition).

**Is it a parse tree or an AST?** It is a parse tree. It keeps every token, including `;`, `(`, `{`, and its nodes are named after grammar rules. To keep it readable, we do not create a node for an expression level that has no operator. For example, `5` does not become `Expression → OrExpr → AndExpr → ... → Factor → 5`; it is just `INT_LITERAL: 5`.

### Dry run: `x = a + b * 2;`
```
parse_statement      -> current is IDENTIFIER -> parse_identifier_statement
  read x, next is "=" -> Assignment
  parse_expression -> parse_or -> parse_and -> ... -> parse_additive
     parse_term -> parse_unary -> parse_factor -> IDENTIFIER a
     (no * after a, term returns a)
     check "+" yes -> op = +
     parse_term:
         parse_factor -> b
         check "*" yes -> op = *, parse_unary -> 2
         returns MultiplicativeExpr(b * 2)
     left = AdditiveExpr(a + MultiplicativeExpr(b*2))
  expect(";")
```
Tree:
```
Assignment
|-- IDENTIFIER: x
|-- OPERATOR: =
|-- AdditiveExpr
|   |-- IDENTIFIER: a
|   |-- OPERATOR: +
|   |-- MultiplicativeExpr
|   |   |-- IDENTIFIER: b
|   |   |-- OPERATOR: *
|   |   |-- INT_LITERAL: 2
|-- DELIMITER: ;
```
`*` is deeper than `+`, so it is evaluated first. ✔ precedence

### else-if
`parse_if()`: after `else`, if the next token is `if`, it simply calls `parse_if()` again (recursion). So `else if` is just an if statement inside the else part. There is no special rule for it.

### Error recovery: panic mode
When `expect()` fails, `error()` saves the message and raises `ParseError`. This exception jumps back to the nearest loop that can handle it:
- `parse_block()`, for errors inside a statement
- `parse_program()`, for errors in a global declaration

That loop calls `synchronize()`, which **skips tokens until a safe point**:
- after a `;` (end of statement), or
- before `}` (end of block), or
- before a keyword that starts a statement (`int`, `if`, `while`, `return` ...), or
- after a complete `{ ... }` part that was skipped

It also counts `( )` and `{ }` so it doesn't stop in the middle of a skipped part. For example, the `for(...;...;...)` header contains `;`, and it is skipped completely.
**Safety:** if nothing was consumed (`self.pos == start_pos`), we force `advance()`, so there is never an infinite loop.

Example from test 04:
```
int x = 10        <- missing ;
int y = 20;
```
`expect(";")` sees `int` → error "Line 3: Expected ';' but found 'int'". synchronize stops at `int` (a statement start), and parsing continues normally from `int y = 20;`. The line reported is the line of the **previous token**, because that is where the `;` was missing.

### Viva Qs
- **Why recursive descent?** It is easy to write by hand, the code mirrors the grammar, there is no table to construct, and errors are easy to report.
- **What is lookahead?** How many tokens the parser looks at to decide which rule to use. We need only 1 (the current token).
- **Why can't recursive descent handle left recursion?** `parse_A()` would call `parse_A()` again immediately without consuming input → infinite recursion.
- **What is panic mode recovery?** On an error, skip tokens until a synchronizing token (`;`, `}`, a statement keyword), then continue parsing.
- **Why does `for` give an error?** The PDF allows for OR while. We chose while, but `for` is still a reserved keyword, so we give a helpful message.
- **What does the parser return?** The root `Node("Program")` plus `parser.errors`.

---

## 6. Symbol Table (`symbol_table.py`)

### Kya hai? Kyun chahiye?
The parser only checks **structure**. It cannot know whether `y` was declared before, or what its type is. The symbol table stores information about every declared name:
`{"kind": "variable" | "constant" | "parameter" | "function", "type": "int", "line": 4, "params": [...]}`

### Structure: a stack of scopes
```python
self.scopes = [ global_scope, function_scope, if_block_scope ]   # top = innermost
scope = {"name": "function add", "level": 1, "parent": "global", "symbols": {"a": {...}}}
```

| Function | Kaam |
|---|---|
| `enter_scope(name)` | push a new empty scope (when we enter a function or `{ }` block) |
| `exit_scope()` | pop it, so its names are no longer visible |
| `insert(name, info)` | add to the **current** scope only. Returns False if it already exists there → redeclaration |
| `lookup(name)` | search from the **innermost to the outermost** scope. Returns None → undeclared |
| `all_scopes` | every scope is also kept here, so we can print all tables at the end even after they were popped |

### Dry run
```
int g = 1;
int f(int a) {
    int b = a;
    if (b > 0) { int c = g; }
    c = 2;
    return b;
}
```

| Step | Scope stack (top on the right) | Action |
|---|---|---|
| `int g` | [global] | insert g in global |
| `int f(` | [global] | insert f (function) in global |
| enter f | [global, f] | insert a (parameter) |
| `int b = a` | [global, f] | lookup a → found in f ✔, insert b |
| if block | [global, f, if] | `int c = g`: lookup g → not in if, not in f, found in global ✔ |
| leave if | [global, f] | the if scope is popped |
| `c = 2` | [global, f] | lookup c → **None → "Undeclared variable 'c' (not declared or out of scope)"** |

This is how **scope violations** are detected.

### Viva Qs
- **Redeclaration vs shadowing?** Same name in the **same** scope = error (insert returns False). Same name in an **inner** scope = allowed (shadowing). lookup finds the inner one first.
- **Why a stack?** Scopes nest like a stack: the last opened scope is the first closed (LIFO).
- **Why is the function inserted before its body is checked?** So recursive calls (like `factorial(n-1)`) can find it.
- **Data structure?** A list (stack) of dictionaries. Lookup in each dict is O(1).

---

## 7. Semantic Analyzer (`semantic.py`)

### Kya hai?
It walks the parse tree, fills the symbol table and checks the **meaning** of the program: things the grammar cannot check.

### Walking the tree
- `analyze()`: enters the global scope, and for each top-level child calls `check_function()` or `check_statement()`.
- `check_statement()`: a simple if-elif chain on `node.name`.
- `get_type(expr)`: returns the type of an expression: `"int" | "float" | "char" | "bool" | "error"`.

### Type rules (`get_binary_type`, `get_unary_type`, `is_compatible`)

| Operator | Operand types | Result |
|---|---|---|
| `+ - * /` | int/float | float if either is float, else int |
| `%` | int, int | int |
| `< > <= >=` | int/float | bool |
| `== !=` | both numeric, or the same type | bool |
| `&& \|\|` | bool, bool | bool |
| `!` | bool | bool |
| unary `-` | int/float | same |
| anything else | | **error "Type mismatch"** |

**Assignment/argument/return compatibility (`is_compatible(target, value)`):** the same type, or `float ← int`. Everything else is an error (`int ← float`, `char ← int` ...).

### The "error" type trick
If an operand is undeclared, we report it once and return `"error"`. Any expression containing `"error"` returns `"error"` silently, so **one mistake doesn't create 5 error messages** (no cascading errors).

### All checks and where they are

| Requirement | Function | Example error |
|---|---|---|
| Undeclared variable / scope violation | `get_identifier_type`, `check_assignment` | `Undeclared variable 'y' (not declared or out of scope)` |
| Redeclaration in the same scope | `declare` | `'x' is already declared in this scope` |
| Expression types | `get_binary_type`, `get_unary_type` | `operator '+' cannot be applied to int and char` |
| Assignment types | `check_assignment_type` | `cannot assign float to int 'a'` |
| Constants | `check_assignment` | `Cannot assign to constant 'LIMIT'` |
| Conditions must be bool | `check_condition` | `Condition of 'if' must be bool but got int` |
| Return type | `check_return` | `function 'square' must return int but returns float` |
| Function must end with return | `check_function` | `Function 'noReturn' must end with a return statement` |
| Duplicate parameter | `check_function` | `Parameter 'a' is declared more than once` |
| Function redeclared | `check_function` | `Function 'add' is already declared` |
| Argument count | `check_call` | `Function 'add' expects 2 argument(s) but got 1` |
| Argument types | `check_call` | `Argument 1 of 'add' must be int but got float` |
| Undeclared function | `check_call` | `Undeclared function 'multiply'` |
| Calling a non-function | `check_call` | `'r' is not a function` |
| Function used as a variable | `get_identifier_type` | `'add' is a function, it must be called with ()` |

### Dry run: `int f = a + c;` (a is int, c is char)
1. `check_var_decl`: var_type = int, name = f, there is a value → `get_type(AdditiveExpr)`
2. `get_binary_type`: left = get_type(a) = int, right = get_type(c) = char, op = `+`
3. Not both numeric → error "Type mismatch: operator '+' cannot be applied to int and char", return "error"
4. `check_assignment_type(int, "error")` → value is "error", so nothing more is reported ✔
5. f is still inserted into the symbol table (so later uses of f don't give "undeclared" errors)

### Viva Qs
- **Why can't the parser do type checking?** A CFG cannot remember context (which names were declared and what their types are). That needs the symbol table, i.e. context-sensitive analysis.
- **int → float allowed but float → int not, why?** int → float loses no information (widening). float → int loses the decimal part (narrowing). The PDF says it needs a cast, and we have no cast syntax.
- **How is "function must end with return" checked?** We look at the last statement in the function body: `statements[-1].name == "ReturnStmt"`.
- **What if a return is inside an if but not at the end?** Its type is still checked, but we still require a return at the end. This is simple and matches the PDF's "statements ending on return".

---

## 8. Intermediate Code Generator (`tac_generator.py`)

### Kya hai?
**Three Address Code** = simple instructions with **at most 3 addresses** (2 operands + 1 result), e.g. `t1 = a + b`. A complex expression is broken into steps using **temporary variables** (`t1, t2, ...`). Control flow uses **labels** (`L1:`) and **jumps** (`goto`, `ifFalse ... goto`).
Why use it? It is machine-independent, easy to optimize, and easy to convert to assembly later.

### Main idea: `gen_expr(node)` returns a name
- literal / identifier → returns the name directly (`a`, `5`). No code is emitted.
- binary → generate left, generate right, `temp = new_temp()`, emit `temp = left op right`, return temp

Dry run: `x = a + b * 2;`
```
gen_expr(AdditiveExpr)
   left  = gen_expr(a)              -> "a"
   right = gen_expr(b * 2)
             left "b", right "2", emit  t1 = b * 2   -> "t1"
   emit  t2 = a + t1                -> "t2"
emit x = t2
```

### Patterns

**if-else** (`gen_if`)
```
    t1 = <condition>
    ifFalse t1 goto L1     # condition false -> go to else part
    <if block>
    goto L2                # skip the else part
L1:
    <else block>
L2:
```
Without an else, only `L1` is used. **else if** = `gen_if` is called again inside the else part.

**while** (`gen_while`)
```
L1:                         # start label
    t1 = <condition>
    ifFalse t1 goto L2      # exit loop
    <body>
    goto L1                 # back to the condition
L2:                         # end label
```

**Function call** (`gen_call`): all arguments are evaluated first, then `param`s are emitted, then `t = call name, count`. If the result isn't used (a call statement), it emits just `call name, count`.

**Function**: `func add(a, b):` ... `return t1` ... `end func add`

### Viva Qs
- **What is a temporary?** A compiler-made variable that holds an intermediate result.
- **Why are labels needed?** TAC has no `if { }` or `while { }`; only jumps. Labels are the jump targets.
- **Why is TAC generated only for valid programs?** Code for a wrong program is meaningless, and the PDF says "for valid programs".
- **Is `&&` short-circuit?** No. We evaluate both sides and emit `t = a && b`. This is simpler and is a known limitation.
- **What is `ifFalse t1 goto L1`?** If t1 is false, jump to L1. Otherwise continue with the next line.

---

## 9. `main.py`, the driver

`compile_file(filename)`:
1. Read the file (prints an error if the file doesn't exist).
2. Print the source code with line numbers.
3. `tokenize` → print tokens.
4. `Parser(tokens).parse_program()` → print the tree (partial if there were errors).
5. If 0 syntax errors → `SemanticAnalyzer().analyze(tree)` → print the symbol tables.
6. Print the error report (lexical, syntax, semantic).
7. If total errors == 0 → TAC.
8. Print the result.

`if __name__ == "__main__":` means: run only when executed directly. This lets `run_all_tests.py` import `compile_file` without running the code.

---

## 10. Tests and what they prove

| Test file | Proves | Actual result (executed) |
|---|---|---|
| `01_valid_basic.sl` | all 4 types, const, globals, precedence, `%`, unary `-`, `!`, `&&`, `\|\|`, parentheses | ✔ 0 errors, TAC generated |
| `02_valid_full.sl` | 6 functions, params, recursion, if, if-else-if-else, while, nested blocks, shadowing, call statements | ✔ 0 errors, TAC generated |
| `03_error_lexical.sl` | `@`, `$`, `3.14.5`, `2count`, `'ab'` | 5 lexical errors (+4 follow-up syntax errors) |
| `04_error_syntax.sl` | missing `;`, missing `)`, const without value, `for`, else without if, bad expression; recovery continues | 7 syntax errors, all on the correct lines |
| `05_error_semantic_types.sl` | assignment and expression type mismatches, bool conditions | 10 semantic errors |
| `06_error_semantic_scope.sl` | redeclaration (global and local), undeclared, const assignment, out-of-scope use, legal shadowing | 6 semantic errors |
| `07_error_semantic_functions.sl` | return type, duplicate param, missing return, redeclared function, arg count/type, undeclared function, non-function call | 11 semantic errors |

The full outputs are in `outputs/`. Use them in the report's **Testing** and **Results** sections.

Precedence was also checked separately. `2 - 1 - 1 == 0 && !false || 1 >= 2` generates TAC in the correct order: `(2-1)-1` first, then `==`, `!`, `&&`, `>=`, `||`.

**Why does test 03 also show syntax errors?** The lexer removes bad tokens. For example, `int y = x @ 2;` becomes `int y = x 2;`, which is then a syntax error. This is normal in real compilers too.

---

## 11. Requirement checklist (PDF → our code)

| PDF requirement | Where | Status |
|---|---|---|
| Data types int/float/char/bool, all 12 keywords | lexer KEYWORDS, parser TYPES | ✅ |
| Arithmetic `+ - * / % ()` | parse_additive/term/factor | ✅ |
| Logical expressions | parse_or/and/equality/relational, `!` | ✅ |
| if, if-else, if-else-if-else | parse_if (recursive) | ✅ |
| while loop | parse_while | ✅ |
| Functions with params, ending in return | parse_function_rest, check_function | ✅ |
| Lexer: token categories, invalid token + line | tokenize | ✅ |
| Recursive descent parser | syntax_parser.py | ✅ |
| Parse tree | Node, print_tree | ✅ |
| Syntax error report + recovery | error, synchronize | ✅ |
| Scoped symbol table | symbol_table.py | ✅ |
| Expression, assignment and return type checking | semantic.py | ✅ |
| Function call count + types | check_call | ✅ |
| Undeclared identifiers, redeclaration, scope | lookup / insert | ✅ |
| Three Address Code | tac_generator.py | ✅ |
| Single file input, all outputs | main.py | ✅ |
| Technical report | — | ⏳ pending |

---

## 12. Known limitations (be honest about these in the viva and the report)

- No `for` loop (allowed by the PDF), no arrays, no strings, no `void`, no cast syntax.
- No escape characters in char literals (`'\n'`).
- A function must be declared before use (no forward declarations).
- The "must end with return" check looks only at the last statement. It doesn't analyze every path.
- `&&`/`||` are not short-circuit in TAC.
- TAC doesn't rename shadowed variables. Inner `sum` and outer `sum` look the same in TAC.
- Semantic analysis is skipped if there are syntax errors.
- Integer division (`int / int`) gives an int.

---

## 13. More viva questions (quick answers)

1. **Phases of a compiler?** Lexical, syntax, semantic, intermediate code generation, optimization, code generation. We built the first four (the front-end).
2. **Front-end vs back-end?** The front-end depends on the source language; the back-end depends on the target machine.
3. **Token vs lexeme vs pattern?** Token = category, lexeme = the actual text, pattern = the rule (e.g. a letter followed by letters/digits).
4. **What is a parse tree?** A tree showing how the start symbol derives the input using the grammar rules.
5. **Parse tree vs AST?** A parse tree keeps every token and rule. An AST keeps only meaningful parts. Ours is a parse tree (with single-child expression levels collapsed for readability).
6. **Top-down vs bottom-up?** Top-down (ours) starts from the start symbol and expands rules. Bottom-up (LR) starts from the tokens and reduces to the start symbol.
7. **What is LL(1)?** Left-to-right scan, Leftmost derivation, 1 lookahead token. Our grammar is LL(1)-style.
8. **What is ambiguity?** A grammar is ambiguous when one input has two parse trees. Separate precedence levels and compulsory `{ }` remove ambiguity in our grammar.
9. **What is FIRST?** The set of tokens a rule can start with, e.g. FIRST(statement) = {int, float, char, bool, const, if, while, return, {, IDENTIFIER}. Our `parse_statement` if-chain checks exactly these.
10. **Why stop semantic analysis after syntax errors?** The tree is incomplete, which would cause false semantic errors.
11. **Where are line numbers stored?** In every token (`"line"`) and every Node (`node.line`).
12. **How do you detect "assigning float to int"?** `is_compatible("int", "float")` returns False → error.
13. **What happens with `float x = 5;`?** Allowed. int is widened to float.
14. **Which phase detects `int x = 5` (missing ;)?** Syntax. **`x = 5;` with x undeclared?** Semantic. **`int x = 5 # 3;`?** Lexical (`#`).
15. **What happens if you call a function before it is declared?** "Undeclared function". It's a single pass, so it must be declared first.
16. **Why use a dict for a token instead of a class?** It is simple and readable: `token["type"]`.
17. **Why is `ParseError` an exception?** So that from deep inside the expression functions, we can jump straight back to the statement loop for recovery, without checking an error flag in every function.
18. **How many temporaries/labels?** Counters `temp_count`/`label_count`. `new_temp()` gives a new unique name each time.

---

## 14. Study plan (Nov 29 → Dec 05)

| Day | Study | Do this practically |
|---|---|---|
| 1 | Sections 1–3 (design + lexer) | Run test 03. Add your own invalid tokens |
| 2 | Section 4–5 (grammar + parser) | Draw the parse tree for `a = (b + c) * d;` by hand, then compare it with the output |
| 3 | Section 6–7 (symbol table + semantic) | Write 3 new semantic errors and predict the messages first |
| 4 | Section 8 (TAC) | Write TAC for a while loop with an if inside by hand, then compare |
| 5 | Report | Use outputs/ for screenshots |
| 6 | Mock viva | Each member explains any file, chosen randomly |

**Team split idea:** Member A owns the lexer and parser, Member B owns the symbol table and semantic analyzer, Member C owns the TAC, main.py and testing. **But everyone must understand everything**, because the viva can ask anyone anything.

**Best viva practice:** make a small change and see what happens. For example, add `^` as an operator, or allow `if (x)` with an int. If you can modify the code, you understand it.
