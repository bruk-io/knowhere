package fixtures.q11;

/// Q11 positive control: a StringBuilder used where one `+` expression would do.
public final class BuilderSingleExpression {

    private BuilderSingleExpression() {
    }

    /// Formats a label.
    ///
    /// @param name the name
    /// @param count the count
    /// @return the label
    public static String label(String name, int count) {
        return new StringBuilder().append(name).append(": ").append(count).toString();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
