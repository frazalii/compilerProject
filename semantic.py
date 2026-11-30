import symbol_table as st

nums = ["int", "float"]
errors = []
cur_func = None
global_names = []


def analyze(tree):
    global errors, cur_func, global_names
    errors = []
    cur_func = None
    global_names = []
    for d in tree["children"]:
        if d["name"] == "ConstDecl":
            global_names.append(d["children"][2]["value"])
        else:
            global_names.append(d["children"][1]["value"])

    st.reset()
    st.enter_scope("global")
    for d in tree["children"]:
        if d["name"] == "FunctionDecl":
            check_function(d)
        else:
            check_statement(d)
    st.exit_scope()
    return errors


def error(line, msg):
    errors.append("Line " + str(line) + ": " + msg)


def compatible(target, val):
    if target == val:
        return True
    if target == "float" and val == "int":
        return True
    return False


def inside(block):
    return block["children"][1:-1]


def declare(name_node, typ, kind):
    name = name_node["value"]
    tac = name
    # local with the same name as a global or an outer variable gets its own name in the TAC
    if st.level() > 0 and (name in global_names or st.lookup(name) is not None):
        tac = "_" + name + "_" + str(st.level())
    name_node["tac"] = tac
    return st.insert(name, {"kind": kind, "type": typ, "line": name_node["line"], "tac": tac})


def check_assign_type(target, val, name, line):
    if val == "error":
        return
    if not compatible(target, val):
        error(line, "Type mismatch: cannot assign " + val + " to " + target + " '" + name + "'")


def widen(expr, target, val):
    if target == "float" and val == "int":
        expr["to_float"] = True


def check_condition(typ, stmt, line):
    if typ != "bool" and typ != "error":
        error(line, "Condition of '" + stmt + "' must be bool but got " + typ)


def always_returns(s):
    if s["name"] == "ReturnStmt":
        return True
    if s["name"] == "Block":
        stmts = inside(s)
        if len(stmts) == 0:
            return False
        return always_returns(stmts[-1])
    if s["name"] == "IfStmt" and len(s["children"]) > 5:
        return always_returns(s["children"][4]) and always_returns(s["children"][6])
    return False


def check_function(fn):
    global cur_func
    kids = fn["children"]
    ret = kids[0]["value"]
    name = kids[1]["value"]

    params = []
    for c in kids[3]["children"]:
        if c["name"] == "Param":
            params.append(c)
    ptypes = []
    for p in params:
        ptypes.append(p["children"][0]["value"])

    info = {"kind": "function", "type": ret, "line": fn["line"], "params": ptypes}
    if not st.insert(name, info):
        error(fn["line"], "Function '" + name + "' is already declared")

    st.enter_scope("function " + name)
    cur_func = {"name": name, "type": ret}

    for p in params:
        pname = p["children"][1]
        if not declare(pname, p["children"][0]["value"], "parameter"):
            error(p["line"], "Parameter '" + pname["value"] + "' is declared more than once")

    stmts = inside(kids[5])
    for s in stmts:
        check_statement(s)
    if len(stmts) == 0 or not always_returns(stmts[-1]):
        error(kids[5]["children"][-1]["line"], "Function '" + name + "' must end with a return statement")

    cur_func = None
    st.exit_scope()


def check_block(block, scope_name):
    st.enter_scope(scope_name)
    for s in inside(block):
        check_statement(s)
    st.exit_scope()


def check_statement(s):
    if s["name"] == "VarDecl":
        check_var_decl(s)
    elif s["name"] == "ConstDecl":
        check_const_decl(s)
    elif s["name"] == "Assignment":
        check_assignment(s)
    elif s["name"] == "IfStmt":
        check_if(s)
    elif s["name"] == "WhileStmt":
        check_while(s)
    elif s["name"] == "ReturnStmt":
        check_return(s)
    elif s["name"] == "CallStmt":
        check_call(s["children"][0])
    elif s["name"] == "Block":
        check_block(s, "block (line " + str(s["line"]) + ")")


def check_var_decl(n):
    kids = n["children"]
    typ = kids[0]["value"]
    name = kids[1]["value"]
    if len(kids) == 5:
        val = get_type(kids[3])
        check_assign_type(typ, val, name, n["line"])
        widen(kids[3], typ, val)
    if not declare(kids[1], typ, "variable"):
        error(n["line"], "'" + name + "' is already declared in this scope")


def check_const_decl(n):
    kids = n["children"]
    typ = kids[1]["value"]
    name = kids[2]["value"]
    val = get_type(kids[4])
    check_assign_type(typ, val, name, n["line"])
    widen(kids[4], typ, val)
    if not declare(kids[2], typ, "constant"):
        error(n["line"], "'" + name + "' is already declared in this scope")


def check_assignment(n):
    target = n["children"][0]
    name = target["value"]
    val = get_type(n["children"][2])
    info = st.lookup(name)

    if info is None:
        error(n["line"], "Undeclared variable '" + name + "' (not declared or out of scope)")
    elif info["kind"] == "constant":
        error(n["line"], "Cannot assign to constant '" + name + "'")
    elif info["kind"] == "function":
        error(n["line"], "Cannot assign to function '" + name + "'")
    else:
        target["tac"] = info["tac"]
        check_assign_type(info["type"], val, name, n["line"])
        widen(n["children"][2], info["type"], val)


def check_if(n):
    kids = n["children"]
    check_condition(get_type(kids[2]), "if", n["line"])
    check_block(kids[4], "if block (line " + str(n["line"]) + ")")
    if len(kids) > 5:
        if kids[6]["name"] == "IfStmt":
            check_if(kids[6])
        else:
            check_block(kids[6], "else block (line " + str(kids[6]["line"]) + ")")


def check_while(n):
    check_condition(get_type(n["children"][2]), "while", n["line"])
    check_block(n["children"][4], "while block (line " + str(n["line"]) + ")")


def check_return(n):
    val = get_type(n["children"][1])
    if val != "error" and not compatible(cur_func["type"], val):
        error(n["line"], "Return type mismatch: function '" + cur_func["name"] + "' must return "
              + cur_func["type"] + " but returns " + val)
    widen(n["children"][1], cur_func["type"], val)


def check_call(n):
    name = n["children"][0]["value"]
    arg_nodes = []
    args = []
    for c in n["children"][2]["children"]:
        if c["name"] != "DELIMITER":
            arg_nodes.append(c)
            args.append(get_type(c))

    info = st.lookup(name)
    if info is None:
        error(n["line"], "Undeclared function '" + name + "'")
        return "error"
    if info["kind"] != "function":
        error(n["line"], "'" + name + "' is not a function")
        return "error"

    params = info["params"]
    if len(args) != len(params):
        error(n["line"], "Function '" + name + "' expects " + str(len(params)) + " argument(s) but got " + str(len(args)))
    else:
        for i in range(len(params)):
            if args[i] != "error" and not compatible(params[i], args[i]):
                error(n["line"], "Argument " + str(i + 1) + " of '" + name + "' must be " + params[i] + " but got " + args[i])
            else:
                widen(arg_nodes[i], params[i], args[i])
    return info["type"]


def get_type(n):
    nm = n["name"]
    if nm == "INT_LITERAL":
        return "int"
    if nm == "FLOAT_LITERAL":
        return "float"
    if nm == "CHAR_LITERAL":
        return "char"
    if nm == "BOOL_LITERAL":
        return "bool"
    if nm == "IDENTIFIER":
        return get_id_type(n)
    if nm == "ParenExpr":
        return get_type(n["children"][1])
    if nm == "FunctionCall":
        return check_call(n)
    if nm == "UnaryExpr":
        return get_unary_type(n)
    return get_binary_type(n)


def get_id_type(n):
    info = st.lookup(n["value"])
    if info is None:
        error(n["line"], "Undeclared variable '" + n["value"] + "' (not declared or out of scope)")
        return "error"
    if info["kind"] == "function":
        error(n["line"], "'" + n["value"] + "' is a function, it must be called with ()")
        return "error"
    n["tac"] = info["tac"]
    return info["type"]


def get_unary_type(n):
    op = n["children"][0]["value"]
    val = get_type(n["children"][1])
    if val == "error":
        return "error"
    if op == "-" and val in nums:
        return val
    if op == "!" and val == "bool":
        return "bool"
    error(n["line"], "Type mismatch: operator '" + op + "' cannot be applied to " + val)
    return "error"


def get_binary_type(n):
    left = get_type(n["children"][0])
    op = n["children"][1]["value"]
    right = get_type(n["children"][2])
    if left == "error" or right == "error":
        return "error"

    both_num = left in nums and right in nums
    if op == "+" or op == "-" or op == "*" or op == "/":
        if both_num:
            if left == "float" or right == "float":
                return "float"
            return "int"
    elif op == "%":
        if left == "int" and right == "int":
            return "int"
    elif op == "<" or op == ">" or op == "<=" or op == ">=":
        if both_num:
            return "bool"
    elif op == "==" or op == "!=":
        if both_num or left == right:
            return "bool"
    elif op == "&&" or op == "||":
        if left == "bool" and right == "bool":
            return "bool"

    error(n["line"], "Type mismatch: operator '" + op + "' cannot be applied to " + left + " and " + right)
    return "error"
