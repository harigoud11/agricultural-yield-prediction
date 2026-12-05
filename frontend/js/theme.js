
// ============================================
// AGRICULTURAL INTELLIGENCE PLATFORM
// SHARED LIGHT / DARK THEME CONTROLLER
// ============================================

document.addEventListener("DOMContentLoaded", () => {

    const THEME_KEY = "agricultural-platform-theme";

    // ----------------------------------------
    // APPLY SAVED THEME
    // ----------------------------------------

    function applyTheme(theme) {

        const isDark = theme === "dark";

        document.documentElement.setAttribute(
            "data-theme",
            theme
        );

        document.body.setAttribute(
            "data-theme",
            theme
        );

        document.body.classList.toggle("dark", isDark);

        const toggleButton =
            document.getElementById("theme-toggle");

        if (toggleButton) {

            toggleButton.innerHTML = isDark
                ? "☀️ Light Mode"
                : "🌙 Dark Mode";

            toggleButton.setAttribute(
                "aria-label",
                isDark ? "Switch to light mode" : "Switch to dark mode"
            );

            toggleButton.setAttribute(
                "aria-pressed",
                String(isDark)
            );
        }

        localStorage.setItem(THEME_KEY, theme);

        // Notify other components, including charts.
        window.dispatchEvent(
            new CustomEvent("platform-theme-change", {
                detail: { theme }
            })
        );
    }


    // ----------------------------------------
    // CREATE THEME BUTTON
    // ----------------------------------------

    function createThemeButton() {

        if (document.getElementById("theme-toggle")) {
            return;
        }

        const button = document.createElement("button");

        button.id = "theme-toggle";
        button.type = "button";
        button.className = "theme-toggle";

        button.style.cssText = `
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 10px 16px;
            border: 1px solid var(--border, #dce7df);
            border-radius: 12px;
            background: var(--surface, #ffffff);
            color: var(--text, #183c2b);
            font-family: inherit;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
            white-space: nowrap;
            transition: all 0.25s ease;
        `;

        button.addEventListener("click", () => {

            const currentTheme =
                document.documentElement.getAttribute("data-theme");

            applyTheme(
                currentTheme === "dark" ? "light" : "dark"
            );

        });

        // Insert into the existing navigation/header.
        const navbar = document.querySelector(".navbar");
        const topbar = document.querySelector(".topbar");

        if (navbar) {

            navbar.appendChild(button);

        } else if (topbar) {

            topbar.appendChild(button);

        }
    }


    // ----------------------------------------
    // INITIALIZE
    // ----------------------------------------

    const savedTheme =
        localStorage.getItem(THEME_KEY) || "light";

    applyTheme(savedTheme);

    createThemeButton();

    console.log(
        "Agricultural theme controller initialized:",
        savedTheme
    );

});
