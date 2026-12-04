package fixtures.q01;

/// Q1: a switch expression over a sealed interface that covers every permitted case with
/// record patterns and still has a `default`.
public final class SealedRecordPatternsWithDefault {

    private SealedRecordPatternsWithDefault() {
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

    /// Computes the area of a shape.
    ///
    /// @param shape the shape
    /// @return its area
    public static double area(Shape shape) {
        return switch (shape) {
            case Circle(double r) -> Math.PI * r * r;
            case Square(double side) -> side * side;
            default -> 0.0;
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
