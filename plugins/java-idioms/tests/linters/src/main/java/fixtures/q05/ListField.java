package fixtures.q05;

import java.util.ArrayList;
import java.util.List;

/// Q5 negative control: a field declared with the interface type List.
public final class ListField {

    private final List<String> names = new ArrayList<>();

    /// Adds a name.
    ///
    /// @param name the name
    public void add(String name) {
        names.add(name);
    }

    /// Counts the names.
    ///
    /// @return the count
    public int count() {
        return names.size();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
