package fixtures.q08;

import java.util.List;

/// Q8: a record with a mutable List component and no defensive copy.
///
/// @param items the items
public record ListComponentNoCopy(List<String> items) {

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
