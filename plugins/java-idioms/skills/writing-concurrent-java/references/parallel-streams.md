# Parallel streams for CPU batches, `mapConcurrent` for I/O fan-out (JDK 24)

Item 48 on JDK 25.

## Practice

- A parallel stream is for CPU-bound, data-parallel batch work. Parallelise only after measuring, with a source that splits well (`ArrayList`, arrays, `IntStream.range`), stateless lambdas and enough work per element.
- Not in request handlers: every parallel stream in the process shares `ForkJoinPool.commonPool()`, so concurrent requests queue behind each other, and a blocking call inside one stalls them all.
- Never do blocking I/O inside a parallel stream.
- For I/O-bound fan-out from a stream, use `Gatherers.mapConcurrent(maxConcurrency, fn)` (final in JDK 24). It runs each call on a virtual thread, caps how many are in flight, and keeps encounter order.
- Stateful lambdas race in parallel, and synchronising them cancels the gain. Collect with a collector, not by adding to a shared list.
- A gatherer runs in parallel only if it supplies a combiner (`Gatherer.of`); `Gatherer.ofSequential` and the default combiner keep it sequential.

## Example

Runs on JDK 25 and prints `[1:virtual, 2:virtual, 3:virtual, 4:virtual]`: input order, although later ids finish first.

```java
import java.util.List;
import java.util.stream.Gatherers;

public final class FanOut {
    static String fetch(int id) {
        try { Thread.sleep(50L * (5 - id)); }        // later ids finish first
        catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        return id + (Thread.currentThread().isVirtual() ? ":virtual" : ":platform");
    }

    public static void main(String[] args) {
        // at most 3 calls in flight, results in input order
        List<String> results = List.of(1, 2, 3, 4)
            .stream()
            .gather(Gatherers.mapConcurrent(3, FanOut::fetch))
            .toList();
        System.out.println(results);
    }
}
```

## Enforcement

- `parallel-stream`: `parallelStream()`, and `.parallel()` on a chain that starts from a stream source. It misses `.parallel()` on a stream held in a variable. Treat a hit as a prompt for review; suppress measured, benchmarked code with a comment pointing at the benchmark.
- Error Prone has no parallel-stream pattern.
- Judgement: whether the work is CPU-bound and large enough, and whether the code runs per request.
