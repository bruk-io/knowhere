package fixtures.a02;

import java.util.List;

/// Added A2: an unnamed local `var _ = ...`, which discards a result on purpose. SpotBugs
/// sees the compiler's hidden slot for it.
public final class UnnamedLocalDiscard {

    private UnnamedLocalDiscard() {
    }

    /// Removes blank texts.
    ///
    /// @param texts the texts, which must be modifiable
    /// @return how many texts remain
    public static int prune(List<String> texts) {
        var _ = texts.removeIf(String::isBlank);
        return texts.size();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
