package com.acme.learn;

import com.acme.learn.infra.http.HttpSettings;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.context.properties.bind.Binder;

/** Every owner's settings, bound at once so that every problem is reported together. */
record Settings(HttpSettings http) {

    static Settings bind(Binder binder) {
        var problems = new ArrayList<String>();
        var http = bound(binder, "http", HttpSettings.class, problems);
        if (!problems.isEmpty()) {
            throw new IllegalArgumentException(String.join("\n", problems));
        }
        return new Settings(http);
    }

    private static <T> T bound(Binder binder, String prefix, Class<T> type, List<String> problems) {
        try {
            return binder.bindOrCreate(prefix, type);
        } catch (RuntimeException problem) {
            Throwable cause = problem;
            while (cause.getCause() != null) {
                cause = cause.getCause();
            }
            problems.add(prefix + ": " + cause.getMessage());
            return null;
        }
    }
}
