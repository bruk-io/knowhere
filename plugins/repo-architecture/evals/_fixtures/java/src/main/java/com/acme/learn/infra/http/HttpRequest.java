package com.acme.learn.infra.http;

import java.util.Map;

/**
 * A request described as data, so building one is pure and only a provider performs it.
 *
 * @param target the name of the service, which the app maps to an address
 */
public record HttpRequest(String target, String method, String path, Map<String, Object> json) {

    public HttpRequest {
        json = json == null ? null : Map.copyOf(json);
    }
}
