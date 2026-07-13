package com.tsa;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Entry point for the Team Shape Analyzer REST API + AI layer.
 *
 * <p>The API is read-only over the precomputed metric tables (SPEC.md §2) and owns the
 * AI layer (report generation + agentic analyst). It never computes tactical metrics.
 */
@SpringBootApplication
public class TeamShapeAnalyzerApplication {

    public static void main(String[] args) {
        SpringApplication.run(TeamShapeAnalyzerApplication.class, args);
    }
}
