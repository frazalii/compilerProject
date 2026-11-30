// Valid edge cases: returns inside if-else, shadowing, a variable named like a temp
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

int main() {
    int t1 = 5;             // looks like a temp name but it is a normal variable
    int x = t1 * 2 + 1;
    int sum = 1;
    {
        int sum = 99;       // a different variable than the outer sum
        x = x + sum;
    }
    sum = sum + max(x, n) + sign(-3) + twice(t1);
    return sum;
}
