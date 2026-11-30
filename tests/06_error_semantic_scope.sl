// Semantic errors: undeclared names, redeclarations, constants and scope
int count = 5;
const int LIMIT = 10;
int count = 7;            // redeclared in global scope

int main() {
    int x = 1;
    int x = 2;            // redeclared in same scope
    y = 5;                // undeclared variable
    LIMIT = 20;           // cannot assign to constant
    if (x > 0) {
        int temp = x;
        int x = 9;        // OK: new scope, shadows outer x
    }
    temp = 3;             // temp is out of scope here
    int z = unknown + 1;  // undeclared variable in expression
    return x;
}
