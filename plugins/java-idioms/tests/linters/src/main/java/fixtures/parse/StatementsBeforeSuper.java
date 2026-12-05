package fixtures.parse;

/// Part 1: JEP 513 flexible constructor bodies (statements before `super(...)`), final in JDK 25.
public final class StatementsBeforeSuper extends Base {

    /// Validates before calling the superclass constructor.
    ///
    /// @param size the size, which must not be negative
    public StatementsBeforeSuper(int size) {
        if (size < 0) {
            throw new IllegalArgumentException("size must not be negative: " + size);
        }
        int doubled = size * 2;
        super(doubled);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }

}

/// A superclass with one constructor argument.
class Base {
    private final int capacity;

    Base(int capacity) {
        this.capacity = capacity;
    }

    int capacity() {
        return capacity;
    }
}
