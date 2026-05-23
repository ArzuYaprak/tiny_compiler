from errors import SyntaxError, SemanticError
from ast_nodes import ASTNode
from symbol_table import SymbolTable


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0
        self.symbol_table = SymbolTable()
        self.variable_values = {}

    def current_token(self):
        return self.tokens[self.current]

    def advance(self):
        if self.current < len(self.tokens) - 1:
            self.current += 1

    def match(self, value=None, token_type=None):
        token = self.current_token()

        if value is not None and token.value != value:
            raise SyntaxError(f"Expected '{value}', found '{token.value}'", token.line)

        if token_type is not None and token.token_type != token_type:
            raise SyntaxError(f"Expected {token_type}, found {token.token_type}", token.line)

        self.advance()
        return token

    def parse(self):
        root = ASTNode("Program")

        while self.current_token().token_type != "EOF":
            root.add_child(self.statement())

        return root

    def statement(self):
        token = self.current_token()

        if token.value in ["int", "float"]:
            return self.declaration()

        elif token.token_type == "IDENTIFIER":
            return self.assignment()

        elif token.value == "if":
            return self.if_statement()

        elif token.value == "while":
            return self.while_statement()

        elif token.value == "print":
            return self.print_statement()

        else:
            raise SyntaxError(f"Unexpected token '{token.value}'", token.line)

    def declaration(self):
        type_token = self.match(token_type="KEYWORD")
        id_token = self.match(token_type="IDENTIFIER")

        added = self.symbol_table.add(id_token.value, type_token.value, id_token.line)

        if not added:
            raise SemanticError(f"Duplicate declaration of variable '{id_token.value}'", id_token.line)

        self.match(";")

        return ASTNode("Declaration", f"{type_token.value} {id_token.value}")

    def assignment(self):
        id_token = self.match(token_type="IDENTIFIER")

        if not self.symbol_table.exists(id_token.value):
            raise SemanticError(f"Undeclared variable '{id_token.value}'", id_token.line)

        self.match("=")
        expr_node, expr_type = self.expression()
        self.match(";")

        var_type = self.symbol_table.get_type(id_token.value)

        if var_type == "int" and expr_type == "float":
            raise SemanticError(
                f"Cannot assign float value to int variable '{id_token.value}'",
                id_token.line
            )

        value = self.evaluate_expression(expr_node)

        self.variable_values[id_token.value] = value

        node = ASTNode("Assignment", id_token.value)
        node.add_child(expr_node)

        return node

    def if_statement(self):
        self.match("if")
        self.match("(")
        condition_node = self.condition()
        self.match(")")
        self.match("{")

        node = ASTNode("IfStatement")
        node.add_child(condition_node)

        body = ASTNode("IfBody")
        while self.current_token().value != "}":
            body.add_child(self.statement())

        self.match("}")
        node.add_child(body)

        if self.current_token().value == "else":
            self.match("else")
            self.match("{")

            else_body = ASTNode("ElseBody")
            while self.current_token().value != "}":
                else_body.add_child(self.statement())

            self.match("}")
            node.add_child(else_body)

        return node

    def while_statement(self):
        self.match("while")
        self.match("(")
        condition_node = self.condition()
        self.match(")")
        self.match("{")

        node = ASTNode("WhileStatement")
        node.add_child(condition_node)

        body = ASTNode("WhileBody")
        while self.current_token().value != "}":
            body.add_child(self.statement())

        self.match("}")
        node.add_child(body)

        return node

    def print_statement(self):
        self.match("print")
        self.match("(")

        node = ASTNode("PrintStatement")

        if self.current_token().token_type == "STRING_LITERAL":
            string_token = self.match(token_type="STRING_LITERAL")
            node.add_child(ASTNode("StringLiteral", string_token.value))
        else:
            expr_node, _ = self.expression()
            node.add_child(expr_node)

        self.match(")")
        self.match(";")

        return node

    def condition(self):
        return self.logical_or()

    def logical_or(self):
        left = self.logical_and()

        while self.current_token().value == "||":
            op = self.match("||")
            right = self.logical_and()
            node = ASTNode("LogicalOperator", op.value)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def logical_and(self):
        left = self.comparison()

        while self.current_token().value == "&&":
            op = self.match("&&")
            right = self.comparison()
            node = ASTNode("LogicalOperator", op.value)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def comparison(self):
        left_node, _ = self.expression()

        if self.current_token().value in ["==", "!=", "<", ">", "<=", ">="]:
            op = self.current_token()
            self.advance()
            right_node, _ = self.expression()

            node = ASTNode("Comparison", op.value)
            node.add_child(left_node)
            node.add_child(right_node)
            return node

        return left_node

    def expression(self):
        left_node, left_type = self.term()

        while self.current_token().value in ["+", "-"]:
            op = self.current_token()
            self.advance()

            right_node, right_type = self.term()

            result_type = "float" if left_type == "float" or right_type == "float" else "int"

            node = ASTNode("BinaryOperation", op.value)
            node.add_child(left_node)
            node.add_child(right_node)

            left_node = node
            left_type = result_type

        return left_node, left_type

    def term(self):
        left_node, left_type = self.factor()

        while self.current_token().value in ["*", "/"]:
            op = self.current_token()
            self.advance()

            right_node, right_type = self.factor()

            if op.value == "/":
                result_type = "float"
            else:
                result_type = "float" if left_type == "float" or right_type == "float" else "int"

            node = ASTNode("BinaryOperation", op.value)
            node.add_child(left_node)
            node.add_child(right_node)

            left_node = node
            left_type = result_type

        return left_node, left_type

    def factor(self):
        token = self.current_token()

        if token.token_type == "IDENTIFIER":
            if not self.symbol_table.exists(token.value):
                raise SemanticError(f"Undeclared variable '{token.value}'", token.line)

            self.advance()
            return ASTNode("Identifier", token.value), self.symbol_table.get_type(token.value)

        elif token.token_type == "INTEGER_LITERAL":
            self.advance()
            return ASTNode("IntegerLiteral", token.value), "int"

        elif token.token_type == "FLOAT_LITERAL":
            self.advance()
            return ASTNode("FloatLiteral", token.value), "float"

        elif token.value == "(":
            self.match("(")
            expr_node, expr_type = self.expression()
            self.match(")")
            return expr_node, expr_type

        else:
            raise SyntaxError(f"Unexpected factor '{token.value}'", token.line)
        
    def evaluate_expression(self, node):
        if node.node_type == "IntegerLiteral":
            return int(node.value)

        elif node.node_type == "FloatLiteral":
            return float(node.value)

        elif node.node_type == "Identifier":
            return self.variable_values.get(node.value, 0)

        elif node.node_type == "BinaryOperation":
            left = self.evaluate_expression(node.children[0])
            right = self.evaluate_expression(node.children[1])

            op = node.value

            if op == "+":
                return left + right

            elif op == "-":
                return left - right

            elif op == "*":
                return left * right

            elif op == "/":
                return left / right

        return 0