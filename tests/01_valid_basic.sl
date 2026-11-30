// Valid program: declarations, constants and expressions
int count = 10;
float rate = 2.5;
char grade = 'A';
bool passed = true;
const int MAX = 100;

int compute() {
    int a = 5;
    int b = 3;
    int result = a + b * 2 - (a - b) % 2;
    float average = (a + b) / 2.0;
    bool check = a > b && !(b == 0) || false;
    result = -result + MAX;
    return result;
}
