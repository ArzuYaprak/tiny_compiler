from errors import LexicalError


class Token:
    def __init__(self, token_type, value, line):
        self.token_type = token_type
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Line {self.line}: {self.value} -> {self.token_type}"


class Lexer:
    KEYWORDS = {"int", "float", "if", "else", "while", "print"}

    SINGLE_CHAR_TOKENS = {
        "+": "OPERATOR",
        "-": "OPERATOR",
        "*": "OPERATOR",
        "/": "OPERATOR",
        "=": "OPERATOR",
        "<": "OPERATOR",
        ">": "OPERATOR",
        ";": "DELIMITER",
        "(": "DELIMITER",
        ")": "DELIMITER",
        "{": "DELIMITER",
        "}": "DELIMITER",
    }

    DOUBLE_CHAR_OPERATORS = {"==", "!=", "<=", ">=", "&&", "||"}

    def __init__(self, source_code):
        self.source_code = source_code
        self.tokens = []
        self.current = 0
        self.line = 1

    def tokenize(self):
        while self.current < len(self.source_code):
            char = self.source_code[self.current]

            if char in " \t\r":
                self.current += 1

            elif char == "\n":
                self.line += 1
                self.current += 1

            elif char == "/" and self.peek() == "/":
                self.skip_comment()

            elif char.isalpha() or char == "_":
                self.tokenize_identifier_or_keyword()

            elif char.isdigit():
                self.tokenize_number()

            elif char == '"':
                self.tokenize_string()

            elif self.match_double_operator():
                continue

            elif char in self.SINGLE_CHAR_TOKENS:
                self.tokens.append(Token(self.SINGLE_CHAR_TOKENS[char], char, self.line))
                self.current += 1

            else:
                raise LexicalError(f"Invalid character '{char}'", self.line)

        self.tokens.append(Token("EOF", "EOF", self.line))
        return self.tokens

    def peek(self):
        if self.current + 1 < len(self.source_code):
            return self.source_code[self.current + 1]
        return ""

    def skip_comment(self):
        while self.current < len(self.source_code) and self.source_code[self.current] != "\n":
            self.current += 1

    def tokenize_identifier_or_keyword(self):
        start = self.current

        while self.current < len(self.source_code) and (
            self.source_code[self.current].isalnum() or self.source_code[self.current] == "_"
        ):
            self.current += 1

        value = self.source_code[start:self.current]

        if value in self.KEYWORDS:
            self.tokens.append(Token("KEYWORD", value, self.line))
        else:
            self.tokens.append(Token("IDENTIFIER", value, self.line))

    def tokenize_number(self):
        start = self.current
        dot_count = 0

        while self.current < len(self.source_code) and (
            self.source_code[self.current].isdigit() or self.source_code[self.current] == "."
        ):
            if self.source_code[self.current] == ".":
                dot_count += 1

            if dot_count > 1:
                raise LexicalError("Malformed number", self.line)

            self.current += 1

        value = self.source_code[start:self.current]

        if value.endswith("."):
            raise LexicalError("Malformed number", self.line)

        if "." in value:
            self.tokens.append(Token("FLOAT_LITERAL", value, self.line))
        else:
            self.tokens.append(Token("INTEGER_LITERAL", value, self.line))

    def tokenize_string(self):
        self.current += 1
        start = self.current

        while self.current < len(self.source_code) and self.source_code[self.current] != '"':
            if self.source_code[self.current] == "\n":
                raise LexicalError("Unterminated string literal", self.line)
            self.current += 1

        if self.current >= len(self.source_code):
            raise LexicalError("Unterminated string literal", self.line)

        value = self.source_code[start:self.current]
        self.current += 1

        self.tokens.append(Token("STRING_LITERAL", value, self.line))

    def match_double_operator(self):
        if self.current + 1 >= len(self.source_code):
            return False

        two_chars = self.source_code[self.current:self.current + 2]

        if two_chars in self.DOUBLE_CHAR_OPERATORS:
            self.tokens.append(Token("OPERATOR", two_chars, self.line))
            self.current += 2
            return True

        return False