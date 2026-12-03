package fixtures.q01;

/// Q1: a switch statement over a sealed interface that covers every permitted case with
/// type patterns and still has a `default`.
public final class SealedStatementWithDefault {

    private SealedStatementWithDefault() {
    }

    /// A shape.
    public sealed interface Shape permits Circle, Square {
    }

    /// A circle.
    ///
    /// @param radius the radius
    public record Circle(double radius) implements Shape {
    }

    /// A square.
    ///
    /// @param side the side length
    public record Square(double side) implements Shape {
    }

    /// Prints a shape.
    ///
    /// @param shape the shape
    public static void print(Shape shape) {
        switch (shape) {
            case Circle c -> System.out.println("circle " + c.radius());
            case Square s -> System.out.println("square " + s.side());
            default -> System.out.println("unknown");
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
