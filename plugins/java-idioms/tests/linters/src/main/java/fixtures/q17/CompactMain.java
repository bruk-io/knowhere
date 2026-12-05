// Added Q17: a JEP 512 compact source file (final in JDK 25). It has no class declaration
// and no package; javac puts the implicit class CompactMain in the unnamed package.

void main() {
    IO.println(greeting("world"));
    IO.println(canary_check());
}

String greeting(String name) {
    return "hello " + name;
}

// Canary: each tool must report something here, which proves it analysed this file:
// Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
// Checkstyle MethodName (the name is not camel case).
static String canary_check() {
    new IllegalStateException("canary");
    return new String("canary");
}

