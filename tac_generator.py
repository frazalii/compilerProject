code = []
temp_count = 0
label_count = 0


def generate(tree):
    global code, temp_count, label_count
    code = []
    temp_count = 0
    label_count = 0
    for d in tree["children"]:
        if d["name"] == "FunctionDecl":
            gen_function(d)
        else:
            gen_statement(d)
    return code


def new_temp():
    global temp_count
    temp_count += 1
    return "_t" + str(temp_count)


def new_label():
    global label_count
    label_count += 1
    return "L" + str(label_count)


def emit(s):
    code.append("    " + s)


def name_of(n):
    # semantic analyzer saved the TAC name here (it is different if the variable shadows another one)
    if "tac" in n:
        return n["tac"]
    return n["value"]


def gen_function(fn):
    kids = fn["children"]
    params = []
    for p in kids[3]["children"]:
        if p["name"] == "Param":
            params.append(name_of(p["children"][1]))

    code.append("")
    code.append("func " + kids[1]["value"] + "(" + ", ".join(params) + "):")
    gen_block(kids[5])
    code.append("end func " + kids[1]["value"])


def gen_block(b):
    for s in b["children"][1:-1]:
        gen_statement(s)


def gen_statement(s):
    kids = s["children"]
    if s["name"] == "VarDecl":
        if len(kids) == 5:
            emit(name_of(kids[1]) + " = " + gen_value(kids[3]))
    elif s["name"] == "ConstDecl":
        emit(name_of(kids[2]) + " = " + gen_value(kids[4]))
    elif s["name"] == "Assignment":
        emit(name_of(kids[0]) + " = " + gen_value(kids[2]))
    elif s["name"] == "IfStmt":
        gen_if(s)
    elif s["name"] == "WhileStmt":
        gen_while(s)
    elif s["name"] == "ReturnStmt":
        emit("return " + gen_value(kids[1]))
    elif s["name"] == "CallStmt":
        gen_call(kids[0], False)
    elif s["name"] == "Block":
        gen_block(s)


def gen_if(s):
    kids = s["children"]
    cond = gen_expr(kids[2])
    false_label = new_label()
    emit("ifFalse " + cond + " goto " + false_label)
    gen_block(kids[4])

    if len(kids) > 5:
        end_label = new_label()
        emit("goto " + end_label)
        code.append(false_label + ":")
        if kids[6]["name"] == "IfStmt":
            gen_if(kids[6])
        else:
            gen_block(kids[6])
        code.append(end_label + ":")
    else:
        code.append(false_label + ":")


def gen_while(s):
    start = new_label()
    end = new_label()
    code.append(start + ":")
    cond = gen_expr(s["children"][2])
    emit("ifFalse " + cond + " goto " + end)
    gen_block(s["children"][4])
    emit("goto " + start)
    code.append(end + ":")


def gen_expr(n):
    nm = n["name"]
    if nm == "IDENTIFIER":
        return name_of(n)
    if nm == "INT_LITERAL" or nm == "FLOAT_LITERAL" or nm == "CHAR_LITERAL" or nm == "BOOL_LITERAL":
        return n["value"]
    if nm == "ParenExpr":
        return gen_expr(n["children"][1])
    if nm == "FunctionCall":
        return gen_call(n, True)

    if nm == "UnaryExpr":
        val = gen_expr(n["children"][1])
        t = new_temp()
        emit(t + " = " + n["children"][0]["value"] + val)
        return t

    left = gen_expr(n["children"][0])
    right = gen_expr(n["children"][2])
    t = new_temp()
    emit(t + " = " + left + " " + n["children"][1]["value"] + " " + right)
    return t


def gen_value(n):
    val = gen_expr(n)
    if "to_float" in n:
        t = new_temp()
        emit(t + " = (float) " + val)
        return t
    return val


def gen_call(n, need_result):
    vals = []
    for c in n["children"][2]["children"]:
        if c["name"] != "DELIMITER":
            vals.append(gen_value(c))
    for v in vals:
        emit("param " + v)

    name = n["children"][0]["value"]
    if need_result:
        t = new_temp()
        emit(t + " = call " + name + ", " + str(len(vals)))
        return t
    emit("call " + name + ", " + str(len(vals)))
    return None
