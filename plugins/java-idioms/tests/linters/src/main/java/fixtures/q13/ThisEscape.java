package fixtures.q13;

/// Q13: a constructor that calls an overridable method, leaking `this` to a subclass.
public class ThisEscape {

    private final String name;

    /// Creates a named thing.
    ///
    /// @param name the name
    public ThisEscape(String name) {
        this.name = name;
        describe();
    }

    /// Describes this thing; a subclass may override it.
    ///
    /// @return a description
    public String describe() {
        return "thing " + name;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
