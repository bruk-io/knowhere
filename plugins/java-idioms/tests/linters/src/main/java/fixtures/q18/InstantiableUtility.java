package fixtures.q18;

/// Added Q18 (renamed rule): a class with only static members and a public constructor.
public class InstantiableUtility {

    /// Creates an instance nobody needs.
    public InstantiableUtility() {
    }

    /// Doubles a number.
    ///
    /// @param n the number
    /// @return twice the number
    public static int twice(int n) {
        return n * 2;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
