package fixtures.q09;

/// Added to Q9: the same comparison with Long.
public final class BoxedLongEquality {

    private BoxedLongEquality() {
    }

    /// Compares two ids by reference.
    ///
    /// @param a the first id
    /// @param b the second id
    /// @return whether the references are the same
    public static boolean same(Long a, Long b) {
        return a == b;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
