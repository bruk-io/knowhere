package fixtures.q05;

import java.util.ArrayList;

/// Q5: a field declared with the concrete type ArrayList.
public final class ArrayListField {

    private final ArrayList<String> names = new ArrayList<>();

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
