package fixtures.q10;

/// Q10 positive control: a class with a public mutable field.
public final class ClassPublicField {

    /// The x coordinate, exposed directly.
    public int x;

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
