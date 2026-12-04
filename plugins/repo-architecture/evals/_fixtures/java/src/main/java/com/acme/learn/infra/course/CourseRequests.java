package com.acme.learn.infra.course;

import com.acme.learn.infra.http.HttpRequest;
import com.acme.learn.infra.http.HttpResponse;
import java.time.Instant;
import java.util.Map;

/** How to reach courses: the request, and how to read the service's answer. */
public final class CourseRequests {

    private CourseRequests() {}

    public static HttpRequest courseRequest(String courseId) {
        return new HttpRequest("courses", "GET", "/courses/" + courseId, null);
    }

    /**
     * Reads the service's answer.
     *
     * @throws IllegalArgumentException if a field is missing or cannot be read as its type
     */
    public static CourseData parseCourse(HttpResponse response) {
        Map<String, Object> body = response.json();
        if (!(body.get("price") instanceof Map<?, ?> price)) {
            throw new IllegalArgumentException("price is not an object");
        }
        return new CourseData(
                String.valueOf(body.get("id")),
                Long.parseLong(String.valueOf(price.get("amount"))),
                String.valueOf(price.get("currency")),
                Instant.parse(String.valueOf(body.get("end_time"))));
    }
}
