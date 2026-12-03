package fixtures.q13;

/// Q13: calling a boxed-primitive constructor.
public final class WrapperConstructor {

    private WrapperConstructor() {
    }

    /// Boxes a number the old way.
    ///
    /// @param n the number
    /// @return the boxed number
    public static Integer box(int n) {
        return new Integer(n);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
