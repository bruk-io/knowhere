package fixtures.q08;

import java.util.List;

/// Q8 positive control: an ordinary class that stores and returns a caller's mutable list.
public final class ClassListFieldNoCopy {

    private final List<String> items;

    /// Stores the caller's list.
    ///
    /// @param items the items
    public ClassListFieldNoCopy(List<String> items) {
        this.items = items;
    }

    /// Returns the internal list.
    ///
    /// @return the items
    public List<String> items() {
        return items;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
