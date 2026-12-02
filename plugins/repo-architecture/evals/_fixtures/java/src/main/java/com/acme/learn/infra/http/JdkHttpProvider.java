package com.acme.learn.infra.http;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.Map;

/** Sends requests with the JDK's client, to the address the app gave each target. */
public final class JdkHttpProvider implements HttpProvider {

    private static final ObjectMapper JSON = new ObjectMapper();

    private final HttpClient client = HttpClient.newHttpClient();
    private final Map<String, URI> targets;

    public JdkHttpProvider(Map<String, URI> targets) {
        this.targets = Map.copyOf(targets);
    }

    @Override
    public HttpResponse send(HttpRequest request) {
        try {
            var body = request.json() == null
                    ? java.net.http.HttpRequest.BodyPublishers.noBody()
                    : java.net.http.HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(request.json()));
            var outgoing = java.net.http.HttpRequest.newBuilder(targets.get(request.target()).resolve(request.path()))
                    .header("Content-Type", "application/json")
                    .method(request.method(), body)
                    .build();
            var incoming = client.send(outgoing, BodyHandlers.ofString());
            Map<String, Object> json = incoming.body().isEmpty()
                    ? Map.of()
                    : JSON.readValue(incoming.body(), new TypeReference<>() {});
            return new HttpResponse(incoming.statusCode(), json);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException(e);
        }
    }
}
