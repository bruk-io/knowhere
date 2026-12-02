package com.acme.learn.infra.http;

import java.util.Map;

/** A response as data: its status and its JSON body. */
public record HttpResponse(int status, Map<String, Object> json) {

    public HttpResponse {
        json = Map.copyOf(json);
    }
}
