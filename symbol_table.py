class SymbolTable:
    def __init__(self):
        self.symbols = {}

    def add(self, name, var_type, line):
        if name in self.symbols:
            return False

        self.symbols[name] = {
            "type": var_type,
            "line": line
        }

        return True

    def exists(self, name):
        return name in self.symbols

    def get_type(self, name):
        if name in self.symbols:
            return self.symbols[name]["type"]
        return None

    def get_all_symbols(self):
        return self.symbols