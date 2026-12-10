
// =========================================
// RESULT PREDICTOR - FRONTEND INTERACTIONS
// =========================================

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("prediction-form");
    const absencesInput = document.getElementById("absences");
    const message = document.getElementById("form-message");
    const predictButton = document.getElementById("predict-button");
    const resultSection = document.getElementById("prediction-result");

    // If Flask has rendered a prediction, bring the result into view.
    if (resultSection) {
        resultSection.scrollIntoView({
            behavior: window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches ? "auto" : "smooth",
            block: "start"
        });
    }

    if (!form || !absencesInput || !predictButton) {
        return;
    }

    // Clear custom validation feedback when the user edits absences.
    absencesInput.addEventListener("input", () => {
        if (message) {
            message.textContent = "";
        }

        absencesInput.setCustomValidity("");
    });

    form.addEventListener("submit", (event) => {
        if (message) {
            message.textContent = "";
        }

        absencesInput.setCustomValidity("");

        // Keep client-side checks aligned with the backend rules.
        const studytime = Number(
            document.getElementById("studytime").value
        );

        const absencesText = absencesInput.value.trim();
        const absences = Number(absencesText);

        const freetime = Number(
            document.getElementById("freetime").value
        );

        const health = Number(
            document.getElementById("health").value
        );

        let error = "";

        if (!Number.isInteger(studytime) ||
            studytime < 1 || studytime > 4) {
            error = "Please select a study-time category from 1 to 4.";
        } else if (
            absencesText === "" ||
            !Number.isSafeInteger(absences) ||
            absences < 0
        ) {
            error = "Absences must be a non-negative whole number.";
            absencesInput.setCustomValidity(error);
        } else if (!Number.isInteger(freetime) ||
                   freetime < 1 || freetime > 5) {
            error = "Please select a free-time rating from 1 to 5.";
        } else if (!Number.isInteger(health) ||
                   health < 1 || health > 5) {
            error = "Please select a health rating from 1 to 5.";
        }

        if (!form.checkValidity()) {
            event.preventDefault();
            form.reportValidity();
            return;
        }

        if (error) {
            event.preventDefault();

            if (message) {
                message.textContent = error;
            }

            return;
        }

        // Submit normally to Flask. Do not calculate predictions in JS.
        predictButton.disabled = true;
        predictButton.querySelector("span").textContent =
            "Processing your request...";

        predictButton.setAttribute("aria-busy", "true");
    });
});
