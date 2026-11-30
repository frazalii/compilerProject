// Syntax errors: the parser reports each one and recovers
int main() {
    int x = 10
    int y = 20;
    if (x > y {
        x = 5;
    }
    y = (x + 3;
    int z = 5 (3;
    const int k;
    for (int i = 0; i < 5; i = i + 1) {
        y = y + i;
    }
    else {
        y = 0;
    }
    x = * 2;
    while (x < 5) {
        x = x + 1;
    }
    return x;
}
