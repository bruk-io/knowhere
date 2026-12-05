package fixtures.q03;

import java.io.FileInputStream;
import java.io.IOException;

/// Q3a: a resource opened in a try-with-resources header. PMD CloseResource should stay quiet.
public final class TryWithResourcesHeader {

    private TryWithResourcesHeader() {
    }

    /// Reads the first byte of a file.
    ///
    /// @param path the file to read
    /// @return the first byte, or -1 at end of file
    /// @throws IOException if the file cannot be read
    public static int firstByte(String path) throws IOException {
        try (FileInputStream in = new FileInputStream(path)) {
            return in.read();
        }
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
