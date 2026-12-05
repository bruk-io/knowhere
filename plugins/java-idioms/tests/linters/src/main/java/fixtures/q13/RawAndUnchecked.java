package fixtures.q13;

import java.util.ArrayList;
import java.util.List;

/// Q13: a raw type and the unchecked conversion it causes.
public final class RawAndUnchecked {

    private RawAndUnchecked() {
    }

    /// Returns a list through a raw type.
    ///
    /// @return a list of strings, unchecked
    public static List<String> names() {
        List raw = new ArrayList();
        raw.add("a");
        return raw;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
