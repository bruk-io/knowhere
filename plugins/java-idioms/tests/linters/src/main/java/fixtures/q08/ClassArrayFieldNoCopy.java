package fixtures.q08;

/// Added to Q8, positive control for PMD ArrayIsStoredDirectly and MethodReturnsInternalArray:
/// an ordinary class that stores and returns a caller's array.
public final class ClassArrayFieldNoCopy {

    private final int[] samples;

    /// Stores the caller's array.
    ///
    /// @param samples the samples
    public ClassArrayFieldNoCopy(int[] samples) {
        this.samples = samples;
    }

    /// Returns the internal array.
    ///
    /// @return the samples
    public int[] samples() {
        return samples;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
