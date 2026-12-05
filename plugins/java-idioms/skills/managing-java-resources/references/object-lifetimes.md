# Long-lived holders still leak on JDK 25: hand the owner a way to let go

Item 7 on JDK 25. Nothing in the language or the GC contract changed, and modern collectors do not change the leak classes: a long-lived holder of short-lived objects, caches, listeners and statics.

## Practice

- For each object, ask who owns its lifetime. A reference from something that lives longer (an event bus, a registry, a pool, a cache, a static field) keeps the object, and everything it captures, alive.
- The longer-lived holder must give the owner a way to let go: a removal call, or an `AutoCloseable` handle returned by the registration, which the owner closes.
- When the holder cannot know when the owner is done, hold the target through a reference that does not keep it alive (`WeakReference`, `WeakHashMap`).
- A cache gets a size or time bound, or entries that expire.
- Prefer small scopes over setting locals to `null`. Clear a slot only in a class that manages its own storage (an array-backed buffer or object pool), where the GC cannot know which slots are live.

## Example

```java
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;

// avoid: the bus lives as long as the process and keeps every handler,
// and everything each handler captures, reachable
class LeakyBus<E> {
    private final List<Consumer<E>> handlers = new ArrayList<>();
    void subscribe(Consumer<E> handler) { handlers.add(handler); }
    void publish(E event) { handlers.forEach(h -> h.accept(event)); }
}

// prefer: subscribing returns a handle; closing it lets go of the handler
final class EventBus<E> {
    interface Subscription extends AutoCloseable {
        @Override void close();                 // no checked exception
    }

    private final List<Consumer<E>> handlers = new CopyOnWriteArrayList<>();

    Subscription subscribe(Consumer<E> handler) {
        handlers.add(handler);
        return () -> handlers.remove(handler);
    }

    void publish(E event) { handlers.forEach(h -> h.accept(event)); }
}

// whoever owns the screen owns the subscription and releases it
final class PriceScreen implements AutoCloseable {
    private final EventBus.Subscription subscription;

    PriceScreen(EventBus<String> bus) {
        this.subscription = bus.subscribe(this::onPrice);
    }

    private void onPrice(String update) { /* redraw */ }

    @Override public void close() { subscription.close(); }
}
```

## Enforcement

Judgement. No static rule finds these leaks; a check that asks for locals to be nulled would be noise. Find leaks by profiling: JFR and heap dumps.
