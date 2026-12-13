package com.eventmanagement.booking;

import org.springframework.http.HttpStatus;

public class ApiException extends RuntimeException {
    private final String error;
    private final HttpStatus status;

    public ApiException(String error, String message, HttpStatus status) {
        super(message);
        this.error = error;
        this.status = status;
    }

    public String error() {
        return error;
    }

    public HttpStatus status() {
        return status;
    }
}
