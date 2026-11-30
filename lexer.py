keywords = ["int", "float", "char", "bool", "const", "if", "else", "for", "while", "return", "true", "false"]
ops2 = ["==", "!=", "<=", ">=", "&&", "||"]
ops1 = ["+", "-", "*", "/", "%", "=", "<", ">", "!"]
delims = ["(", ")", "{", "}", ";", ","]


def is_letter(c):
    return (c >= "a" and c <= "z") or (c >= "A" and c <= "Z")


def is_digit(c):
    return c >= "0" and c <= "9"


def is_float(s):
    parts = s.split(".")
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return True
    return False


def tokenize(src):
    tokens = []
    errors = []
    i = 0
    line = 1
    n = len(src)

    while i < n:
        c = src[i]

        if c == "\n":
            line += 1
            i += 1
        elif c == " " or c == "\t" or c == "\r":
            i += 1
        elif c == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1

        elif is_letter(c):
            start = i
            while i < n and (is_letter(src[i]) or is_digit(src[i]) or src[i] == "_"):
                i += 1
            word = src[start:i]
            if word in keywords:
                tokens.append({"type": "KEYWORD", "value": word, "line": line})
            else:
                tokens.append({"type": "IDENTIFIER", "value": word, "line": line})

        elif is_digit(c):
            start = i
            # read letters and dots too so stuff like 2count or 3.14.5 becomes one bad token
            while i < n and (is_digit(src[i]) or is_letter(src[i]) or src[i] == "_" or src[i] == "."):
                i += 1
            word = src[start:i]
            if word.isdigit():
                tokens.append({"type": "INT_LITERAL", "value": word, "line": line})
            elif is_float(word):
                tokens.append({"type": "FLOAT_LITERAL", "value": word, "line": line})
            else:
                errors.append("Line " + str(line) + ": Invalid token '" + word + "' (malformed number or identifier)")

        elif c == "'":
            start = i
            i += 1
            while i < n and src[i] != "'" and src[i] != "\n":
                i += 1
            if i < n and src[i] == "'":
                i += 1
                word = src[start:i]
                if len(word) == 3:
                    tokens.append({"type": "CHAR_LITERAL", "value": word, "line": line})
                else:
                    errors.append("Line " + str(line) + ": Invalid character literal " + word)
            else:
                errors.append("Line " + str(line) + ": Unterminated character literal " + src[start:i])

        elif src[i:i + 2] in ops2:
            tokens.append({"type": "OPERATOR", "value": src[i:i + 2], "line": line})
            i += 2
        elif c in ops1:
            tokens.append({"type": "OPERATOR", "value": c, "line": line})
            i += 1
        elif c in delims:
            tokens.append({"type": "DELIMITER", "value": c, "line": line})
            i += 1
        else:
            errors.append("Line " + str(line) + ": Invalid token '" + c + "'")
            i += 1

    tokens.append({"type": "EOF", "value": "EOF", "line": line})
    return tokens, errors


def print_tokens(tokens):
    print("Line".ljust(6) + "Type".ljust(16) + "Lexeme")
    print("-" * 40)
    for t in tokens:
        if t["type"] != "EOF":
            print(str(t["line"]).ljust(6) + t["type"].ljust(16) + t["value"])
    print("-" * 40)
    print("Total tokens: " + str(len(tokens) - 1))
