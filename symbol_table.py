# SmartLang Symbol Table
# Keeps a stack of scopes. Each scope is a dictionary of names declared in it.

class SymbolTable:
    def __init__(self):
        self.scopes = []        # stack of currently open scopes
        self.all_scopes = []    # every scope ever created, kept for printing

    def enter_scope(self, scope_name):
        # create a new scope on top of the stack
        if len(self.scopes) > 0:
            parent = self.scopes[-1]["name"]
        else:
            parent = "-"
        scope = {"name": scope_name, "level": len(self.scopes), "parent": parent, "symbols": {}}
        self.scopes.append(scope)
        self.all_scopes.append(scope)

    def exit_scope(self):
        # remove the innermost scope, its names are no longer visible
        self.scopes.pop()

    def insert(self, name, info):
        current_scope = self.scopes[-1]["symbols"]
        # check if name is already declared in this scope
        if name in current_scope:
            return False
        current_scope[name] = info
        return True

    def lookup(self, name):
        # search from the innermost scope to the global scope
        index = len(self.scopes) - 1
        while index >= 0:
            symbols = self.scopes[index]["symbols"]
            if name in symbols:
                return symbols[name]
            index -= 1
        return None

    def print_tables(self):
        for scope in self.all_scopes:
            print()
            print("Scope: " + scope["name"] + "  (level " + str(scope["level"]) + ", parent: " + scope["parent"] + ")")
            if len(scope["symbols"]) == 0:
                print("  (no symbols)")
                continue

            print("  " + "Name".ljust(14) + "Kind".ljust(11) + "Type".ljust(7) + "Line".ljust(6) + "Details")
            print("  " + "-" * 55)
            for name in scope["symbols"]:
                info = scope["symbols"][name]
                details = ""
                if info["kind"] == "function":
                    details = "params: (" + ", ".join(info["params"]) + ")"
                print("  " + name.ljust(14) + info["kind"].ljust(11) + info["type"].ljust(7)
                      + str(info["line"]).ljust(6) + details)
