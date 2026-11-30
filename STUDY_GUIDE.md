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
| `tests/*.sl` | Testing | 3 valid + 5 invalid programs |
| `outputs/*.txt` | Results | Saved output of each test (for the report) |
| `report/` | Report | Technical report (`.docx` + PDF preview) and its diagrams |

**Code style:** every file uses plain functions, with no classes. Tokens, tree nodes and scopes are dictionaries. Each file keeps its state in a few module-level variables (for example `tokens`, `pos` and `errors` in the parser). The function that starts a phase (`parse()`, `analyze()`, `generate()`) resets them first.

> File ka naam `syntax_parser.py` hai, `parser.py` nahi, kyun ke purane Python versions mein `parser` naam ka built-in module hota hai jo humari file ki jagah import ho sakta tha.

---

## 1. Final language design decisions

| # | Decision | Reason (viva mein yehi bolna) |
|---|---|---|
| 1 | Data types: `int`, `float`, `char`, `bool` | Required by the PDF |
| 2 | Only `while` loop. `for` is a keyword but gives a syntax error "use while" | PDF says "for OR while". The while loop is simpler |
| 3 | No cast syntax. `int → float` is allowed (widening), `float → int` is an error | PDF says "float to int without cast" is an error. We have no cast, so it is always an error |
| 4 | No `void`. Every function returns a value and **must end with a return**: either a `return` as its last statement, or an if-else whose branches all end with a return | `void` is not in the keyword list, and the PDF says "statements ending on return" |
| 5 | Relational operators: `< > <= >= == !=`. Logical operators: `&& \|\| !` | Standard C-style operators |
| 6 | A program is a list of global variables, constants and functions. if/while/assignment go only inside functions. No `main` is required | Keeps the grammar simple |
| 7 | A function must be declared before it is called. Recursion is allowed | Single pass. The function is added to the symbol table before its body is checked |
| 8 | `//` single-line comments | Makes test files readable |
| 9 | Arithmetic only on int/float, `%` only on int, `&& \|\| !` only on bool, `== !=` on any matching types, `if`/`while` conditions must be bool | Strict type checking, which shows more semantic checks |
| 10 | Parameters and the function body share one scope. Every `{ }` block inside it creates a new scope. An inner scope may shadow an outer name | Same as C |
| 11 | A `const` must be initialized and can never be assigned again | Standard constant behavior |
| 12 | Semantic analysis runs only if there are 0 syntax errors. TAC is generated only if there are 0 errors in total | A broken tree would cause fake semantic errors. The PDF says TAC is "for valid programs" |
| 13 | A char literal is exactly one character, e.g. `'a'`. No escape sequences like `'\n'` | Simplicity (stated as a limitation) |
| 14 | Identifiers must **start with a letter** (`_` is allowed after the first letter) | Names starting with `_` are reserved for the compiler's TAC names (`_t1`, `_sum_2`), so they can never clash with user names |

---

## 2. Big picture: the pipeline

```
 source.sl (text)
     |
     v
 [ lexer.py ]  tokenize(src)  ----------------> lexical errors
     |  tokens (list of dicts)
     v
 [ syntax_parser.py ]  parse(tokens)  --------> syntax errors
     |  parse tree (nested dicts)
     v
 [ semantic.py ]  analyze(tree)  -------------> semantic errors
     |  uses symbol_table.py            -------> symbol tables printed
     |  also writes the TAC name of each variable into the tree
     v
 [ tac_generator.py ]  generate(tree)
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
| IDENTIFIER | x, total, get_grade (starts with a letter, then letters, digits, `_`) |
| INT_LITERAL | 10, 0 |
| FLOAT_LITERAL | 3.14 (digits.digits) |
| CHAR_LITERAL | 'A' |
| OPERATOR | + - * / % = == != < > <= >= && \|\| ! |
| DELIMITER | ( ) { } ; , |
| EOF | added at the end so the parser knows where to stop |

`true`/`false` are KEYWORD tokens, because the PDF lists them as keywords. The parser turns them into `BOOL_LITERAL` nodes.

### Main loop (`tokenize(src)`)
One `while i < n` loop. `c = src[i]` is the current character, and `line` counts lines.

| If `c` is... | Action |
|---|---|
| `\n` | `line += 1` (this is how we track line numbers) |
| space/tab | skip |
| `//` | skip till end of line (comment) |
| letter | read the whole word → `if word in keywords` → KEYWORD, else IDENTIFIER |
| digit | read digits **and letters and dots** → INT, FLOAT or error |
| `'` | read until the closing `'` → CHAR_LITERAL if exactly 1 character inside |
| a 2-char operator (`==`, `<=`, `&&` ...) | one token, `i += 2` |
| a 1-char operator / delimiter | one token |
| anything else (`@`, `#`, `$`, `_`) | **invalid token error**, skip it |

**Why are 2-char operators checked first?** Otherwise `==` would become two `=` tokens. This is called the **longest match** (maximal munch) rule.

**Number trick:** the digit branch reads letters and dots too. So `2count` and `3.14.5` become one lexeme, which is then checked:
- `word.isdigit()` → INT
- `is_float(word)` (exactly one dot with digits on both sides) → FLOAT
- anything else → error "malformed number or identifier"

### Error handling
An invalid lexeme is **not added** to the token list. An error is recorded with its line number and scanning continues. This way we report all lexical errors in one run.

### Dry run: `int x1 = 5 @;`

| i points at | Decision | Token / Error |
|---|---|---|
| `int` | letter → word "int" is in keywords | KEYWORD int |
| `x1` | letter → word "x1" | IDENTIFIER x1 |
| `=` | is `= ` a 2-char op? no. 1-char op | OPERATOR = |
| `5` | digit → "5", isdigit | INT_LITERAL 5 |
| `@` | nothing matches | **Line 1: Invalid token '@'** |
| `;` | delimiter | DELIMITER ; |
| end | | EOF |

### Viva Qs
- **Lexer ka output kya hai?** `tokenize` returns two lists: tokens (type, value, line) and lexical errors.
- **Keyword aur identifier mein farq kaise karte ho?** Read the full word, then check `if word in keywords`.
- **Why is `2count` an error?** An identifier cannot start with a digit. The digit branch reads `2count` as one lexeme, and it is neither an int nor a float.
- **Why is `_count` an error?** In SmartLang an identifier must start with a letter. Names that start with `_` are reserved for compiler-made names in the TAC.
- **Lexical error ke baad kya hota hai?** The bad lexeme is skipped and lexing continues. The parser still runs, so we may also see syntax errors caused by the missing token (see test 03).
- **Why is EOF added?** So the parser can check `at_end()` instead of checking the list index everywhere.

---

## 4. Grammar (`grammar.txt`)

### Kya hai?
A **CFG (Context Free Grammar)** is a set of rules that defines which token sequences are valid programs. Example: `while_stmt -> "while" "(" expression ")" block`

### Grammar problems and how we solved them

**(a) Left recursion.** The rule `additive -> additive "+" term` would make `parse_additive()` call itself forever without reading a token (infinite recursion). We rewrote it as
`additive -> term additive_rest`, `additive_rest -> "+" term additive_rest | ε`.
In code, `additive_rest` becomes a `while` loop.

**(b) Precedence.** Each precedence level gets its **own rule/function**. A lower-precedence function calls the higher one:
`parse_or → parse_and → parse_equality → parse_relational → parse_additive → parse_term → parse_unary → parse_factor`.
The higher-precedence operator ends up **deeper in the tree**, so it is evaluated first.

**(c) Associativity.** The while loop does `left = binary(name, left, op, right)`. So `a - b - c` becomes `(a - b) - c`, which is **left associative**. Unary `!`/`-` call themselves (`parse_unary → parse_unary`), so they are right associative: `!!x` = `!(!x)`.

**(d) Left factoring.** Both a function and a global variable start with `type IDENTIFIER`. We read those two tokens first, then decide: `(` means function, otherwise variable. So one lookahead token is always enough (LL(1) style).

**Dangling else:** this is not an issue, because `{ }` are compulsory after if/else.

### Precedence table (high → low)
`! -(unary)` > `* / %` > `+ -` > `< > <= >=` > `== !=` > `&&` > `||`

---

## 5. Syntax Analyzer (`syntax_parser.py`)

### Kya hai? Recursive Descent kya hai?
The parser checks that the tokens follow the grammar, and builds a **parse tree**.
**Recursive descent** = a **top-down** parser where **every grammar rule is one function**. Functions call each other the same way the rules refer to each other. Rules are recursive (e.g. a block contains statements, a statement can contain a block), so the functions are recursive too.

### State
```python
tokens = []   # token list from the lexer
pos = 0       # index of the current token
errors = []   # syntax error messages
```
`parse(toks)` resets these, calls `parse_program()` and returns `(tree, errors)`.

### Helper functions (sab se important)

| Function | Kaam |
|---|---|
| `cur()` | the token we are looking at (`tokens[pos]`) |
| `advance()` | return the current token and move forward (`pos += 1`) |
| `check(val)` | is the current token this keyword/operator/delimiter? (does not move) |
| `check_any(vals)` | same, for a list of values |
| `expect(val)` | if it matches, consume it and return a leaf node. Otherwise **syntax error** |
| `expect_id()` | same, for an IDENTIFIER. If the token is a keyword (e.g. `int while = 1;`), it skips it and reports "'while' is a keyword and cannot be used as a name" |
| `error(msg)` | save the message and `raise SyntaxError` |
| `synchronize(stop)` | **error recovery** (see below) |

### Tree nodes
A node is a dict made by `node()`:
```python
{"name": "IfStmt", "value": None, "line": 5, "children": [...]}
```
Leaf nodes hold tokens (`"name"` = token type, `"value"` = lexeme). Inner nodes are grammar rules. `add(n, child)` appends a child.

The children of each node are always in a **fixed order**, and `semantic.py` and `tac_generator.py` rely on it (e.g. `kids[2]` is the condition of an if). **Learn this table:**

| Node | children (index: content) |
|---|---|
| Program | the global declarations, in order |
| VarDecl | 0 Type, 1 IDENTIFIER, [2 `=`, 3 expression], last `;` (5 children if there is a value, 3 if not) |
| ConstDecl | 0 `const`, 1 Type, 2 IDENTIFIER, 3 `=`, 4 expression, 5 `;` |
| FunctionDecl | 0 Type, 1 IDENTIFIER, 2 `(`, 3 ParamList, 4 `)`, 5 Block |
| ParamList | Param, `,`, Param, ... |
| Param | 0 Type, 1 IDENTIFIER |
| Block | 0 `{`, statements..., last `}` (so the statements are `children[1:-1]`) |
| Assignment | 0 IDENTIFIER, 1 `=`, 2 expression, 3 `;` |
| CallStmt | 0 FunctionCall, 1 `;` |
| IfStmt | 0 `if`, 1 `(`, 2 condition, 3 `)`, 4 Block, [5 `else`, 6 Block or IfStmt] |
| WhileStmt | 0 `while`, 1 `(`, 2 condition, 3 `)`, 4 Block |
| ReturnStmt | 0 `return`, 1 expression, 2 `;` |
| FunctionCall | 0 IDENTIFIER, 1 `(`, 2 ArgList, 3 `)` |
| ArgList | expression, `,`, expression, ... |
| OrExpr / AndExpr / EqualityExpr / RelationalExpr / AdditiveExpr / MultiplicativeExpr | 0 left, 1 operator, 2 right |
| UnaryExpr | 0 operator, 1 operand |
| ParenExpr | 0 `(`, 1 expression, 2 `)` |

**Is it a parse tree or an AST?** It is a parse tree. It keeps every token, including `;`, `(`, `{`, and its nodes are named after grammar rules. To keep it readable, we do not create a node for an expression level that has no operator. For example, `5` does not become `Expression → OrExpr → AndExpr → ... → Factor → 5`; it is just `INT_LITERAL: 5`.

### Dry run: `x = a + b * 2;`
```
parse_statement      -> current is IDENTIFIER -> parse_id_statement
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
When `expect()` fails, `error()` saves the message and raises Python's built-in **`SyntaxError`**. This exception jumps back to the nearest `try/except SyntaxError`:
- in `parse_block()`, for errors inside a statement
- in `parse_program()`, for errors in a global declaration

That loop calls `synchronize()`, which **skips tokens until a safe point**:
- after a `;` (end of statement), or
- before `}` (end of block), or
- before a keyword that starts a statement (`int`, `if`, `while`, `return` ...), or
- after a complete `{ ... }` part that was skipped

It counts `{ }` depth, so a skipped block is skipped completely.
**Safety:** if nothing was consumed (`pos == start`), we force `advance()`, so there is never an infinite loop.

**The `for` case:** a `for (int i = 0; i < 5; i = i + 1)` header contains `;`. If we skipped it like a normal statement, we would stop in the middle of it. So for `for`, `parse_statement` first calls `skip_parens()` to skip the whole `( ... )` part, then reports the error. `synchronize` then skips the `{ ... }` body. Result: exactly one error.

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
- **Why raise `SyntaxError`?** From deep inside the expression functions, it jumps straight back to the statement loop for recovery. Otherwise every function would need to check an error flag.
- **Why does `for` give an error?** The PDF allows for OR while. We chose while, but `for` is still a reserved keyword, so we give a helpful message.
- **What does the parser return?** The root `Program` node and the list of syntax errors.

---

## 6. Symbol Table (`symbol_table.py`)

### Kya hai? Kyun chahiye?
The parser only checks **structure**. It cannot know whether `y` was declared before, or what its type is. The symbol table stores information about every declared name:
`{"kind": "variable" | "constant" | "parameter" | "function", "type": "int", "line": 4, "tac": "x"}`. Functions also store `"params": ["int", "int"]`.

### Structure: a stack of scopes
```python
scopes = [ global_scope, function_scope, if_block_scope ]   # last = innermost
scope = {"name": "function add", "level": 1, "parent": "global", "symbols": {"a": {...}}}
```

| Function | Kaam |
|---|---|
| `enter_scope(name)` | push a new empty scope (when we enter a function or `{ }` block) |
| `exit_scope()` | pop it, so its names are no longer visible |
| `insert(name, info)` | add to the **current** scope only. Returns False if it already exists there → redeclaration |
| `lookup(name)` | search from the **innermost to the outermost** scope. Returns None → undeclared |
| `level()` | depth of the current scope (global = 0) |
| `all_scopes` | every scope is also kept here, so we can print all tables at the end even after they were popped |
| `reset()` | empties both lists before a new analysis |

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
- **What is the "TAC name" column?** See section 7: shadowed variables get a different name in the intermediate code.

---

## 7. Semantic Analyzer (`semantic.py`)

### Kya hai?
It walks the parse tree, fills the symbol table and checks the **meaning** of the program: things the grammar cannot check.

### Walking the tree
- `analyze(tree)`: resets `errors`, enters the global scope, and for each top-level child calls `check_function()` or `check_statement()`. Returns the errors.
- `check_statement(s)`: a simple if-elif chain on `s["name"]`.
- `get_type(n)`: returns the type of an expression: `"int" | "float" | "char" | "bool" | "error"`.
- `cur_func`: the function whose body is being checked, so `check_return` knows the expected type.

### Type rules (`get_binary_type`, `get_unary_type`, `compatible`)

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

**Assignment/argument/return compatibility (`compatible(target, val)`):** the same type, or `float ← int`. Everything else is an error (`int ← float`, `char ← int` ...).

### The "error" type trick
If an operand is undeclared, we report it once and return `"error"`. Any expression containing `"error"` returns `"error"` silently, so **one mistake doesn't create 5 error messages** (no cascading errors).

### `declare()` and TAC names (shadowing)
Every variable, constant and parameter is added through `declare(name_node, typ, kind)`:
1. A local (level > 0) gets a **different TAC name** `"_" + name + "_" + level` if its name is already visible from an outer scope (`lookup`), **or** if a global with that name exists anywhere in the file (`global_names`). For example, an inner `sum` at level 2 becomes `_sum_2`. `analyze()` collects `global_names` in a first quick loop over the top-level declarations, because a global can be declared *after* a function that has a local with the same name (test 08: `local_total`).
2. The TAC name is saved in the symbol table (`info["tac"]`) and on the tree node (`name_node["tac"]`).
3. Whenever a variable is used (`get_id_type`, `check_assignment`), its TAC name is copied onto that node too.

**Why?** TAC has no scopes. Without this, the inner `sum = 99` would overwrite the outer `sum` in the TAC. Writing extra information into the tree like this is called an **annotated (decorated) parse tree**.

### `widen()`: marking int → float conversions
When an **int** value goes into a **float** place, `widen(expr, target, val)` sets `expr["to_float"] = True`. This is called in 5 places: variable initializer, constant initializer, assignment, return value and function argument. The TAC generator then writes an explicit conversion (section 8). Without this, `half(3)` would pass the int 3, and `v / 2` would do integer division (1 instead of 1.5).

### `always_returns(s)`: the "must end with return" rule
- a `ReturnStmt` → True
- a `Block` → True if its last statement always returns
- an `IfStmt` **with an else** → True if both the if block and the else part always return (else-if chains work recursively)
- anything else (an if without an else, a while, an assignment ...) → False

`check_function` calls it on the last statement of the body.

### All checks and where they are

| Requirement | Function | Example error |
|---|---|---|
| Undeclared variable / scope violation | `get_id_type`, `check_assignment` | `Undeclared variable 'y' (not declared or out of scope)` |
| Redeclaration in the same scope | `check_var_decl`, `check_const_decl` | `'x' is already declared in this scope` |
| Expression types | `get_binary_type`, `get_unary_type` | `operator '+' cannot be applied to int and char` |
| Assignment types | `check_assign_type` | `cannot assign float to int 'a'` |
| Constants | `check_assignment` | `Cannot assign to constant 'LIMIT'` |
| Conditions must be bool | `check_condition` | `Condition of 'if' must be bool but got int` |
| Return type | `check_return` | `function 'square' must return int but returns float` |
| Function must end with return | `check_function` + `always_returns` | `Function 'noReturn' must end with a return statement` |
| Duplicate parameter | `check_function` | `Parameter 'a' is declared more than once` |
| Function redeclared | `check_function` | `Function 'add' is already declared` |
| Argument count | `check_call` | `Function 'add' expects 2 argument(s) but got 1` |
| Argument types | `check_call` | `Argument 1 of 'add' must be int but got float` |
| Undeclared function | `check_call` | `Undeclared function 'multiply'` |
| Calling a non-function | `check_call` | `'r' is not a function` |
| Function used as a variable | `get_id_type` | `'add' is a function, it must be called with ()` |

### Dry run: `int f = a + c;` (a is int, c is char)
1. `check_var_decl`: typ = int, name = f, there is a value → `get_type(AdditiveExpr)`
2. `get_binary_type`: left = int, right = char, op = `+`
3. Not both numeric → error "Type mismatch: operator '+' cannot be applied to int and char", return "error"
4. `check_assign_type(int, "error")` → value is "error", so nothing more is reported ✔
5. f is still declared (so later uses of f don't give "undeclared" errors)

### Viva Qs
- **Why can't the parser do type checking?** A CFG cannot remember context (which names were declared and what their types are). That needs the symbol table, i.e. context-sensitive analysis.
- **int → float allowed but float → int not, why?** int → float loses no information (widening). float → int loses the decimal part (narrowing). The PDF says it needs a cast, and we have no cast syntax.
- **How is "function must end with return" checked?** `always_returns` on the last statement. A plain return, or an if-else where every branch ends with a return, is accepted.
- **What is an annotated parse tree?** A tree where a later phase adds extra information to the nodes. Our semantic phase adds `"tac"` names.

---

## 8. Intermediate Code Generator (`tac_generator.py`)

### Kya hai?
**Three Address Code** = simple instructions with **at most 3 addresses** (2 operands + 1 result), e.g. `_t1 = a + b`. A complex expression is broken into steps using **temporary variables** (`_t1, _t2, ...`). Control flow uses **labels** (`L1:`) and **jumps** (`goto`, `ifFalse ... goto`).
Why use it? It is machine-independent, easy to optimize, and easy to convert to assembly later.

**Why do temporaries start with `_`?** SmartLang identifiers cannot start with `_`, so a temporary can never have the same name as a user variable. A user variable called `t1` is fine (test 08).

### Main idea: `gen_expr(n)` returns a name
- literal → returns its value. An identifier → `name_of(n)` returns its TAC name (`n["tac"]`, saved by the semantic analyzer). No code is emitted.
- binary → generate left, generate right, `t = new_temp()`, emit `t = left op right`, return t

Dry run: `x = a + b * 2;`
```
gen_expr(AdditiveExpr)
   left  = gen_expr(a)              -> "a"
   right = gen_expr(b * 2)
             left "b", right "2", emit  _t1 = b * 2   -> "_t1"
   emit  _t2 = a + _t1              -> "_t2"
emit x = _t2
```

### Patterns

**if-else** (`gen_if`)
```
    _t1 = <condition>
    ifFalse _t1 goto L1    # condition false -> go to else part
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
    _t1 = <condition>
    ifFalse _t1 goto L2     # exit loop
    <body>
    goto L1                 # back to the condition
L2:                         # end label
```

**Function call** (`gen_call`): all arguments are evaluated first, then `param`s are emitted, then `t = call name, count`. If the result isn't used (a call statement), it emits just `call name, count`.

**Function**: `func add(a, b):` ... `return _t1` ... `end func add`

**int → float conversion** (`gen_value`): values going into a variable, constant, return or argument go through `gen_value()`. If the semantic analyzer marked the expression with `to_float`, it adds a conversion instruction:
```
    _t17 = (float) 3       # half(3): 3 becomes 3.0 before the call
    param _t17
    _t18 = call half, 1
```
Mixed expressions like `sum * 1.0` need no extra line, because an operator with a float operand already works in float.

**Shadowing example** (test 08):
```
sum = 1
_sum_2 = 99            # the inner sum, a separate variable
_t8 = x + _sum_2
```

### Viva Qs
- **What is a temporary?** A compiler-made variable that holds an intermediate result.
- **Why are labels needed?** TAC has no `if { }` or `while { }`; only jumps. Labels are the jump targets.
- **Why is TAC generated only for valid programs?** Code for a wrong program is meaningless, and the PDF says "for valid programs".
- **Is `&&` short-circuit?** No. We evaluate both sides and emit `t = a && b`. This is simpler and is a known limitation.
- **What is `ifFalse _t1 goto L1`?** If _t1 is false, jump to L1. Otherwise continue with the next line.

---

## 9. `main.py`, the driver

`compile_file(filename)`:
1. If the file doesn't exist, print an error and stop.
2. Read it with `encoding="utf-8-sig"`. This also removes the invisible BOM character that some Windows editors put at the start of a file.
3. Print the source code with line numbers.
4. `tokenize` → print tokens.
5. `parse(tokens)` → print the tree (partial if there were errors).
6. If 0 syntax errors → `analyze(tree)` → `print_tables()`.
7. Print the error report (lexical, syntax, semantic).
8. If total errors == 0 → `generate(tree)` → print the TAC.
9. Print the result.

`if __name__ == "__main__":` means: run only when executed directly. This lets `run_all_tests.py` import `compile_file` without running the code.

`run_all_tests.py` first changes into its own folder (`os.chdir`), so it works from any directory. Then it sends the output of each test into `outputs/<name>.txt` by temporarily replacing `sys.stdout` with the file.

---

## 10. Tests and what they prove

| Test file | Proves | Actual result (executed) |
|---|---|---|
| `01_valid_basic.sl` | all 4 types, const, globals, precedence, `%`, unary `-`, `!`, `&&`, `\|\|`, parentheses | ✔ 0 errors, TAC generated |
| `02_valid_full.sl` | 6 functions, params, recursion, if, if-else-if-else, while, nested blocks, shadowing, call statements | ✔ 0 errors, TAC generated |
| `03_error_lexical.sl` | `@`, `$`, `_count`, `3.14.5`, `2count`, `'ab'` | 6 lexical errors (+4 follow-up syntax errors) |
| `04_error_syntax.sl` | missing `;`, missing `)`, unmatched `(`, const without value, `for`, else without if, bad expression; recovery continues after each | 8 syntax errors, all on the correct lines |
| `05_error_semantic_types.sl` | assignment and expression type mismatches, bool conditions | 10 semantic errors |
| `06_error_semantic_scope.sl` | redeclaration (global and local), undeclared, const assignment, out-of-scope use, legal shadowing | 6 semantic errors |
| `07_error_semantic_functions.sl` | return type, duplicate param, missing return, redeclared function, arg count/type, undeclared function, non-function call | 11 semantic errors |
| `08_valid_edge_cases.sl` | returns inside if-else and else-if, a parameter shadowing a global, a shadowed local, a variable named `t1`, int → float argument, a local with the same name as a later global | ✔ 0 errors, TAC uses `_n_1`, `_sum_2`, `_total_1`, `(float) 3`. Executing the TAC gives 126, which is correct |

The full outputs are in `outputs/`. Use them in the report's **Testing** and **Results** sections.

Precedence was also checked separately. `2 - 1 - 1 == 0 && !false || 1 >= 2` generates TAC in the correct order: `(2-1)-1` first, then `==`, `!`, `&&`, `>=`, `||`.

**Why does test 03 also show syntax errors?** The lexer removes bad tokens. For example, `int y = x @ 2;` becomes `int y = x 2;`, which is then a syntax error. This is normal in real compilers too.

**How to be sure results are correct:** for every test, write down the expected errors/TAC first, then run and compare. After any code change, run `python run_all_tests.py` again and check with `git diff outputs/` that only the expected lines changed.

### Deep testing (done on Nov 30, all passed)
Besides the 8 test files, the compiler was checked with a separate test harness. The harness is not part of the submission.

| Area | What was checked | Checks | Result |
|---|---|---|---|
| Lexer | every token type, maximal munch, bad numbers/chars, comments, CRLF, line numbers, unicode | 32 | ✔ |
| Parser (valid) | every statement and expression form | 15 | ✔ |
| Parser (errors) | 35 different syntax errors: exact message, exact line, no extra cascade errors | 35 | ✔ |
| Parse tree | child counts of every node type; the tree leaves read left to right equal the token list exactly | 46 | ✔ |
| Semantic | 28 valid programs give 0 errors; 69 invalid programs give exactly the expected message and line | 97 | ✔ |
| TAC execution | 40 programs (factorial, fibonacci, gcd, nested loops, char grades, globals, shadowing, int→float, int division) compiled, and the TAC **executed by a separate TAC interpreter**. Every result matched the correct answer | 40 | ✔ |
| Random expressions | 2,500 random expressions (with and without extra brackets), evaluated by an independent evaluator and compared with the result of the generated TAC. This proves precedence and associativity | 5,000 | ✔ |
| Fuzzing | 4,000 randomly broken or random programs through the full compiler: no crash and no hang | 4,000 | ✔ |
| Consistency | same output when run alone, in a batch or repeated; saved outputs up to date; BOM and CRLF files; missing file message | 27 | ✔ |
| Compatibility | code is valid Python 3.6+ syntax | 7 | ✔ |
| **Total** | | **9,299** | **all passed** |

The deep testing found 2 TAC bugs that the normal tests had missed. Both were fixed: a local with the same name as a *later* global, and the missing int → float conversion. It also led to the clearer "is a keyword" message.

---

## 11. Requirement checklist (PDF → our code)

| PDF requirement | Where | Status |
|---|---|---|
| Data types int/float/char/bool, all 12 keywords | lexer `keywords`, parser `types` | ✅ |
| Arithmetic `+ - * / % ()` | parse_additive/term/factor | ✅ |
| Logical expressions | parse_or/and/equality/relational, `!` | ✅ |
| if, if-else, if-else-if-else | parse_if (recursive) | ✅ |
| while loop | parse_while | ✅ |
| Functions with params, ending in return | parse_function, check_function, always_returns | ✅ |
| Lexer: token categories, invalid token + line | tokenize | ✅ |
| Recursive descent parser | syntax_parser.py | ✅ |
| Parse tree | node(), print_tree | ✅ |
| Syntax error report + recovery | error, synchronize, skip_parens | ✅ |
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
- No escape characters in char literals (`'\n'`). Identifiers cannot start with `_`.
- A function must be declared before use (no forward declarations).
- `&&`/`||` are not short-circuit in TAC.
- int → float conversion is written only where a value is stored, returned or passed (`(float) x`), not inside mixed expressions like `a * 1.0`.
- Semantic analysis is skipped if there are syntax errors.
- Integer division (`int / int`) gives an int.
- Extremely deep nesting (about 150 levels of parentheses, or about 500 operators in one expression) goes past Python's recursion limit and crashes. Normal programs are nowhere near this.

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
11. **Where are line numbers stored?** In every token (`"line"`) and every node (`n["line"]`).
12. **How do you detect "assigning float to int"?** `compatible("int", "float")` returns False → error.
13. **What happens with `float x = 5;`?** Allowed. int is widened to float.
14. **Which phase detects `int x = 5` (missing ;)?** Syntax. **`x = 5;` with x undeclared?** Semantic. **`int x = 5 # 3;`?** Lexical (`#`).
15. **What happens if you call a function before it is declared?** "Undeclared function". It's a single pass, so it must be declared first.
16. **Why dicts instead of classes for tokens and nodes?** They are simple and readable: `token["type"]`, `n["children"]`. We don't need methods.
17. **Why module-level variables like `pos` and `errors`?** Every parse function needs them. Keeping them at the top of the file avoids passing them into every function. `parse()` resets them.
18. **How many temporaries/labels?** Counters `temp_count`/`label_count`. `new_temp()` gives a new unique name each time.
19. **What if a user names a variable `t1`?** No problem: temporaries are `_t1`, and user names can't start with `_`.
20. **How does your TAC handle `float f = 5;`?** The semantic analyzer marks the value with `to_float`. The TAC generator then emits `_t1 = (float) 5` and `f = _t1`.
21. **How did you test that the TAC is correct?** We executed the generated TAC with a small separate interpreter, and compared the result with the correct answer for 40 programs and 2,500 random expressions. All matched.

---

## 14. Study plan (until Dec 05)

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
