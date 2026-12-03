package fixtures.a04;

/// A4 (added): a class of static members that can still be instantiated, for Error Prone
/// PrivateConstructorForUtilityClass (switched on by the shipped flags) and Checkstyle
/// HideUtilityClassConstructor.
public final class UtilityWithoutPrivateConstructor {

    /// Doubles a number.
    ///
    /// @param n the number
    /// @return twice the number
    public static int twice(int n) {
        return 2 * n;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
