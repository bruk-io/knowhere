package fixtures.q18;

import java.util.Vector;

/// Added Q18 (renamed rule): a field of type java.util.Vector.
public final class UsesVector {

    private final Vector<String> names = new Vector<>();

    /// Adds a name.
    ///
    /// @param name the name
    public void add(String name) {
        names.add(name);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
