package fixtures.q01;

/// Q1: a switch expression over a sealed interface that covers every permitted case with
/// type patterns and still has a `default`.
public final class SealedTypePatternsWithDefault {

    private SealedTypePatternsWithDefault() {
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

    /// Names a shape.
    ///
    /// @param shape the shape
    /// @return its name
    public static String name(Shape shape) {
        return switch (shape) {
            case Circle c -> "circle " + c.radius();
            case Square s -> "square " + s.side();
            default -> "unknown";
        };
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
