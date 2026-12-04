package fixtures.q07;

// Q7 positive control: the same class with no doc comments at all (this is a line comment).
public final class Undocumented {

    public static final String PREFIX = "hello ";

    public Undocumented() {
    }

    public String greet(String name) {
        return PREFIX + name;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
