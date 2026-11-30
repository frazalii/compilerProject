# SmartLang Semantic Analyzer
# Walks the parse tree, fills the symbol table and checks types, scopes and functions.

from symbol_table import SymbolTable

NUMERIC_TYPES = ["int", "float"]


class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors = []
        self.current_function = None    # function whose body is being checked

    def error(self, line, message):
        self.errors.append("Line " + str(line) + ": " + message)

    def analyze(self, program):
        self.symbol_table.enter_scope("global")
        for declaration in program.children:
            if declaration.name == "FunctionDecl":
                self.check_function(declaration)
            else:
                self.check_statement(declaration)
        self.symbol_table.exit_scope()

    # helper functions

    def is_compatible(self, target_type, value_type):
        # same type is fine, int can be widened to float
        if target_type == value_type:
            return True
        if target_type == "float" and value_type == "int":
            return True
        return False

    def get_block_statements(self, block):
        # skip the "{" and "}" children
        return block.children[1:len(block.children) - 1]

    def declare(self, name, info, line):
        if not self.symbol_table.insert(name, info):
            self.error(line, "'" + name + "' is already declared in this scope")

    def check_assignment_type(self, target_type, value_type, name, line):
        if value_type == "error":
            return      # error already reported inside the expression
        if not self.is_compatible(target_type, value_type):
            self.error(line, "Type mismatch: cannot assign " + value_type + " to "
                       + target_type + " '" + name + "'")

    def check_condition(self, condition_type, statement_name, line):
        if condition_type != "bool" and condition_type != "error":
            self.error(line, "Condition of '" + statement_name + "' must be bool but got " + condition_type)

    # functions and blocks

    def check_function(self, node):
        return_type = node.children[0].value
        name = node.children[1].value
        param_list = node.children[3]
        body = node.children[5]

        # collect parameter nodes (skip the commas)
        params = []
        for child in param_list.children:
            if child.name == "Param":
                params.append(child)

        param_types = []
        for param in params:
            param_types.append(param.children[0].value)

        # add function before checking the body, so recursion works
        info = {"kind": "function", "type": return_type, "line": node.line, "params": param_types}
        if not self.symbol_table.insert(name, info):
            self.error(node.line, "Function '" + name + "' is already declared")

        # parameters and body share one new scope
        self.symbol_table.enter_scope("function " + name)
        self.current_function = {"name": name, "type": return_type}

        for param in params:
            param_type = param.children[0].value
            param_name = param.children[1].value
            param_info = {"kind": "parameter", "type": param_type, "line": param.line}
            if not self.symbol_table.insert(param_name, param_info):
                self.error(param.line, "Parameter '" + param_name + "' is declared more than once")

        statements = self.get_block_statements(body)
        for statement in statements:
            self.check_statement(statement)

        # function body must end with a return statement
        if len(statements) == 0 or statements[-1].name != "ReturnStmt":
            closing_line = body.children[-1].line
            self.error(closing_line, "Function '" + name + "' must end with a return statement")

        self.current_function = None
        self.symbol_table.exit_scope()

    def check_block(self, block, scope_name):
        self.symbol_table.enter_scope(scope_name)
        for statement in self.get_block_statements(block):
            self.check_statement(statement)
        self.symbol_table.exit_scope()

    # statements

    def check_statement(self, node):
        if node.name == "VarDecl":
            self.check_var_decl(node)
        elif node.name == "ConstDecl":
            self.check_const_decl(node)
        elif node.name == "Assignment":
            self.check_assignment(node)
        elif node.name == "IfStmt":
            self.check_if(node)
        elif node.name == "WhileStmt":
            self.check_while(node)
        elif node.name == "ReturnStmt":
            self.check_return(node)
        elif node.name == "CallStmt":
            self.check_call(node.children[0])
        elif node.name == "Block":
            self.check_block(node, "block (line " + str(node.line) + ")")

    def check_var_decl(self, node):
        var_type = node.children[0].value
        name = node.children[1].value
        # check the initial value if there is one
        if len(node.children) == 5:
            value_type = self.get_type(node.children[3])
            self.check_assignment_type(var_type, value_type, name, node.line)
        info = {"kind": "variable", "type": var_type, "line": node.line}
        self.declare(name, info, node.line)

    def check_const_decl(self, node):
        const_type = node.children[1].value
        name = node.children[2].value
        value_type = self.get_type(node.children[4])
        self.check_assignment_type(const_type, value_type, name, node.line)
        info = {"kind": "constant", "type": const_type, "line": node.line}
        self.declare(name, info, node.line)

    def check_assignment(self, node):
        name = node.children[0].value
        value_type = self.get_type(node.children[2])
        info = self.symbol_table.lookup(name)

        if info is None:
            self.error(node.line, "Undeclared variable '" + name + "' (not declared or out of scope)")
            return
        if info["kind"] == "constant":
            self.error(node.line, "Cannot assign to constant '" + name + "'")
            return
        if info["kind"] == "function":
            self.error(node.line, "Cannot assign to function '" + name + "'")
            return
        self.check_assignment_type(info["type"], value_type, name, node.line)

    def check_if(self, node):
        condition_type = self.get_type(node.children[2])
        self.check_condition(condition_type, "if", node.line)
        self.check_block(node.children[4], "if block (line " + str(node.line) + ")")

        # check the else part if there is one
        if len(node.children) > 5:
            else_part = node.children[6]
            if else_part.name == "IfStmt":
                self.check_if(else_part)
            else:
                self.check_block(else_part, "else block (line " + str(else_part.line) + ")")

    def check_while(self, node):
        condition_type = self.get_type(node.children[2])
        self.check_condition(condition_type, "while", node.line)
        self.check_block(node.children[4], "while block (line " + str(node.line) + ")")

    def check_return(self, node):
        value_type = self.get_type(node.children[1])
        if value_type == "error":
            return
        expected_type = self.current_function["type"]
        if not self.is_compatible(expected_type, value_type):
            self.error(node.line, "Return type mismatch: function '" + self.current_function["name"]
                       + "' must return " + expected_type + " but returns " + value_type)

    def check_call(self, node):
        name = node.children[0].value
        arg_list = node.children[2]

        # find the type of every argument (skip the commas)
        arg_types = []
        for child in arg_list.children:
            if child.name != "DELIMITER":
                arg_types.append(self.get_type(child))

        info = self.symbol_table.lookup(name)
        if info is None:
            self.error(node.line, "Undeclared function '" + name + "'")
            return "error"
        if info["kind"] != "function":
            self.error(node.line, "'" + name + "' is not a function")
            return "error"

        expected = info["params"]
        if len(arg_types) != len(expected):
            self.error(node.line, "Function '" + name + "' expects " + str(len(expected))
                       + " argument(s) but got " + str(len(arg_types)))
        else:
            for i in range(len(expected)):
                if arg_types[i] != "error" and not self.is_compatible(expected[i], arg_types[i]):
                    self.error(node.line, "Argument " + str(i + 1) + " of '" + name + "' must be "
                               + expected[i] + " but got " + arg_types[i])
        return info["type"]

    # expressions
    # get_type returns "int", "float", "char", "bool" or "error"

    def get_type(self, node):
        if node.name == "INT_LITERAL":
            return "int"
        if node.name == "FLOAT_LITERAL":
            return "float"
        if node.name == "CHAR_LITERAL":
            return "char"
        if node.name == "BOOL_LITERAL":
            return "bool"
        if node.name == "IDENTIFIER":
            return self.get_identifier_type(node)
        if node.name == "ParenExpr":
            return self.get_type(node.children[1])
        if node.name == "FunctionCall":
            return self.check_call(node)
        if node.name == "UnaryExpr":
            return self.get_unary_type(node)
        # otherwise it is a binary expression: left, operator, right
        return self.get_binary_type(node)

    def get_identifier_type(self, node):
        info = self.symbol_table.lookup(node.value)
        if info is None:
            self.error(node.line, "Undeclared variable '" + node.value + "' (not declared or out of scope)")
            return "error"
        if info["kind"] == "function":
            self.error(node.line, "'" + node.value + "' is a function, it must be called with ()")
            return "error"
        return info["type"]

    def get_unary_type(self, node):
        op = node.children[0].value
        operand_type = self.get_type(node.children[1])
        if operand_type == "error":
            return "error"

        if op == "-" and operand_type in NUMERIC_TYPES:
            return operand_type
        if op == "!" and operand_type == "bool":
            return "bool"

        self.error(node.line, "Type mismatch: operator '" + op + "' cannot be applied to " + operand_type)
        return "error"

    def get_binary_type(self, node):
        left_type = self.get_type(node.children[0])
        op = node.children[1].value
        right_type = self.get_type(node.children[2])

        # do not report again if an operand already had an error
        if left_type == "error" or right_type == "error":
            return "error"

        both_numeric = left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES

        if op in ["+", "-", "*", "/"]:
            if both_numeric:
                if left_type == "float" or right_type == "float":
                    return "float"
                return "int"
        elif op == "%":
            if left_type == "int" and right_type == "int":
                return "int"
        elif op in ["<", ">", "<=", ">="]:
            if both_numeric:
                return "bool"
        elif op in ["==", "!="]:
            if both_numeric or left_type == right_type:
                return "bool"
        elif op in ["&&", "||"]:
            if left_type == "bool" and right_type == "bool":
                return "bool"

        self.error(node.line, "Type mismatch: operator '" + op + "' cannot be applied to "
                   + left_type + " and " + right_type)
        return "error"
