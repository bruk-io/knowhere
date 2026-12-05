package fixtures.parse;

/// Part 1: `///` Markdown documentation comments (JEP 467, final in JDK 23).
///
/// - a list item
/// - a [link][String] to a type
public final class MarkdownDocComment {

    private MarkdownDocComment() {
    }

    /// Returns the **sum** of two numbers.
    ///
    /// @param a the first number
    /// @param b the second number
    /// @return `a + b`
    public static int add(int a, int b) {
        return a + b;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
