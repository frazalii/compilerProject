// Semantic errors: function declarations, calls and return types
int add(int a, int b) {
    return a + b;
}

float half(float n) {
    return n / 2;
}

int square(int n) {
    return n * 1.5;          // returns float, function type is int
}

bool check(int a, int a) {   // duplicate parameter
    return true;
}

char noReturn(int x) {
    x = x + 1;               // body does not end with return
}

int add(int x) {             // function redeclared
    return x;
}

int main() {
    int r = add(1);          // too few arguments
    r = add(1, 2, 3);        // too many arguments
    r = add(1.5, 2);         // wrong argument type
    r = half(4);             // int argument is OK, but float result to int is not
    r = multiply(2, 3);      // undeclared function
    r = r(2);                // r is not a function
    r = add + 1;             // function used without ()
    return r;
}
