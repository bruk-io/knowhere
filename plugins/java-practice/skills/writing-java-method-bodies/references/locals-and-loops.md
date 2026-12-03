# Local variables, `var` and loops

Items 57 and 58, plus the `var` rules that go with them.

## Scope (item 57)

Declare a local at its first use and initialise it there. Keep methods and loops short. `var` raises the stakes: shrink the scope first, then decide whether `var` is safe, because a wide scope with an inferred type is hard to read and breaks quietly when the initialiser changes. Pattern matching for `instanceof` (16), for `switch` (21) and record patterns (21) scope a binding to where it is proven, which shrinks scope further.

```java
import java.util.List;

class Totals {
    // avoid: declared far from first use
    int sumOld(List<Integer> xs) {
        int total = 0;
        System.out.println("starting");
        log(xs.size());
        for (int x : xs) { total += x; }
        return total;
    }

    // prefer
    int sum(List<Integer> xs) {
        log(xs.size());
        int total = 0;
        for (int x : xs) { total += x; }
        return total;
    }

    private void log(int n) { System.out.println(n); }
}
```

Enforcement: Checkstyle `VariableDeclarationUsageDistance` (default distance 3; variables with side-effecting initialisers or early-acquired resources are false positives); PMD `PrematureDeclaration`. Leave PMD `LocalVariableCouldBeFinal` off; it is noise, not a scope check. Whether `var` suits a given scope is judgement.

## `var`

`var` (JEP 286, JDK 10) is legal only for locals. It makes the local's type the initialiser's exact type, so `var xs = new ArrayList<String>()` is an `ArrayList<String>`.

- Use it where the type is plain from the right-hand side and the scope is small: `var seen = new ArrayList<String>();`, loop variables, splitting a nested expression into named steps.
- Never with a bare diamond or an empty generic factory. `var q = new PriorityQueue<>()` infers `PriorityQueue<Object>`; `var xs = List.of()` infers `List<Object>`; `var m = new HashMap<>()` infers `HashMap<Object,Object>`. These compile and then fail at the first use that needs a real type. Pass an argument that carries the type (`new PriorityQueue<String>(cmp)`, `List.of(BigInteger.ZERO)`) or declare the type.
- When a local is long-lived, or you want to commit to an interface (`List`, `Map`), write the interface type. Fields, parameters and return types cannot use `var`, and they stay interface types; where order is part of the contract, declare `SequencedCollection`, `SequencedSet` or `SequencedMap` (JDK 21).
- Keep the collection type a framework documents on fields it maps or binds (JPA entity collections, bound configuration).
- `var` in lambda parameters (JEP 323, 11) is for adding an annotation or modifier to an implicitly typed parameter. All parameters use `var` or none do.
- Do not choose between mass-banning and mass-encouraging `var`: the OpenJDK style guide supports neither. Error Prone `Varifier` and PMD `UseExplicitTypes` pull opposite ways; enable at most one, and configure `UseExplicitTypes` (`allowCtors`, `allowLoopVariable`) rather than default-on.

```java
import java.util.ArrayList;
import java.util.List;
import java.util.PriorityQueue;
import java.util.stream.Collectors;

class Inference {
    // avoid: the element type is Object
    void bad() {
        var queue = new PriorityQueue<>();
        var empty = List.of();
        queue.add(42);
        System.out.println(empty);
    }

    // prefer: the type is on the right and the scope is small
    String ok(List<String> in) {
        var seen = new ArrayList<String>();
        var queue = new PriorityQueue<String>(String.CASE_INSENSITIVE_ORDER);
        for (var s : in) { seen.add(s); queue.add(s); }
        return seen.stream().collect(Collectors.joining(","));
    }
}
```

Enforcement: `var-with-bare-diamond` (empty constructor argument list only, so `new PriorityQueue<>(comparator)` does not match; `var xs = List.of()` is not covered, review it by hand). PMD `LooseCoupling` covers concrete collection types in declarations and does not see a `var` local. `var sb = new StringBuilder()` is fine, as there is no interface to prefer. Interface choice for fields and signatures is covered in designing-java-apis (item 64).

## Loops (item 58)

For-each wherever you only visit elements. For reverse order over a list, deque or sorted collection, use `coll.reversed()` (JDK 21) instead of counting down. Keep an index loop only when the index itself is needed. `getFirst()` and `getLast()` replace `get(size() - 1)`. An unused loop element is `for (var _ : list)` (JDK 22).

```java
import java.util.List;

class Walking {
    // avoid
    static void printBackwardOld(List<String> l) {
        for (int i = l.size() - 1; i >= 0; i--) System.out.println(l.get(i));
    }

    // prefer
    static void printBackward(List<String> l) {
        for (String s : l.reversed()) System.out.println(s);
    }

    static int count(List<String> l) {
        int n = 0;
        for (var _ : l) n++;
        return n;
    }
}
```

Enforcement: PMD `ForLoopCanBeForeach`; Error Prone `ForEachIterable`; `reverse-index-loop` (heuristic: it skips loops that call `list.remove(i)`, but flags a reverse loop that uses the index for something else).
