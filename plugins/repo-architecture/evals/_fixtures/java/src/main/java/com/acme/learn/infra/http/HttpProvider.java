package com.acme.learn.infra.http;

/** Performs a request. The only HTTP I/O in the repository goes through an implementation of this. */
public interface HttpProvider {

    HttpResponse send(HttpRequest request);
}
