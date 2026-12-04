# Method signatures: arguments in, copies out

Checking arguments, copying mutable state at the boundary, and shaping parameter lists, overloads and varargs. Item numbers refer to Effective Java, 3rd edition.

## `Objects` checks fail fast; helpful NullPointerException messages do not replace them (Effective Java, item 49)

**Practice on JDK 25.** Check arguments at the start of every public method and constructor, before any state is stored. Use `Objects.requireNonNull(x, "x")`, `Objects.checkIndex` and `Objects.checkFromToIndex` (9), and `Objects.requireNonNullElse` (9) for defaults. Document each check with `@throws`. Helpful NullPointerException messages (14) make an accidental NPE easier to read later; they do not replace failing fast before bad state is stored. Since JDK 25 (JEP 513), a constructor can validate its arguments before `super(...)`; see [exceptions.md](exceptions.md), item 76.

**Exceptions.** Private methods, and inputs a framework has already validated.

**Example.**

```java
import java.util.List;
import java.util.Objects;

final class Page {
    private final List<String> rows;
    private String title;

    Page(List<String> rows, String title) {
        this.rows = List.copyOf(rows);
        this.title = Objects.requireNonNull(title, "title");
    }

    /// @throws IndexOutOfBoundsException if `index` is outside the rows
    String row(int index) {
        return rows.get(Objects.checkIndex(index, rows.size()));
    }

    /// @throws NullPointerException if `title` is `null`
    void retitle(String title) {
        this.title = Objects.requireNonNull(title, "title");
    }
}
```

**Enforcement.** PMD `AvoidThrowingNullPointerException` (`requireNonNull` is the compliant form) and `AvoidReassigningParameters`. Whether a public method validates at all is judgement.

## `copyOf` is not `new ArrayList<>(x)`, and JPA entity collections are never copied (Effective Java, item 50)

**Practice on JDK 25.** Copy mutable inputs in the constructor, copying first and validating the copy, and copy or wrap unmodifiable on the way out. Use `List.copyOf`, `Set.copyOf` and `Map.copyOf` (10). For dates and times, use the immutable `java.time` types and skip the copy. A record with a compact constructor is the usual shape (see the designing-java-types skill, item 17).

**What `copyOf` does differently from `new ArrayList<>(x)`.**
- It throws `NullPointerException` on a null element.
- The copy rejects `contains(null)` and `indexOf(null)` with `NullPointerException`, as every `List.of` result does (run on JDK 25). Handing one back where callers had a mutable list changes more than mutability.
- It skips the copy only when the argument is already one of the JDK's own unmodifiable collections. A `Collections.unmodifiableList` view and a `Stream.toList()` result are both copied (checked on 25).

**Framework exception.** Never apply this to the collection fields of a JPA entity. Hibernate swaps in its own persistent collections and expects them to stay mutable, so copying into an unmodifiable collection breaks change tracking and lazy loading. Leave entity collections mutable and declared by interface.

**Example.** Avoid (the caller keeps a mutable reference):

```java
import java.util.List;

record Roster(String name, List<String> members) {}
```

Prefer:

```java
import java.util.List;
import java.util.Objects;

record Roster(String name, List<String> members) {
    Roster {
        Objects.requireNonNull(name, "name");
        members = List.copyOf(members);
    }
}
```

The behaviour change, run on JDK 25:

```java
import java.util.ArrayList;
import java.util.List;

final class CopyGotcha {
    public static void main(String[] args) {
        var copy = List.copyOf(new ArrayList<>(List.of("a")));
        System.out.println(new ArrayList<>(copy).contains(null));   // false
        System.out.println(copy.contains(null));                    // throws NullPointerException
    }
}
```

**Enforcement.** For records, `record-collection-component-no-copy` and SpotBugs `EI_EXPOSE_REP`/`EI_EXPOSE_REP2`. For classes, PMD `ArrayIsStoredDirectly` and `MethodReturnsInternalArray` (arrays only; they never fire on record components), Error Prone `MutablePublicArray`. No rule finds a class storing a `List` parameter directly; that is judgement. Exempt JPA entity collections and code that documents a transfer of ownership for performance.

## Record parameter objects and enums replace long lists and boolean flags (Effective Java, item 51)

**Practice on JDK 25.** Choose careful names and keep parameter lists short. Use an enum instead of a `boolean` flag, and interface types for parameters. Whether a list is too long is a question of whether the arguments travel together, not a fixed count: when several parameters always appear as a group, or a list keeps growing, replace them with a record parameter object (16).

**Example.** Avoid:

```java
import java.nio.file.Path;

interface Exporter {
    void export(Path target, boolean gzip, boolean replace, int bufferSize);
}
```

Prefer:

```java
import java.nio.file.Path;

enum Compression { NONE, GZIP }
enum WriteMode { CREATE_NEW, REPLACE }

record ExportOptions(Compression compression, WriteMode mode, int bufferSize) {}

interface Exporter {
    void export(Path target, ExportOptions options);
}
```

**Enforcement.** Checkstyle `ParameterNumber` (its limit is configuration, not a threshold this plugin sets); Error Prone `InconsistentOverloads` (parameter order across overloads). Exempt framework callbacks and data-carrier constructors.

## Two functional interfaces in one overloaded position make every lambda call ambiguous (Effective Java, item 52)

**Practice on JDK 25.** Do not overload a method with the same number of parameters where an argument could fit either, and never with two different functional interfaces in the same position. Give the methods distinct names.

**Why it is stronger now.** Lambdas and method references make ambiguous overloads easy to write, and the ambiguity lands on the caller, not the author. Compiled on JDK 25: with `on(Consumer<String>)` and `on(Function<String, Integer>)` declared, `-Xlint:overloads` warns at the declaration, and a caller writing `j.on(s -> s.length())` gets "reference to on is ambiguous".

**Example.** Avoid:

```java
import java.util.function.Consumer;
import java.util.function.Function;

class Listeners {
    void on(Consumer<String> handler) {}
    void on(Function<String, Integer> mapper) {}
}
```

Prefer:

```java
import java.util.function.Consumer;
import java.util.function.Function;

class Listeners {
    void onEach(Consumer<String> handler) {}
    void onMap(Function<String, Integer> mapper) {}
}
```

**Enforcement.** javac `-Xlint:overloads`; Error Prone `FunctionalInterfaceClash` and `InconsistentOverloads`; Checkstyle `OverloadMethodsDeclarationOrder` (grouping only).

## A leading parameter makes one argument mandatory; fixed-arity overloads keep hot paths cheap (Effective Java, item 53)

**Practice on JDK 25.** Use varargs only when the number of arguments really varies. When at least one argument is required, take it as a leading parameter so the compiler enforces it. On hot paths, add fixed-arity overloads for the common counts, as `List.of` does.

**Example.**

```java
import java.nio.file.Path;

final class Workspace {
    private final Path root;

    Workspace(Path root) { this.root = root; }

    /// Resolves one or more path segments under the workspace root.
    Path file(String segment, String... more) {
        Path resolved = root.resolve(segment);
        for (String next : more) resolved = resolved.resolve(next);
        return resolved;
    }
}
```

**Enforcement.** PMD `UseVarargs` suggests varargs for a trailing array parameter; many projects turn it off.
