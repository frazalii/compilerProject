# SmartLang Syntax Analyzer (Recursive Descent Parser)
# Takes the token list from the lexer, checks the grammar and builds a parse tree.
# Each grammar rule (see grammar.txt) has its own parse_ function.

TYPES = ["int", "float", "char", "bool"]

# keywords where a new statement can safely start (used in error recovery)
STATEMENT_START = ["int", "float", "char", "bool", "const", "if", "while", "return"]
GLOBAL_START = ["int", "float", "char", "bool", "const"]


class Node:
    def __init__(self, name, value=None, line=0):
        self.name = name        # grammar rule name or token type
        self.value = value      # lexeme, only for leaf nodes
        self.line = line
        self.children = []

    def add(self, child):
        self.children.append(child)


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.errors = []

    # helper functions

    def current(self):
        return self.tokens[self.pos]

    def at_end(self):
        return self.current()["type"] == "EOF"

    def advance(self):
        # return the current token and move to the next one
        token = self.current()
        if not self.at_end():
            self.pos += 1
        return token

    def check(self, value):
        # check if current token is a given keyword, operator or delimiter
        token = self.current()
        if token["type"] in ["KEYWORD", "OPERATOR", "DELIMITER"]:
            return token["value"] == value
        return False

    def check_any(self, values):
        for value in values:
            if self.check(value):
                return True
        return False

    def check_type(self):
        token = self.current()
        return token["type"] == "KEYWORD" and token["value"] in TYPES

    def leaf(self, token):
        # make a leaf node from a token
        return Node(token["type"], token["value"], token["line"])

    def found_text(self):
        token = self.current()
        if token["type"] == "EOF":
            return "end of file"
        return "'" + token["value"] + "'"

    def error(self, message, line=None):
        if line is None:
            line = self.current()["line"]
        self.errors.append("Line " + str(line) + ": " + message)
        raise ParseError()

    def expect(self, value):
        if self.check(value):
            return self.leaf(self.advance())
        # report on the line of the previous token, where the missing symbol belongs
        line = self.current()["line"]
        if self.pos > 0:
            line = self.tokens[self.pos - 1]["line"]
        self.error("Expected '" + value + "' but found " + self.found_text(), line)

    def expect_identifier(self):
        if self.current()["type"] == "IDENTIFIER":
            return self.leaf(self.advance())
        self.error("Expected an identifier but found " + self.found_text())

    def synchronize(self, stop_words):
        # panic mode recovery: skip tokens until a safe place to restart
        paren_depth = 0
        brace_depth = 0
        while not self.at_end():
            token = self.current()
            if self.check("("):
                paren_depth += 1
            elif self.check(")"):
                if paren_depth > 0:
                    paren_depth -= 1
            elif self.check("{"):
                brace_depth += 1
            elif self.check("}"):
                if brace_depth == 0:
                    return          # end of the current block, let the block handle it
                brace_depth -= 1
                if brace_depth == 0:
                    self.advance()  # skipped a complete { ... } part
                    return
            elif paren_depth == 0 and brace_depth == 0:
                if self.check(";"):
                    self.advance()
                    return
                if token["type"] == "KEYWORD" and token["value"] in stop_words:
                    return
            self.advance()

    # program and declarations

    def parse_program(self):
        root = Node("Program", None, 1)
        while not self.at_end():
            start_pos = self.pos
            try:
                root.add(self.parse_global_declaration())
            except ParseError:
                self.synchronize(GLOBAL_START)
                # make sure we always move forward
                if self.pos == start_pos:
                    self.advance()
        return root

    def parse_global_declaration(self):
        if self.check("const"):
            return self.parse_const_declaration()
        if not self.check_type():
            self.error("Expected a declaration (variable, constant or function) but found " + self.found_text())
        type_node = self.parse_type()
        name_node = self.expect_identifier()
        # after the name, '(' means a function, otherwise a variable
        if self.check("("):
            return self.parse_function_rest(type_node, name_node)
        return self.parse_variable_rest(type_node, name_node)

    def parse_type(self):
        if self.check_type():
            token = self.advance()
            return Node("Type", token["value"], token["line"])
        self.error("Expected a data type but found " + self.found_text())

    # VarDecl children: Type, IDENTIFIER, [ "=", expression ], ";"
    def parse_variable_declaration(self):
        type_node = self.parse_type()
        name_node = self.expect_identifier()
        if self.check("("):
            self.error("Functions can only be declared at global level")
        return self.parse_variable_rest(type_node, name_node)

    def parse_variable_rest(self, type_node, name_node):
        node = Node("VarDecl", None, type_node.line)
        node.add(type_node)
        node.add(name_node)
        if self.check("="):
            node.add(self.leaf(self.advance()))
            node.add(self.parse_expression())
        node.add(self.expect(";"))
        return node

    # ConstDecl children: "const", Type, IDENTIFIER, "=", expression, ";"
    def parse_const_declaration(self):
        node = Node("ConstDecl", None, self.current()["line"])
        node.add(self.expect("const"))
        node.add(self.parse_type())
        node.add(self.expect_identifier())
        node.add(self.expect("="))      # a constant must get a value
        node.add(self.parse_expression())
        node.add(self.expect(";"))
        return node

    # FunctionDecl children: Type, IDENTIFIER, "(", ParamList, ")", Block
    def parse_function_rest(self, type_node, name_node):
        node = Node("FunctionDecl", None, type_node.line)
        node.add(type_node)
        node.add(name_node)
        node.add(self.expect("("))
        node.add(self.parse_param_list())
        node.add(self.expect(")"))
        node.add(self.parse_block())
        return node

    def parse_param_list(self):
        node = Node("ParamList", None, self.current()["line"])
        if self.check(")"):
            return node     # no parameters
        node.add(self.parse_param())
        while self.check(","):
            node.add(self.leaf(self.advance()))
            node.add(self.parse_param())
        return node

    def parse_param(self):
        node = Node("Param", None, self.current()["line"])
        node.add(self.parse_type())
        node.add(self.expect_identifier())
        return node

    # statements

    # Block children: "{", statements..., "}"
    def parse_block(self):
        node = Node("Block", None, self.current()["line"])
        node.add(self.expect("{"))
        while not self.check("}") and not self.at_end():
            start_pos = self.pos
            try:
                node.add(self.parse_statement())
            except ParseError:
                self.synchronize(STATEMENT_START)
                if self.pos == start_pos:
                    self.advance()
        node.add(self.expect("}"))
        return node

    def parse_statement(self):
        if self.check_type():
            return self.parse_variable_declaration()
        if self.check("const"):
            return self.parse_const_declaration()
        if self.check("if"):
            return self.parse_if()
        if self.check("while"):
            return self.parse_while()
        if self.check("return"):
            return self.parse_return()
        if self.check("{"):
            return self.parse_block()
        if self.current()["type"] == "IDENTIFIER":
            return self.parse_identifier_statement()
        if self.check("for"):
            self.error("'for' loop is not supported in SmartLang, use 'while' instead")
        if self.check("else"):
            self.error("'else' without a matching 'if'")
        self.error("Unexpected " + self.found_text() + " at start of statement")

    # Assignment children: IDENTIFIER, "=", expression, ";"
    # CallStmt children:   FunctionCall, ";"
    def parse_identifier_statement(self):
        name_node = self.leaf(self.advance())
        if self.check("="):
            node = Node("Assignment", None, name_node.line)
            node.add(name_node)
            node.add(self.leaf(self.advance()))
            node.add(self.parse_expression())
            node.add(self.expect(";"))
            return node
        if self.check("("):
            node = Node("CallStmt", None, name_node.line)
            node.add(self.parse_call_rest(name_node))
            node.add(self.expect(";"))
            return node
        self.error("Expected '=' or '(' after '" + name_node.value + "' but found " + self.found_text())

    # IfStmt children: "if", "(", expression, ")", Block, [ "else", Block or IfStmt ]
    def parse_if(self):
        node = Node("IfStmt", None, self.current()["line"])
        node.add(self.expect("if"))
        node.add(self.expect("("))
        node.add(self.parse_expression())
        node.add(self.expect(")"))
        node.add(self.parse_block())
        if self.check("else"):
            node.add(self.leaf(self.advance()))
            # else if is just an if statement inside the else part
            if self.check("if"):
                node.add(self.parse_if())
            else:
                node.add(self.parse_block())
        return node

    # WhileStmt children: "while", "(", expression, ")", Block
    def parse_while(self):
        node = Node("WhileStmt", None, self.current()["line"])
        node.add(self.expect("while"))
        node.add(self.expect("("))
        node.add(self.parse_expression())
        node.add(self.expect(")"))
        node.add(self.parse_block())
        return node

    # ReturnStmt children: "return", expression, ";"
    def parse_return(self):
        node = Node("ReturnStmt", None, self.current()["line"])
        node.add(self.expect("return"))
        node.add(self.parse_expression())
        node.add(self.expect(";"))
        return node

    # FunctionCall children: IDENTIFIER, "(", ArgList, ")"
    def parse_call_rest(self, name_node):
        node = Node("FunctionCall", None, name_node.line)
        node.add(name_node)
        node.add(self.expect("("))
        node.add(self.parse_arg_list())
        node.add(self.expect(")"))
        return node

    def parse_arg_list(self):
        node = Node("ArgList", None, self.current()["line"])
        if self.check(")"):
            return node     # no arguments
        node.add(self.parse_expression())
        while self.check(","):
            node.add(self.leaf(self.advance()))
            node.add(self.parse_expression())
        return node

    # expressions, from lowest to highest precedence
    # each binary node has children: left, operator, right

    def parse_expression(self):
        return self.parse_or()

    def binary_node(self, name, left, op, right):
        node = Node(name, None, op.line)
        node.add(left)
        node.add(op)
        node.add(right)
        return node

    def parse_or(self):
        left = self.parse_and()
        while self.check("||"):
            op = self.leaf(self.advance())
            right = self.parse_and()
            left = self.binary_node("OrExpr", left, op, right)
        return left

    def parse_and(self):
        left = self.parse_equality()
        while self.check("&&"):
            op = self.leaf(self.advance())
            right = self.parse_equality()
            left = self.binary_node("AndExpr", left, op, right)
        return left

    def parse_equality(self):
        left = self.parse_relational()
        while self.check_any(["==", "!="]):
            op = self.leaf(self.advance())
            right = self.parse_relational()
            left = self.binary_node("EqualityExpr", left, op, right)
        return left

    def parse_relational(self):
        left = self.parse_additive()
        while self.check_any(["<", ">", "<=", ">="]):
            op = self.leaf(self.advance())
            right = self.parse_additive()
            left = self.binary_node("RelationalExpr", left, op, right)
        return left

    def parse_additive(self):
        left = self.parse_term()
        while self.check_any(["+", "-"]):
            op = self.leaf(self.advance())
            right = self.parse_term()
            left = self.binary_node("AdditiveExpr", left, op, right)
        return left

    def parse_term(self):
        left = self.parse_unary()
        while self.check_any(["*", "/", "%"]):
            op = self.leaf(self.advance())
            right = self.parse_unary()
            left = self.binary_node("MultiplicativeExpr", left, op, right)
        return left

    # UnaryExpr children: operator, operand
    def parse_unary(self):
        if self.check_any(["!", "-"]):
            op = self.leaf(self.advance())
            node = Node("UnaryExpr", None, op.line)
            node.add(op)
            node.add(self.parse_unary())
            return node
        return self.parse_factor()

    def parse_factor(self):
        token = self.current()

        if token["type"] in ["INT_LITERAL", "FLOAT_LITERAL", "CHAR_LITERAL"]:
            return self.leaf(self.advance())

        if self.check_any(["true", "false"]):
            token = self.advance()
            return Node("BOOL_LITERAL", token["value"], token["line"])

        if token["type"] == "IDENTIFIER":
            name_node = self.leaf(self.advance())
            # identifier followed by '(' is a function call
            if self.check("("):
                return self.parse_call_rest(name_node)
            return name_node

        # ParenExpr children: "(", expression, ")"
        if self.check("("):
            node = Node("ParenExpr", None, token["line"])
            node.add(self.leaf(self.advance()))
            node.add(self.parse_expression())
            node.add(self.expect(")"))
            return node

        self.error("Expected an expression but found " + self.found_text())


def print_tree(node, level=0):
    if node.value is None:
        label = node.name
    else:
        label = node.name + ": " + node.value

    if level == 0:
        print(label)
    else:
        print("|   " * (level - 1) + "|-- " + label)

    for child in node.children:
        print_tree(child, level + 1)
