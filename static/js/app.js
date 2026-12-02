"use strict";

document.querySelectorAll("[data-api-form]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const message = form.querySelector(".form-message");
        const button = form.querySelector('button[type="submit"]');
        const originalLabel = button.textContent;

        message.textContent = "";
        message.classList.remove("is-error");
        button.disabled = true;
        button.textContent = "Saving...";

        try {
            const response = await fetch(form.action, {
                method: form.method.toUpperCase(),
                headers: {
                    "Accept": "application/json",
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                },
                body: new URLSearchParams(new FormData(form)),
            });
            const result = await response.json();
            if (!response.ok) {
                throw new Error(result.error || "The request could not be completed.");
            }

            message.textContent = "Saved successfully.";
            window.setTimeout(() => window.location.reload(), 500);
        } catch (error) {
            message.textContent = error.message || "Unable to reach the server.";
            message.classList.add("is-error");
            button.disabled = false;
            button.textContent = originalLabel;
        }
    });
});

const instanceInfo = document.querySelector("[data-instance-info]");
if (instanceInfo) {
    fetch("/whoami", { headers: { "Accept": "application/json" } })
        .then((response) => {
            if (!response.ok) {
                throw new Error("Server details unavailable");
            }
            return response.json();
        })
        .then((details) => {
            instanceInfo.textContent = `Server: ${details.instance_label} (${details.hostname})`;
        })
        .catch(() => {
            instanceInfo.textContent = "Server: identification unavailable";
        });
}
