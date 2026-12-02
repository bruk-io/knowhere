package com.acme.learn.presentation.enrolment;

import static org.assertj.core.api.Assertions.assertThat;

import com.acme.learn.infra.http.HttpResponse;
import com.acme.learn.infra.http.StubHttpProvider;
import java.util.Map;
import org.junit.jupiter.api.Test;

class EnrolmentDataFetcherTest {

    private static HttpResponse course(long amount) {
        return new HttpResponse(200, Map.of(
                "id", "1",
                "price", Map.of("amount", amount, "currency", "USD"),
                "end_time", "2026-12-01T12:00:00Z"));
    }

    @Test
    void aPaidCourseIsEnrolledIn() {
        var http = new StubHttpProvider(Map.of(
                "GET /courses/1", course(1999),
                "POST /enrolments", new HttpResponse(201, Map.of())));

        assertThat(new EnrolmentDataFetcher(http).enrol("1")).isEqualTo(new EnrolResult(true, null));
        assertThat(http.sent()).hasSize(2);
    }

    @Test
    void aRefusedEnrolmentSendsNothing() {
        var http = new StubHttpProvider(Map.of("GET /courses/1", course(0)));

        assertThat(new EnrolmentDataFetcher(http).enrol("1"))
                .isEqualTo(new EnrolResult(false, "free courses need no enrolment"));
        assertThat(http.sent()).hasSize(1);
    }
}
