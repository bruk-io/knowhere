package fixtures.q07;

/// Q7: a public class and public method documented only with `///` Markdown comments.
public final class MarkdownDocumented {

    /// The greeting prefix.
    public static final String PREFIX = "hello ";

    /// Creates a greeter.
    public MarkdownDocumented() {
    }

    /// Greets someone.
    ///
    /// @param name who to greet
    /// @return the greeting
    public String greet(String name) {
        return PREFIX + name;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
