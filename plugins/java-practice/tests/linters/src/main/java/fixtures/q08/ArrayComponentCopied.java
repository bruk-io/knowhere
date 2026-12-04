package fixtures.q08;

/// Q8: a record with an array component cloned in the compact constructor only. The
/// generated accessor still returns the internal array.
///
/// @param samples the samples
public record ArrayComponentCopied(int[] samples) {

    /// Copies the samples.
    public ArrayComponentCopied {
        samples = samples.clone();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
