package fixtures.q08;

/// Added to Q8: a record with an array component cloned in the compact constructor and in
/// an explicit accessor, the full defensive-copy form.
///
/// @param samples the samples
public record ArrayComponentCopiedBothWays(int[] samples) {

    /// Copies the samples.
    public ArrayComponentCopiedBothWays {
        samples = samples.clone();
    }

    /// Returns a copy of the samples.
    ///
    /// @return a copy of the samples
    @Override
    public int[] samples() {
        return samples.clone();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
