package fixtures.a04;

/// A4 (added): a documented class and method with an undocumented private field. The
/// shipped PMD configuration ignores fields in CommentRequired.
public final class UndocumentedPrivateField {

    private final int base;

    /// Creates an adder.
    ///
    /// @param base the number to add to
    public UndocumentedPrivateField(int base) {
        this.base = base;
    }

    /// Adds to the base.
    ///
    /// @param n the number to add
    /// @return the sum
    public int add(int n) {
        return base + n;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
