package fixtures.q13;

/// Q13: overriding finalize, deprecated for removal since JDK 18 (JEP 421).
public class FinalizeOverride {

    @Override
    protected void finalize() throws Throwable {
        super.finalize();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
