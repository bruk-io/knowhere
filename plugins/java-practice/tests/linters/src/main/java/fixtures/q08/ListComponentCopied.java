package fixtures.q08;

import java.util.List;

/// Q8: a record with a List component copied with List.copyOf in the compact constructor.
///
/// @param items the items
public record ListComponentCopied(List<String> items) {

    /// Copies the items into an unmodifiable list.
    public ListComponentCopied {
        items = List.copyOf(items);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
