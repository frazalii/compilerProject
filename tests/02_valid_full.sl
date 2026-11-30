// Valid program: functions, if-else-if, while, calls, recursion and nested scopes
int total = 0;

int add(int a, int b) {
    return a + b;
}

float average(int sum, int n) {
    float avg = sum * 1.0 / n;
    return avg;
}

int factorial(int n) {
    int result = 1;
    if (n > 1) {
        result = n * factorial(n - 1);
    }
    return result;
}

char getGrade(int marks) {
    char grade = 'F';
    if (marks >= 85) {
        grade = 'A';
    } else if (marks >= 70) {
        grade = 'B';
    } else if (marks >= 50) {
        grade = 'C';
    } else {
        grade = 'F';
    }
    return grade;
}

bool isEven(int x) {
    return x % 2 == 0;
}

int main() {
    int i = 1;
    int sum = 0;
    while (i <= 10) {
        if (isEven(i)) {
            sum = add(sum, i);
        }
        i = i + 1;
    }
    float avg = average(sum, 5);
    char g = getGrade(sum);
    total = factorial(5);
    {
        int sum = 99;       // allowed: shadows outer sum in a new scope
        total = total + sum;
    }
    add(1, 2);
    return 0;
}
