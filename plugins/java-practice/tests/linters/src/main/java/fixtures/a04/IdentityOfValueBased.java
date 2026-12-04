package fixtures.a04;

import java.util.Optional;

/// A4 (added): uses the identity of a value-based class, for Error Prone
/// ValueClassIdentity, which the shipped flags switch on.
public final class IdentityOfValueBased {

    private IdentityOfValueBased() {
    }

    /// Returns the identity hash code of an optional.
    ///
    /// @param value the optional
    /// @return its identity hash code
    public static int identity(Optional<String> value) {
        return System.identityHashCode(value);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
