package com.acme.learn.infra.enrolment;

import com.acme.learn.infra.http.HttpRequest;
import java.util.Map;

/** How to reach the enrolments service. */
public final class EnrolmentRequests {

    private EnrolmentRequests() {}

    public static HttpRequest enrolRequest(String courseId) {
        return new HttpRequest("enrolments", "POST", "/enrolments", Map.of("course_id", courseId));
    }
}
