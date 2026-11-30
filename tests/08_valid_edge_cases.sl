// Valid edge cases: returns inside if-else, shadowing, a variable named like a temp,
// int to float conversion and a local with the same name as a later global
int n = 100;

int max(int a, int b) {
    if (a > b) {
        return a;
    } else {
        return b;
    }
}

int sign(int x) {
    if (x > 0) {
        return 1;
    } else if (x < 0) {
        return -1;
    } else {
        return 0;
    }
}

int twice(int n) {          // parameter n hides the global n
    return n * 2;
}

float half(float v) {
    return v / 2;           // half(3) must give 1.5, so 3 is converted to float first
}

int local_total() {
    int total = 5;          // local, not the global total declared at the bottom
    return total;
}

int main() {
    int t1 = 5;             // looks like a temp name but it is a normal variable
    int x = t1 * 2 + 1;
    int sum = 1;
    {
        int sum = 99;       // a different variable than the outer sum
        x = x + sum;
    }
    sum = sum + max(x, n) + sign(-3) + twice(t1);
    float h = half(3);
    if (h > 1.4) {
        sum = sum + 1;
    }
    sum = sum + local_total();
    return sum;
}

int total = 1;
