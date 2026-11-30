# SmartLang Intermediate Code Generator
# Walks the parse tree of a valid program and produces Three Address Code (TAC).

class TACGenerator:
    def __init__(self):
        self.code = []
        self.temp_count = 0
        self.label_count = 0

    def new_temp(self):
        self.temp_count += 1
        return "t" + str(self.temp_count)

    def new_label(self):
        self.label_count += 1
        return "L" + str(self.label_count)

    def emit(self, instruction):
        self.code.append("    " + instruction)

    def emit_label(self, label):
        self.code.append(label + ":")

    def generate(self, program):
        for declaration in program.children:
            if declaration.name == "FunctionDecl":
                self.gen_function(declaration)
            else:
                self.gen_statement(declaration)
        return self.code

    # functions and blocks

    def gen_function(self, node):
        name = node.children[1].value
        param_names = []
        for child in node.children[3].children:
            if child.name == "Param":
                param_names.append(child.children[1].value)

        self.code.append("")
        self.code.append("func " + name + "(" + ", ".join(param_names) + "):")
        self.gen_block(node.children[5])
        self.code.append("end func " + name)

    def gen_block(self, block):
        # skip the "{" and "}" children
        for statement in block.children[1:len(block.children) - 1]:
            self.gen_statement(statement)

    # statements

    def gen_statement(self, node):
        if node.name == "VarDecl":
            # only declarations with a value produce code
            if len(node.children) == 5:
                value = self.gen_expr(node.children[3])
                self.emit(node.children[1].value + " = " + value)
        elif node.name == "ConstDecl":
            value = self.gen_expr(node.children[4])
            self.emit(node.children[2].value + " = " + value)
        elif node.name == "Assignment":
            value = self.gen_expr(node.children[2])
            self.emit(node.children[0].value + " = " + value)
        elif node.name == "IfStmt":
            self.gen_if(node)
        elif node.name == "WhileStmt":
            self.gen_while(node)
        elif node.name == "ReturnStmt":
            value = self.gen_expr(node.children[1])
            self.emit("return " + value)
        elif node.name == "CallStmt":
            self.gen_call(node.children[0], False)
        elif node.name == "Block":
            self.gen_block(node)

    def gen_if(self, node):
        condition = self.gen_expr(node.children[2])
        false_label = self.new_label()
        # jump over the if block when condition is false
        self.emit("ifFalse " + condition + " goto " + false_label)
        self.gen_block(node.children[4])

        if len(node.children) > 5:
            end_label = self.new_label()
            self.emit("goto " + end_label)
            self.emit_label(false_label)
            else_part = node.children[6]
            if else_part.name == "IfStmt":
                self.gen_if(else_part)
            else:
                self.gen_block(else_part)
            self.emit_label(end_label)
        else:
            self.emit_label(false_label)

    def gen_while(self, node):
        start_label = self.new_label()
        end_label = self.new_label()
        self.emit_label(start_label)
        condition = self.gen_expr(node.children[2])
        # leave the loop when condition is false
        self.emit("ifFalse " + condition + " goto " + end_label)
        self.gen_block(node.children[4])
        self.emit("goto " + start_label)
        self.emit_label(end_label)

    # expressions
    # gen_expr returns the name that holds the result (variable, literal or temp)

    def gen_expr(self, node):
        if node.name in ["INT_LITERAL", "FLOAT_LITERAL", "CHAR_LITERAL", "BOOL_LITERAL", "IDENTIFIER"]:
            return node.value

        if node.name == "ParenExpr":
            return self.gen_expr(node.children[1])

        if node.name == "FunctionCall":
            return self.gen_call(node, True)

        if node.name == "UnaryExpr":
            operand = self.gen_expr(node.children[1])
            temp = self.new_temp()
            self.emit(temp + " = " + node.children[0].value + operand)
            return temp

        # binary expression: left, operator, right
        left = self.gen_expr(node.children[0])
        right = self.gen_expr(node.children[2])
        temp = self.new_temp()
        self.emit(temp + " = " + left + " " + node.children[1].value + " " + right)
        return temp

    def gen_call(self, node, need_result):
        name = node.children[0].value

        # evaluate all arguments first, then pass them
        values = []
        for child in node.children[2].children:
            if child.name != "DELIMITER":
                values.append(self.gen_expr(child))
        for value in values:
            self.emit("param " + value)

        count = str(len(values))
        if need_result:
            temp = self.new_temp()
            self.emit(temp + " = call " + name + ", " + count)
            return temp
        self.emit("call " + name + ", " + count)
        return None
