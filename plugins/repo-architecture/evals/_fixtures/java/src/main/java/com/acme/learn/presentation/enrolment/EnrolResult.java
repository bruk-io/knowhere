package com.acme.learn.presentation.enrolment;

import com.acme.learn.domain.enrolment.EnrolmentDecision;

/** How the answer to an enrolment looks to a consumer. */
public record EnrolResult(boolean enrolled, String reason) {

    static EnrolResult from(EnrolmentDecision decision) {
        return switch (decision) {
            case EnrolmentDecision.Enrol enrol -> new EnrolResult(true, null);
            case EnrolmentDecision.Refused refused -> new EnrolResult(false, refused.reason());
        };
    }
}
