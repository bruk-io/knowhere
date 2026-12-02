package com.acme.learn.infra.http;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** The HTTP provider's mock: answers each request from a table and keeps what it was sent. */
public final class StubHttpProvider implements HttpProvider {

    private final Map<String, HttpResponse> answers;
    private final List<HttpRequest> sent = new ArrayList<>();

    public StubHttpProvider(Map<String, HttpResponse> answers) {
        this.answers = Map.copyOf(answers);
    }

    @Override
    public HttpResponse send(HttpRequest request) {
        sent.add(request);
        return answers.getOrDefault(request.method() + " " + request.path(), new HttpResponse(404, Map.of()));
    }

    public List<HttpRequest> sent() {
        return List.copyOf(sent);
    }
}
