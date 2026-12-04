# Return values: collections, streams, absence

What a method hands back when it returns many things, nothing, or maybe one thing. Item numbers refer to Effective Java, 3rd edition.

## A `Stream` is still not `Iterable`: return a `List` or sequenced type unless the result is lazy (Effective Java, item 47)

**Practice on JDK 25.** Return a `List`, `Set` or other `Collection` when the result is finite and callers may iterate it twice or in a `for` loop. Return a `Stream` only for a lazy, very large or one-shot result, and say so in the doc comment, including who closes it. When order is part of the contract, `List` or `SequencedCollection` (21) states it in the type.

**Why.** A `Stream` is still not `Iterable`, and `stream::iterator` used as an `Iterable` is one-shot: the second loop throws `IllegalStateException: stream has already been operated upon or closed`. `Stream.toList()` (16) makes returning a list cheap.

**Example.**

```java
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Stream;

final class AuditLog {
    private final Path file;

    AuditLog(Path file) { this.file = file; }

    /// The entries for one user, oldest first.
    List<String> entriesFor(String user) {
        try (Stream<String> lines = Files.lines(file)) {
            return lines.filter(line -> line.startsWith(user + " ")).toList();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    /// Every entry, read lazily. The caller must close the stream.
    ///
    /// @throws IOException if the file cannot be opened
    Stream<String> allEntries() throws IOException {
        return Files.lines(file);
    }
}
```

**Enforcement.** `public-returns-stream` (ast-grep: a public method returning `Stream`, `IntStream`, `LongStream` or `DoubleStream`; interface methods are missed; suppress a deliberately lazy result). Error Prone `StreamToIterable`.

## `List.of()` results are unmodifiable, so do not mix them with mutable returns (Effective Java, item 54)

**Practice on JDK 25.** When there are no elements, return `List.of()`, `Set.of()`, `Map.of()` or `Collections.emptyList()`, or an empty array; never `null`. `List.of()` and `Stream.toList()` results are unmodifiable, so do not return a mutable list on one path and an unmodifiable one on another.

**Enforcement.** Error Prone `ReturnsNullCollection` and `MixedMutabilityReturnType`; PMD `ReturnEmptyCollectionRatherThanNull`. Suppress on a method deliberately annotated `@Nullable`.

## `Optional` is a return type, except on Spring MVC binding parameters (Effective Java, item 55)

**Practice on JDK 25.** Return `Optional<T>` from a method whose result may be absent when the caller must decide what to do about it. Never use `Optional` as a field, a collection element or an ordinary method parameter, and never return `null` from a method declared to return `Optional`. Use the newer API: `ifPresentOrElse`, `or` and `stream` (9), the no-argument `orElseThrow()` (10), `isEmpty()` (11). For the first element of a sequence that must not be empty, `getFirst()` (21) throws `NoSuchElementException` instead.

**Framework exception.** A Spring MVC controller parameter bound with `@RequestParam`, `@RequestHeader` or `@PathVariable` may be `Optional`: Spring documents `Optional` as the way to mark such a parameter optional. Do not flag it or rewrite it.

**Example.**

```java
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class OrderController {
    private final Map<String, List<String>> ordersByCustomer = Map.of("c1", List.of("o1", "o2"));

    @GetMapping("/orders")
    List<String> orders(@RequestParam("customer") String customer,
                        @RequestParam("limit") Optional<Integer> limit) {   // fine: framework binding
        List<String> all = ordersByCustomer.getOrDefault(customer, List.of());
        return all.stream().limit(limit.orElse(all.size())).toList();
    }

    Optional<String> latest(String customer) {   // a result that may be absent
        return Optional.ofNullable(ordersByCustomer.get(customer))
            .filter(orders -> !orders.isEmpty())
            .map(List::getLast);
    }
}
```

**Enforcement.** Error Prone `NullableOptional`, `OptionalEquality`, `OptionalNotPresent`, `OptionalMapToOptional`. `optional-field-or-parameter` (ast-grep: `Optional` as a field or method parameter; parameters carrying `@RequestParam`, `@RequestHeader` or `@PathVariable` are the framework exception and must not be reported).
