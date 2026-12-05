package fixtures.q13;

/// Q13: switch fall-through and a redundant cast.
public final class FallthroughAndCast {

    private FallthroughAndCast() {
    }

    /// Scores a grade, letting A fall through into B.
    ///
    /// @param grade the grade
    /// @return the score
    public static int score(char grade) {
        int score = 0;
        switch (grade) {
            case 'A':
                score += 1;
            case 'B':
                score += 1;
                break;
            default:
                break;
        }
        return (int) score;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
