package fixtures.q09;

import java.util.Objects;

/// Q9 negative control: comparing boxed Integer values with Objects.equals.
public final class BoxedIntegerEquals {

    private BoxedIntegerEquals() {
    }

    /// Compares two counts by value.
    ///
    /// @param a the first count
    /// @param b the second count
    /// @return whether the values are equal
    public static boolean same(Integer a, Integer b) {
        return Objects.equals(a, b);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
