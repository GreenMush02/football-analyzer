package com.tsa.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * OpenAPI (springdoc) metadata. The UI is served at {@code /swagger-ui.html}.
 */
@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI teamShapeAnalyzerOpenApi() {
        return new OpenAPI()
                .info(new Info()
                        .title("Team Shape Analyzer API")
                        .description("Read-only tactical metrics + AI layer over StatsBomb open data.")
                        .version("0.1.0"));
    }
}
