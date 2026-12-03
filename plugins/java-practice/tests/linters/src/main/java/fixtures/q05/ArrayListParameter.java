package fixtures.q05;

import java.util.ArrayList;

/// Q5: a parameter declared with the concrete type ArrayList.
public final class ArrayListParameter {

    private ArrayListParameter() {
    }

    /// Counts non-blank names.
    ///
    /// @param names the names
    /// @return how many are not blank
    public static long countNonBlank(ArrayList<String> names) {
        return names.stream().filter(n -> !n.isBlank()).count();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
