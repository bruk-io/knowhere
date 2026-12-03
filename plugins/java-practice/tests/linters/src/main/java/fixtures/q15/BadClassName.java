package fixtures.q15;

/// Added Q15 positive control: a nested class with a name that breaks the class naming convention.
public final class BadClassName {

    private BadClassName() {
    }

    /// A class named in snake case.
    public static final class money_amount {
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
