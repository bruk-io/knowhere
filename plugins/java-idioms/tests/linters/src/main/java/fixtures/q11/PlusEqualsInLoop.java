package fixtures.q11;

import java.util.List;

/// Added to Q11: `+=` on a String inside a loop, which the notes want flagged (note 06).
public final class PlusEqualsInLoop {

    private PlusEqualsInLoop() {
    }

    /// Joins words with commas.
    ///
    /// @param words the words
    /// @return the joined text
    public static String join(List<String> words) {
        String out = "";
        for (String w : words) {
            out += w + ",";
        }
        return out;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
