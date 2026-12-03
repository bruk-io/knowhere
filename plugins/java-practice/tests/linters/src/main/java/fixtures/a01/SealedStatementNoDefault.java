package fixtures.a01;

/// Added A1: an exhaustive pattern switch statement over a sealed interface with no `default`.
/// Checkstyle MissingSwitchDefault and PMD NonExhaustiveSwitch should both stay quiet (note 02).
public final class SealedStatementNoDefault {

    private SealedStatementNoDefault() {
    }

    /// A token.
    public sealed interface Token permits Word, Num {
    }

    /// A word token.
    ///
    /// @param text the text
    public record Word(String text) implements Token {
    }

    /// A number token.
    ///
    /// @param value the value
    public record Num(long value) implements Token {
    }

    /// Prints a token.
    ///
    /// @param token the token
    public static void print(Token token) {
        switch (token) {
            case Word w -> System.out.println("word " + w.text());
            case Num n -> System.out.println("number " + n.value());
        }
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
