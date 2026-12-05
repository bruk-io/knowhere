package fixtures.q09;

/// Q9: `==` between two boxed Integer values compares references, not values.
public final class BoxedIntegerEquality {

    private BoxedIntegerEquality() {
    }

    /// Compares two counts by reference, a bug for values outside the Integer cache.
    ///
    /// @param a the first count
    /// @param b the second count
    /// @return whether the references are the same
    public static boolean same(Integer a, Integer b) {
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
