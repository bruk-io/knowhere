# Doc comments and names

Item numbers refer to Effective Java, 3rd edition.

## `///` Markdown comments work in javac and PMD, not in Checkstyle's Javadoc checks (Effective Java, item 56)

**Practice on JDK 25.** Write a doc comment for every exported class, interface, constructor, method and field. Markdown doc comments (`///`, JEP 467, final in 23) are an option for new code, and `@param`, `@return`, `@throws` and `{@inheritDoc}` still work inside them. Use `{@snippet}` (JEP 413, 18) for examples, so they can be compiled and checked. Pick one comment style per module.

**Tool trap.** Tools that predate JDK 23 do not understand `///`. Measured on JDK 25: Checkstyle 14.5.0 reads `///` as an ordinary line comment, so `MissingJavadocMethod` and `MissingJavadocType` report a fully documented `///` class as undocumented; do not enable the Checkstyle Javadoc checks on a module that uses `///`. PMD `CommentRequired` accepts `///` as documentation, but only at language level 25 (at 21 the file fails to parse).

**Example.**

```java
public interface Catalogue {
    /// Returns the position of `sku` in this catalogue, or `-1` if it is absent.
    ///
    /// @param sku the stock-keeping unit to find, not `null`
    /// @return the zero-based position, or `-1`
    /// @throws NullPointerException if `sku` is `null`
    int indexOf(String sku);
}
```

**Enforcement.** javac `-Xdoclint:missing` (off by default). Checkstyle `MissingJavadocMethod`, `MissingJavadocType`, `NonEmptyAtclauseDescription` (classic `/** */` modules only). PMD `CommentRequired`. Error Prone `MissingSummary`, `InvalidBlockTag`, `InvalidParam`, `InvalidThrows`. Unverified: Error Prone's doc checks were not run against `///` comments. Exempt overriding methods and private members.

## Record accessors, `_` and restricted identifiers are what JDK 25 adds to naming (Effective Java, item 68)

**Practice on JDK 25.** The standard conventions stand. What JDK 25 adds:
- A record's accessors are named after its components: `x()`, not `getX()`. A derived helper on a record may still use `is` for a predicate. Converting a class to a record renames its getters, which breaks consumers that read bean properties by name (see the designing-java-types skill, item 16).
- An unused local, loop variable, lambda parameter, catch parameter, try-with-resources variable or pattern variable is written `_` (JEP 456, final in 22). A method parameter cannot be `_` (javac 25: "underscore not allowed here").
- Module names follow reverse-DNS and avoid a trailing digit (`com.acme.billing`, not `com.acme.billing2`).
- `var`, `record`, `sealed`, `permits` and `yield` are restricted identifiers: never use them as type names.

**Example.**

```java
import java.util.List;

record Box(int width, int height) {
    int area() { return width * height; }   // accessors are width() and height()
}

final class Counting {
    static int count(List<String> items) {
        int n = 0;
        for (var _ : items) n++;
        return n;
    }
}
```

**Enforcement.** `record-getter-name` (ast-grep heuristic: a `getX()` method inside a record; a derived `getArea()` helper also matches). javac `-Xlint:module` (module names with a trailing digit). Checkstyle `TypeName`, `MethodName`, `MemberName`, `ConstantName`, `LocalVariableName`, `PackageName`, `PatternVariableName`, `RecordComponentName`, `RecordTypeParameterName`, `LambdaParameterName`, `CatchParameterName`, and for unnamed variables `UnusedCatchParameterShouldBeUnnamed`, `UnusedLambdaParameterShouldBeUnnamed`, `UnusedTryResourceShouldBeUnnamed`. PMD `ClassNamingConventions` (applies to records), `MethodNamingConventions`, `FormalParameterNamingConventions`, `LocalVariableNamingConventions`, `TypeParameterNamingConventions`. Error Prone `TypeParameterNaming`, `InconsistentCapitalization`.
