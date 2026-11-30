# SmartLang Lexical Analyzer
# Reads the source code character by character and breaks it into tokens.

KEYWORDS = ["int", "float", "char", "bool", "const",
            "if", "else", "for", "while", "return", "true", "false"]

# two character operators are checked before one character operators
TWO_CHAR_OPERATORS = ["==", "!=", "<=", ">=", "&&", "||"]
ONE_CHAR_OPERATORS = ["+", "-", "*", "/", "%", "=", "<", ">", "!"]
DELIMITERS = ["(", ")", "{", "}", ";", ","]


def is_letter(ch):
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_"


def is_digit(ch):
    return "0" <= ch <= "9"


def make_token(token_type, value, line_num):
    return {"type": token_type, "value": value, "line": line_num}


def read_number(source, i, line_num, tokens, errors):
    start = i
    # read digits, dots and letters together so bad lexemes like 12.5.3 or 2x are caught
    while i < len(source) and (is_digit(source[i]) or is_letter(source[i]) or source[i] == "."):
        i += 1
    lexeme = source[start:i]

    if lexeme.isdigit():
        tokens.append(make_token("INT_LITERAL", lexeme, line_num))
    elif is_float(lexeme):
        tokens.append(make_token("FLOAT_LITERAL", lexeme, line_num))
    else:
        errors.append("Line " + str(line_num) + ": Invalid token '" + lexeme + "' (malformed number or identifier)")
    return i


def is_float(lexeme):
    # a float must look like digits.digits (example: 3.14)
    parts = lexeme.split(".")
    if len(parts) != 2:
        return False
    if parts[0].isdigit() and parts[1].isdigit():
        return True
    return False


def read_char(source, i, line_num, tokens, errors):
    start = i
    i += 1  # skip opening quote
    while i < len(source) and source[i] != "'" and source[i] != "\n":
        i += 1

    if i < len(source) and source[i] == "'":
        i += 1  # skip closing quote
        lexeme = source[start:i]
        # a valid char literal has exactly one character between the quotes
        if len(lexeme) == 3:
            tokens.append(make_token("CHAR_LITERAL", lexeme, line_num))
        else:
            errors.append("Line " + str(line_num) + ": Invalid character literal " + lexeme)
    else:
        errors.append("Line " + str(line_num) + ": Unterminated character literal " + source[start:i])
    return i


def tokenize(source):
    tokens = []
    errors = []
    i = 0
    line_num = 1

    while i < len(source):
        ch = source[i]

        # count lines for error reporting
        if ch == "\n":
            line_num += 1
            i += 1

        # skip spaces and tabs
        elif ch == " " or ch == "\t" or ch == "\r":
            i += 1

        # skip single line comment
        elif ch == "/" and i + 1 < len(source) and source[i + 1] == "/":
            while i < len(source) and source[i] != "\n":
                i += 1

        # identifier or keyword
        elif is_letter(ch):
            start = i
            while i < len(source) and (is_letter(source[i]) or is_digit(source[i])):
                i += 1
            word = source[start:i]

            # check if the word is a keyword
            if word in KEYWORDS:
                tokens.append(make_token("KEYWORD", word, line_num))
            else:
                tokens.append(make_token("IDENTIFIER", word, line_num))

        # int or float literal
        elif is_digit(ch):
            i = read_number(source, i, line_num, tokens, errors)

        # char literal like 'a'
        elif ch == "'":
            i = read_char(source, i, line_num, tokens, errors)

        elif source[i:i + 2] in TWO_CHAR_OPERATORS:
            tokens.append(make_token("OPERATOR", source[i:i + 2], line_num))
            i += 2

        elif ch in ONE_CHAR_OPERATORS:
            tokens.append(make_token("OPERATOR", ch, line_num))
            i += 1

        elif ch in DELIMITERS:
            tokens.append(make_token("DELIMITER", ch, line_num))
            i += 1

        # anything else is an invalid token
        else:
            errors.append("Line " + str(line_num) + ": Invalid token '" + ch + "'")
            i += 1

    # end of file marker, the parser uses it to know when to stop
    tokens.append(make_token("EOF", "EOF", line_num))
    return tokens, errors


def print_tokens(tokens):
    print("Line".ljust(6) + "Type".ljust(16) + "Lexeme")
    print("-" * 40)
    for token in tokens:
        if token["type"] == "EOF":
            continue
        print(str(token["line"]).ljust(6) + token["type"].ljust(16) + token["value"])
    print("-" * 40)
    print("Total tokens: " + str(len(tokens) - 1))
