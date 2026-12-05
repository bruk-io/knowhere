package fixtures.q11;

import java.util.List;

/// Q11: a StringBuilder that accumulates across loop iterations, the case where it is right.
public final class BuilderInLoop {

    private BuilderInLoop() {
    }

    /// Joins words with commas.
    ///
    /// @param words the words
    /// @return the joined text
    public static String join(List<String> words) {
        StringBuilder sb = new StringBuilder();
        for (String w : words) {
            if (!sb.isEmpty()) {
                sb.append(',');
            }
            sb.append(w);
        }
        return sb.toString();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
