package com.smartrobor.backend.planning.project.validation;

import static org.assertj.core.api.Assertions.assertThat;

import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import jakarta.validation.ValidatorFactory;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Set;
import java.util.stream.Collectors;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

/**
 * Bean Validation regression tests for FST-06 WBS 1.2.2 project creation and partial update rules.
 */
class ProjectRequestValidationTest {

    private static ValidatorFactory validatorFactory;
    private static Validator validator;

    @BeforeAll
    static void initValidator() {
        validatorFactory = Validation.buildDefaultValidatorFactory();
        validator = validatorFactory.getValidator();
    }

    @AfterAll
    static void closeValidator() {
        validatorFactory.close();
    }

    @Test
    void newProjectRejectsMissingCapitalSkillsAndGoalsAndAllowsZeroCapital() {
        CreateProjectRequest missingInputs = new CreateProjectRequest(
                "Coffee Cart", EntryMode.NEW, "Phnom Penh",
                null, "   ", null, null, null, null, null
        );

        assertThat(violationPaths(validator.validate(missingInputs)))
                .contains("budgetAmount", "skills", "goals");

        CreateProjectRequest negativeCapital = new CreateProjectRequest(
                "Coffee Cart", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("-0.01"), "Barista", "Launch shop", null, null, null, null
        );
        assertThat(violationPaths(validator.validate(negativeCapital)))
                .contains("budgetAmount");

        CreateProjectRequest zeroCapital = new CreateProjectRequest(
                "Service Startup", EntryMode.NEW, "Phnom Penh",
                BigDecimal.ZERO, "Graphic design", "Freelance clients", null, null, 11.5564, 104.9282
        );
        assertThat(validator.validate(zeroCapital)).isEmpty();
    }

    @Test
    void createProjectRejectsMissingRequiredCoreFieldsAndUnpairedOrInvalidCoordinates() {
        CreateProjectRequest missingCore = new CreateProjectRequest(
                "   ", null, "",
                new BigDecimal("100.00"), "Sales", "Grow", null, null, null, null
        );
        assertThat(violationPaths(validator.validate(missingCore)))
                .contains("title", "entryMode", "province");

        CreateProjectRequest onlyLat = new CreateProjectRequest(
                "Map Shop", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("100.00"), "Sales", "Grow", null, null, 11.55, null
        );
        assertThat(violationPaths(validator.validate(onlyLat))).contains("longitude");

        CreateProjectRequest onlyLon = new CreateProjectRequest(
                "Map Shop", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("100.00"), "Sales", "Grow", null, null, null, 104.92
        );
        assertThat(violationPaths(validator.validate(onlyLon))).contains("latitude");

        CreateProjectRequest outOfRangeAndNan = new CreateProjectRequest(
                "Map Shop", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("100.00"), "Sales", "Grow", null, null, 91.0, Double.NaN
        );
        assertThat(violationPaths(validator.validate(outOfRangeAndNan)))
                .contains("latitude", "longitude");
    }

    @Test
    void existingProjectPreservesOptionalPlanningFieldsRequiresOpenedOnAndRejectsBlankStringsOrNegativeCapital() {
        CreateProjectRequest validExisting = new CreateProjectRequest(
                "Existing Noodle Shop", EntryMode.EXISTING, "Siem Reap",
                null, null, null, null, LocalDate.of(2025, 5, 1), null, null
        );
        assertThat(validator.validate(validExisting)).isEmpty();

        CreateProjectRequest existingZeroCapital = new CreateProjectRequest(
                "Existing Shop", EntryMode.EXISTING, "Siem Reap",
                BigDecimal.ZERO, null, null, null, LocalDate.of(2025, 5, 1), null, null
        );
        assertThat(validator.validate(existingZeroCapital)).isEmpty();

        CreateProjectRequest existingMissingOpenedOn = new CreateProjectRequest(
                "Existing Noodle Shop", EntryMode.EXISTING, "Siem Reap",
                null, null, null, null, null, null, null
        );
        assertThat(violationPaths(validator.validate(existingMissingOpenedOn))).contains("openedOn");

        CreateProjectRequest existingBadOptionalInputs = new CreateProjectRequest(
                "Existing Noodle Shop", EntryMode.EXISTING, "Siem Reap",
                new BigDecimal("-10.00"), "   ", "\t", null, LocalDate.of(2025, 5, 1), null, null
        );
        assertThat(violationPaths(validator.validate(existingBadOptionalInputs)))
                .contains("budgetAmount", "skills", "goals");

        CreateProjectRequest newWithOperatingWithoutOpenedOn = new CreateProjectRequest(
                "Fast Launch", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("500.00"), "Cooking", "Sell lunch", ProjectStatus.OPERATING, null, null, null
        );
        assertThat(violationPaths(validator.validate(newWithOperatingWithoutOpenedOn))).contains("openedOn");
    }

    @Test
    void updateProjectPreservesPartialSemanticsAndRejectsBlankFieldsNegativeCapitalAndLocationConflicts() {
        UpdateProjectRequest emptyPatch = new UpdateProjectRequest(
                null, null, null, null, null, null, null, null, null, null
        );
        assertThat(validator.validate(emptyPatch)).isEmpty();

        UpdateProjectRequest zeroBudgetPatch = new UpdateProjectRequest(
                null, null, new BigDecimal("0.00"), null, null, null, null, null, null, null
        );
        assertThat(validator.validate(zeroBudgetPatch)).isEmpty();

        UpdateProjectRequest blankFieldsPatch = new UpdateProjectRequest(
                " ", "   ", new BigDecimal("-5.00"), "", "\n", null, null, null, null, null
        );
        assertThat(violationPaths(validator.validate(blankFieldsPatch)))
                .contains("title", "province", "skills", "goals", "budgetAmount");

        UpdateProjectRequest conflictingLocation = new UpdateProjectRequest(
                null, null, null, null, null, null, null, 11.55, 104.92, true
        );
        assertThat(violationPaths(validator.validate(conflictingLocation))).contains("clearLocation");

        UpdateProjectRequest unpairedCoords = new UpdateProjectRequest(
                null, null, null, null, null, null, null, 11.55, null, false
        );
        assertThat(violationPaths(validator.validate(unpairedCoords))).contains("longitude");

        UpdateProjectRequest nonFiniteCoords = new UpdateProjectRequest(
                null, null, null, null, null, null, null, Double.POSITIVE_INFINITY, -181.0, false
        );
        assertThat(violationPaths(validator.validate(nonFiniteCoords))).contains("latitude", "longitude");
    }

    @Test
    void rejectsAllWhitespaceVariantsIncludingUnicodeEmSpaceAndAcceptsKhmerAndEnglishText() {
        String[] blankSamples = {"", "   ", "\t\n\r", "\u2003", " \t\u2003\n "};

        for (String blank : blankSamples) {
            CreateProjectRequest badNew = new CreateProjectRequest(
                    blank, EntryMode.NEW, blank,
                    new BigDecimal("500.00"), blank, blank, null, null, null, null
            );
            assertThat(violationPaths(validator.validate(badNew)))
                    .as("Expected NEW create rejection for blank sample length=%d", blank.length())
                    .contains("title", "province", "skills", "goals");

            CreateProjectRequest badExistingOptional = new CreateProjectRequest(
                    "Valid Shop", EntryMode.EXISTING, "Phnom Penh",
                    null, blank, blank, null, LocalDate.of(2025, 5, 1), null, null
            );
            assertThat(violationPaths(validator.validate(badExistingOptional)))
                    .as("Expected EXISTING optional blank rejection for sample length=%d", blank.length())
                    .contains("skills", "goals");

            UpdateProjectRequest badPatch = new UpdateProjectRequest(
                    blank, blank, null, blank, blank, null, null, null, null, null
            );
            assertThat(violationPaths(validator.validate(badPatch)))
                    .as("Expected PATCH blank rejection for sample length=%d", blank.length())
                    .contains("title", "province", "skills", "goals");
        }

        // Valid Khmer text
        CreateProjectRequest khmerCreate = new CreateProjectRequest(
                "ហាងកាហ្វេភ្នំពេញ", EntryMode.NEW, "ភ្នំពេញ",
                new BigDecimal("1500.00"), "ឆុងកាហ្វេ", "បើកហាងកាហ្វេតូច", null, null, null, null
        );
        assertThat(validator.validate(khmerCreate)).isEmpty();

        // Valid English text
        CreateProjectRequest englishCreate = new CreateProjectRequest(
                "Coffee Corner", EntryMode.NEW, "Phnom Penh",
                new BigDecimal("1500.00"), "Barista", "Steady monthly profit", null, null, null, null
        );
        assertThat(validator.validate(englishCreate)).isEmpty();

        // Valid Khmer and English text surrounded by Unicode EM SPACE
        CreateProjectRequest unicodeWrapped = new CreateProjectRequest(
                "\u2003Coffee Corner\u2003", EntryMode.NEW, "\u2003ភ្នំពេញ\u2003",
                new BigDecimal("1500.00"), "\u2003Barista\u2003", "\u2003បើកហាងកាហ្វេតូច\u2003",
                null, null, null, null
        );
        assertThat(validator.validate(unicodeWrapped)).isEmpty();

        // Null optional fields during PATCH stay valid
        UpdateProjectRequest nullOptionalPatch = new UpdateProjectRequest(
                null, null, null, null, null, null, null, null, null, null
        );
        assertThat(validator.validate(nullOptionalPatch)).isEmpty();

        // Missing required fields during NEW creation
        CreateProjectRequest missingAllRequired = new CreateProjectRequest(
                null, null, null, null, null, null, null, null, null, null
        );
        assertThat(violationPaths(validator.validate(missingAllRequired)))
                .contains("title", "entryMode", "province");

        CreateProjectRequest missingNewRequired = new CreateProjectRequest(
                null, EntryMode.NEW, null, null, null, null, null, null, null, null
        );
        assertThat(violationPaths(validator.validate(missingNewRequired)))
                .contains("title", "province", "budgetAmount", "skills", "goals");
    }

    private <T> Set<String> violationPaths(Set<ConstraintViolation<T>> violations) {
        return violations.stream()
                .map(v -> v.getPropertyPath().toString())
                .collect(Collectors.toSet());
    }
}
