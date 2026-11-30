types = ["int", "float", "char", "bool"]
stmt_start = ["int", "float", "char", "bool", "const", "if", "while", "return"]
global_start = ["int", "float", "char", "bool", "const"]

tokens = []
pos = 0
errors = []


def node(name, value=None, line=0):
    return {"name": name, "value": value, "line": line, "children": []}


def add(n, child):
    n["children"].append(child)


def parse(toks):
    global tokens, pos, errors
    tokens = toks
    pos = 0
    errors = []
    tree = parse_program()
    return tree, errors


def cur():
    return tokens[pos]


def at_end():
    return cur()["type"] == "EOF"


def advance():
    global pos
    t = cur()
    if not at_end():
        pos += 1
    return t


def check(val):
    t = cur()
    if t["type"] == "KEYWORD" or t["type"] == "OPERATOR" or t["type"] == "DELIMITER":
        return t["value"] == val
    return False


def check_any(vals):
    for v in vals:
        if check(v):
            return True
    return False


def is_type():
    return cur()["type"] == "KEYWORD" and cur()["value"] in types


def leaf(t):
    return node(t["type"], t["value"], t["line"])


def found():
    if at_end():
        return "end of file"
    return "'" + cur()["value"] + "'"


def error(msg, line=None):
    if line is None:
        line = cur()["line"]
    errors.append("Line " + str(line) + ": " + msg)
    raise SyntaxError(msg)


def expect(val):
    if check(val):
        return leaf(advance())
    line = cur()["line"]
    if pos > 0:
        line = tokens[pos - 1]["line"]
    error("Expected '" + val + "' but found " + found(), line)


def expect_id():
    if cur()["type"] == "IDENTIFIER":
        return leaf(advance())
    if cur()["type"] == "KEYWORD":
        word = advance()
        error("'" + word["value"] + "' is a keyword and cannot be used as a name", word["line"])
    error("Expected an identifier but found " + found())


def synchronize(stop):
    depth = 0
    while not at_end():
        if check("{"):
            depth += 1
        elif check("}"):
            if depth == 0:
                return
            depth -= 1
            if depth == 0:
                advance()
                return
        elif depth == 0:
            if check(";"):
                advance()
                return
            if cur()["type"] == "KEYWORD" and cur()["value"] in stop:
                return
        advance()


def skip_parens():
    depth = 0
    while not at_end():
        if check("("):
            depth += 1
        elif check(")"):
            depth -= 1
        advance()
        if depth <= 0:
            return


def parse_program():
    root = node("Program", None, 1)
    while not at_end():
        start = pos
        try:
            add(root, parse_global())
        except SyntaxError:
            synchronize(global_start)
            if pos == start:
                advance()
    return root


def parse_global():
    if check("const"):
        return parse_const()
    if not is_type():
        error("Expected a declaration (variable, constant or function) but found " + found())
    typ = parse_type()
    name = expect_id()
    if check("("):
        return parse_function(typ, name)
    return parse_var_rest(typ, name)


def parse_type():
    if not is_type():
        error("Expected a data type but found " + found())
    t = advance()
    return node("Type", t["value"], t["line"])


def parse_var_decl():
    typ = parse_type()
    name = expect_id()
    if check("("):
        error("Functions can only be declared at global level")
    return parse_var_rest(typ, name)


def parse_var_rest(typ, name):
    n = node("VarDecl", None, typ["line"])
    add(n, typ)
    add(n, name)
    if check("="):
        add(n, leaf(advance()))
        add(n, parse_expression())
    add(n, expect(";"))
    return n


def parse_const():
    n = node("ConstDecl", None, cur()["line"])
    add(n, expect("const"))
    add(n, parse_type())
    add(n, expect_id())
    add(n, expect("="))
    add(n, parse_expression())
    add(n, expect(";"))
    return n


def parse_function(typ, name):
    n = node("FunctionDecl", None, typ["line"])
    add(n, typ)
    add(n, name)
    add(n, expect("("))
    add(n, parse_params())
    add(n, expect(")"))
    add(n, parse_block())
    return n


def parse_params():
    n = node("ParamList", None, cur()["line"])
    if check(")"):
        return n
    add(n, parse_param())
    while check(","):
        add(n, leaf(advance()))
        add(n, parse_param())
    return n


def parse_param():
    n = node("Param", None, cur()["line"])
    add(n, parse_type())
    add(n, expect_id())
    return n


def parse_block():
    n = node("Block", None, cur()["line"])
    add(n, expect("{"))
    while not check("}") and not at_end():
        start = pos
        try:
            add(n, parse_statement())
        except SyntaxError:
            synchronize(stmt_start)
            if pos == start:
                advance()
    add(n, expect("}"))
    return n


def parse_statement():
    if is_type():
        return parse_var_decl()
    if check("const"):
        return parse_const()
    if check("if"):
        return parse_if()
    if check("while"):
        return parse_while()
    if check("return"):
        return parse_return()
    if check("{"):
        return parse_block()
    if cur()["type"] == "IDENTIFIER":
        return parse_id_statement()
    if check("for"):
        line = cur()["line"]
        advance()
        # skip the whole (init; cond; incr) part because it has ; inside
        if check("("):
            skip_parens()
        error("'for' loop is not supported in SmartLang, use 'while' instead", line)
    if check("else"):
        error("'else' without a matching 'if'")
    error("Unexpected " + found() + " at start of statement")


def parse_id_statement():
    name = leaf(advance())
    if check("="):
        n = node("Assignment", None, name["line"])
        add(n, name)
        add(n, leaf(advance()))
        add(n, parse_expression())
        add(n, expect(";"))
        return n
    if check("("):
        n = node("CallStmt", None, name["line"])
        add(n, parse_call(name))
        add(n, expect(";"))
        return n
    error("Expected '=' or '(' after '" + name["value"] + "' but found " + found())


def parse_if():
    n = node("IfStmt", None, cur()["line"])
    add(n, expect("if"))
    add(n, expect("("))
    add(n, parse_expression())
    add(n, expect(")"))
    add(n, parse_block())
    if check("else"):
        add(n, leaf(advance()))
        if check("if"):
            add(n, parse_if())
        else:
            add(n, parse_block())
    return n


def parse_while():
    n = node("WhileStmt", None, cur()["line"])
    add(n, expect("while"))
    add(n, expect("("))
    add(n, parse_expression())
    add(n, expect(")"))
    add(n, parse_block())
    return n


def parse_return():
    n = node("ReturnStmt", None, cur()["line"])
    add(n, expect("return"))
    add(n, parse_expression())
    add(n, expect(";"))
    return n


def parse_call(name):
    n = node("FunctionCall", None, name["line"])
    add(n, name)
    add(n, expect("("))
    add(n, parse_args())
    add(n, expect(")"))
    return n


def parse_args():
    n = node("ArgList", None, cur()["line"])
    if check(")"):
        return n
    add(n, parse_expression())
    while check(","):
        add(n, leaf(advance()))
        add(n, parse_expression())
    return n


def parse_expression():
    return parse_or()


def binary(name, left, op, right):
    n = node(name, None, op["line"])
    add(n, left)
    add(n, op)
    add(n, right)
    return n


def parse_or():
    left = parse_and()
    while check("||"):
        op = leaf(advance())
        left = binary("OrExpr", left, op, parse_and())
    return left


def parse_and():
    left = parse_equality()
    while check("&&"):
        op = leaf(advance())
        left = binary("AndExpr", left, op, parse_equality())
    return left


def parse_equality():
    left = parse_relational()
    while check_any(["==", "!="]):
        op = leaf(advance())
        left = binary("EqualityExpr", left, op, parse_relational())
    return left


def parse_relational():
    left = parse_additive()
    while check_any(["<", ">", "<=", ">="]):
        op = leaf(advance())
        left = binary("RelationalExpr", left, op, parse_additive())
    return left


def parse_additive():
    left = parse_term()
    while check_any(["+", "-"]):
        op = leaf(advance())
        left = binary("AdditiveExpr", left, op, parse_term())
    return left


def parse_term():
    left = parse_unary()
    while check_any(["*", "/", "%"]):
        op = leaf(advance())
        left = binary("MultiplicativeExpr", left, op, parse_unary())
    return left


def parse_unary():
    if check_any(["!", "-"]):
        op = leaf(advance())
        n = node("UnaryExpr", None, op["line"])
        add(n, op)
        add(n, parse_unary())
        return n
    return parse_factor()


def parse_factor():
    t = cur()
    if t["type"] == "INT_LITERAL" or t["type"] == "FLOAT_LITERAL" or t["type"] == "CHAR_LITERAL":
        return leaf(advance())

    if check("true") or check("false"):
        t = advance()
        return node("BOOL_LITERAL", t["value"], t["line"])

    if t["type"] == "IDENTIFIER":
        name = leaf(advance())
        if check("("):
            return parse_call(name)
        return name

    if check("("):
        n = node("ParenExpr", None, t["line"])
        add(n, leaf(advance()))
        add(n, parse_expression())
        add(n, expect(")"))
        return n

    error("Expected an expression but found " + found())


def print_tree(n, level=0):
    label = n["name"]
    if n["value"] is not None:
        label = label + ": " + n["value"]
    if level == 0:
        print(label)
    else:
        print("|   " * (level - 1) + "|-- " + label)
    for c in n["children"]:
        print_tree(c, level + 1)
