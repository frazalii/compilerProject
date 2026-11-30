scopes = []
all_scopes = []


def reset():
    scopes.clear()
    all_scopes.clear()


def enter_scope(name):
    parent = "-"
    if len(scopes) > 0:
        parent = scopes[-1]["name"]
    s = {"name": name, "level": len(scopes), "parent": parent, "symbols": {}}
    scopes.append(s)
    all_scopes.append(s)


def exit_scope():
    scopes.pop()


def level():
    return len(scopes) - 1


def insert(name, info):
    cur = scopes[-1]["symbols"]
    if name in cur:
        return False
    cur[name] = info
    return True


def lookup(name):
    i = len(scopes) - 1
    while i >= 0:
        if name in scopes[i]["symbols"]:
            return scopes[i]["symbols"][name]
        i -= 1
    return None


def print_tables():
    for s in all_scopes:
        print()
        print("Scope: " + s["name"] + "  (level " + str(s["level"]) + ", parent: " + s["parent"] + ")")
        if len(s["symbols"]) == 0:
            print("  (no symbols)")
            continue

        print("  " + "Name".ljust(14) + "Kind".ljust(11) + "Type".ljust(7) + "Line".ljust(6) + "Details")
        print("  " + "-" * 55)
        for name in s["symbols"]:
            info = s["symbols"][name]
            extra = ""
            if info["kind"] == "function":
                extra = "params: (" + ", ".join(info["params"]) + ")"
            elif info["tac"] != name:
                extra = "TAC name: " + info["tac"]
            print("  " + name.ljust(14) + info["kind"].ljust(11) + info["type"].ljust(7) + str(info["line"]).ljust(6) + extra)
