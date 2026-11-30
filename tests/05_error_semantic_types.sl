// Semantic errors: type checking of expressions, assignments and conditions
int main() {
    int a = 10;
    float b = 2.5;
    char c = 'x';
    bool flag = true;

    a = b;               // float to int
    int d = 3.7;         // float to int
    float e = a;         // OK: int is widened to float
    c = 65;              // int to char
    flag = a + 1;        // int to bool
    int f = a + c;       // int + char
    float g = b % 2;     // % needs int operands
    bool h = flag + 1;   // bool + int
    if (a) {             // condition must be bool
        a = 1;
    }
    while (flag && a) {  // && needs bool operands
        a = a - 1;
    }
    bool k = !a;         // ! needs bool
    return a;
}
