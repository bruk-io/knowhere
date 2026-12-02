package com.acme.learn.domain.course;

import java.time.Instant;
import java.util.Objects;

/**
 * The course every part of the platform sees.
 *
 * @param id the course's id
 * @param priceCents the price in US cents
 * @param endsAt when the course ends
 */
public record Course(String id, long priceCents, Instant endsAt) {

    public Course {
        Objects.requireNonNull(id, "id");
        Objects.requireNonNull(endsAt, "endsAt");
    }

    /**
     * Makes a course from the facts about it.
     *
     * @throws IllegalArgumentException if the price is in a currency the platform does not support
     */
    public static Course of(String id, long priceAmount, String currency, Instant endsAt) {
        if (!currency.equals("USD")) {
            throw new IllegalArgumentException("unsupported currency " + currency);
        }
        return new Course(id, priceAmount, endsAt);
    }
}
