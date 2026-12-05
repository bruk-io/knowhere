# Visibility, modules, nested types and source files

Item numbers refer to Effective Java, 3rd edition.

## An unexported package is the real boundary, and `sealed` limits who extends (Effective Java, item 15)

**Practice on JDK 25.** Give every class and member the narrowest access that works. Use the module system for the package level: export only the API packages in `module-info.java` and leave the rest unexported, so a `public` class in an internal package is still invisible outside the module. Use `sealed` where a type must be visible but not extensible by others, and `final` with private constructors otherwise.

**What changed.** The module system (9) makes "public in a non-exported package" a real boundary. Sealed classes (17) allow permitted subclasses in other packages of the same named module; in the unnamed module they must share the package. Nest-based access (11, JEP 181) removed the synthetic accessor methods that used to be the cost of private access between nested classes, so there is no performance reason to widen access for a nested class.

**Example.**

```java
// module-info.java
module com.acme.api {
    exports com.acme.api;   // com.acme.internal stays hidden
}
// com/acme/api/Shape.java
package com.acme.api;

public sealed interface Shape permits Circle, Square {
    double area();
}
// com/acme/api/Circle.java
package com.acme.api;

public record Circle(double radius) implements Shape {
    @Override public double area() { return Math.PI * radius * radius; }
}
// com/acme/api/Square.java
package com.acme.api;

public record Square(double side) implements Shape {
    @Override public double area() { return side * side; }
}
// com/acme/internal/Geometry.java
package com.acme.internal;

public final class Geometry {   // public, but not exported
    private Geometry() {}

    public static double hypot(double a, double b) { return Math.hypot(a, b); }
}
```

**Enforcement.** javac `-Xlint:exports` warns when an exported signature uses a type from an unexported package; `-Xlint:missing-explicit-ctor` warns on a public class with an implicit constructor in an exported package. Checkstyle `VisibilityModifier`. Error Prone `EffectivelyPrivate`, `MutablePublicArray`, `ProtectedMembersInFinalClass`. SpotBugs `MS_MUTABLE_ARRAY`, `MS_PKGPROTECT`. PMD `CommentDefaultAccessModifier`. Whether a project has a `module-info.java` at all is a file check, not a code rule. Suppress members that are package-private only for tests.

## Nested and local records, enums and interfaces are implicitly static (Effective Java, item 24)

**Practice on JDK 25.** Declare a nested class `static` unless it uses the enclosing instance. Prefer a nested record, enum or interface for small data and helper types: those are implicitly static, and so are local records, enums and interfaces (16). An inner class keeps a reference to its outer object, which keeps that object alive as long as the inner one lives.

**What changed.** Since 16, inner classes may declare static members, and local records, enums and interfaces are allowed and implicitly static.

**Example.**

```java
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;

final class Ledger {
    record Entry(String account, long cents) {}   // implicitly static

    private final List<Entry> entries;

    Ledger(List<Entry> entries) { this.entries = List.copyOf(entries); }

    String busiestAccount() {
        record Total(String account, long cents) {}   // local record, implicitly static
        return entries.stream()
            .collect(Collectors.groupingBy(Entry::account, Collectors.summingLong(Entry::cents)))
            .entrySet().stream()
            .map(e -> new Total(e.getKey(), e.getValue()))
            .max(Comparator.comparingLong(Total::cents))
            .map(Total::account)
            .orElse("none");
    }
}
```

**Enforcement.** Error Prone `ClassCanBeStatic`. SpotBugs `SIC_INNER_SHOULD_BE_STATIC`, `SIC_INNER_SHOULD_BE_STATIC_NEEDS_THIS`, `SIC_INNER_SHOULD_BE_STATIC_ANON`. Suppress on inner classes of serialised or framework-proxied types.

## Compact source files are the only place for extra top-level types (Effective Java, item 25)

**Practice on JDK 25.** Put each top-level type in its own file. The exception is a compact source file (JEP 512, final in 25): in a single-file program run with `java Hello.java`, extra top-level types become members of the implicit class. Use that for scripts and demos, never for library or application code.

**Enforcement.** javac `-Xlint:auxiliaryclass` (flags use of a second class hidden in another file). Error Prone `MultipleTopLevelClasses`. Checkstyle `OneTopLevelClass`, `OuterTypeFilename`. A compact source file cannot declare a package, so Error Prone `DefaultPackage` and PMD `NoPackage` fire on every one of them: exclude compact source files from both by path. PMD must run at language level 25 to parse them.
