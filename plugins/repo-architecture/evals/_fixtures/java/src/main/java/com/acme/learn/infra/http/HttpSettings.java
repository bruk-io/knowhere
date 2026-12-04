package com.acme.learn.infra.http;

import java.net.URI;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Where each target lives. The app binds it from the environment; its checks run wherever it is built. */
public record HttpSettings(Map<String, URI> targets) {

    private static final List<String> REQUIRED = List.of("courses", "enrolments");

    public HttpSettings {
        targets = targets == null ? Map.of() : Map.copyOf(targets);
        var missing = new ArrayList<String>();
        for (String target : REQUIRED) {
            URI address = targets.get(target);
            if (address == null) {
                missing.add("http.targets." + target + " is not set");
            } else if (!address.isAbsolute() || address.getHost() == null) {
                missing.add("http.targets." + target + " is not an absolute address: " + address);
            }
        }
        if (!missing.isEmpty()) {
            throw new IllegalArgumentException(String.join("; ", missing));
        }
    }
}
