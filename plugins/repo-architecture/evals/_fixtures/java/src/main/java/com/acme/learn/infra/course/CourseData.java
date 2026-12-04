package com.acme.learn.infra.course;

import java.time.Instant;

/** What the courses service says about a course, in its own terms. */
public record CourseData(String id, long priceAmount, String currency, Instant endTime) {}
