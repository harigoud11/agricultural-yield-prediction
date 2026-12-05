
// ============================================
// AGRICULTURAL INTELLIGENCE PLATFORM
// FARMER DASHBOARD JAVASCRIPT
// ============================================

const API_BASE_URL = "http://127.0.0.1:8001";


// ============================================
// COMMON DROPDOWN HELPER
// ============================================

function populateDropdown(id, values, placeholder) {

    const dropdown = document.getElementById(id);

    if (!dropdown) return;

    dropdown.innerHTML = "";

    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.textContent = placeholder;

    dropdown.appendChild(defaultOption);

    (values || []).forEach(value => {

        const option = document.createElement("option");

        option.value = value;
        option.textContent = value;

        dropdown.appendChild(option);

    });
}


// ============================================
// 1. LOAD AGRICULTURAL OVERVIEW
// ============================================

async function loadAgriculturalOverview() {

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/overview`
        );

        if (!response.ok) {
            throw new Error("Unable to load agricultural overview.");
        }

        const data = await response.json();

        const totalStates = document.getElementById("total-states");
        const totalDistricts = document.getElementById("total-districts");
        const totalCrops = document.getElementById("total-crops");
        const totalRecords = document.getElementById("total-records");

        if (totalStates) {
            totalStates.textContent = data.total_states ?? 0;
        }

        if (totalDistricts) {
            totalDistricts.textContent = data.total_districts ?? 0;
        }

        if (totalCrops) {
            totalCrops.textContent = data.total_crops ?? 0;
        }

        if (totalRecords) {
            totalRecords.textContent =
                Number(data.total_records || 0).toLocaleString("en-IN");
        }

    } catch (error) {

        console.error("Overview error:", error);

    }
}


// ============================================
// 2. LOAD STATES, DISTRICTS AND OPTIONS
// ============================================

async function loadLocationOptions() {

    try {

        const response = await fetch(
            `${API_BASE_URL}/indian-options`
        );

        if (!response.ok) {
            throw new Error("Unable to load agricultural options.");
        }

        const data = await response.json();

        // ------------------------------
        // Prediction dropdowns
        // ------------------------------

        populateDropdown("state", data.states, "Select State");
        populateDropdown("crop", data.crops, "Select Crop");
        populateDropdown("season", data.seasons, "Select Season");

        const predictionDistrict = document.getElementById("district");
        const soilDropdown = document.getElementById("soil-type");

        if (predictionDistrict) {
            populateDropdown("district", [], "Select District");
            predictionDistrict.disabled = true;
        }

        if (soilDropdown) {
            populateDropdown("soil-type", [], "Select District First");
            soilDropdown.disabled = true;
        }

        // ------------------------------
        // Availability dropdowns
        // ------------------------------

        populateDropdown(
            "availability-state",
            data.states,
            "Select State"
        );

        const availabilityDistrict =
            document.getElementById("availability-district");

        if (availabilityDistrict) {
            populateDropdown(
                "availability-district",
                [],
                "Select District"
            );

            availabilityDistrict.disabled = true;
        }

        


        // ------------------------------
        // Advisor dropdowns
        // ------------------------------

        populateDropdown(
            "advisor-state",
            data.states,
            "Select State"
        );

        populateDropdown(
            "advisor-crop",
            data.crops,
            "Select Crop"
        );

        populateDropdown(
            "advisor-season",
            data.seasons,
            "Select Season"
        );

        const advisorDistrict =
            document.getElementById("advisor-district");

        if (advisorDistrict) {
            populateDropdown(
                "advisor-district",
                [],
                "Select District"
            );

            advisorDistrict.disabled = true;
        }

        // ============================================
        // PREDICTION STATE CHANGE
        // ============================================

        const stateDropdown = document.getElementById("state");

        if (stateDropdown) {

            stateDropdown.addEventListener("change", function () {

                const selectedState = this.value;

                const districts =
                    data.districts?.[selectedState] || [];

                populateDropdown(
                    "district",
                    districts,
                    "Select District"
                );

                const districtDropdown =
                    document.getElementById("district");

                if (districtDropdown) {
                    districtDropdown.disabled = districts.length === 0;
                }

                populateDropdown(
                    "soil-type",
                    [],
                    "Select District First"
                );

                const soil = document.getElementById("soil-type");

                if (soil) {
                    soil.disabled = true;
                }

            });

        }

        // ============================================
        // PREDICTION DISTRICT CHANGE
        // ============================================

        const districtDropdown = document.getElementById("district");

        if (districtDropdown) {

            districtDropdown.addEventListener("change", function () {

                const state =
                    document.getElementById("state")?.value;

                const district = this.value;

                const soilTypes =
                    data.soil_types_by_district?.[state]?.[district] || [];

                populateDropdown(
                    "soil-type",
                    soilTypes,
                    "Select Soil Type"
                );

                const soil = document.getElementById("soil-type");

                if (soil) {
                    soil.disabled = soilTypes.length === 0;
                }

            });

        }

        // ============================================
        // AVAILABILITY STATE CHANGE
        // ============================================

        const availabilityState =
            document.getElementById("availability-state");

        if (availabilityState) {

            availabilityState.addEventListener("change", function () {

                const selectedState = this.value;

                const districts =
                    data.districts?.[selectedState] || [];

                populateDropdown(
                    "availability-district",
                    districts,
                    "Select District"
                );

                const district =
                    document.getElementById("availability-district");

                if (district) {
                    district.disabled = districts.length === 0;
                }

                const button =
                    document.getElementById("check-availability");

                if (button) {
                    button.disabled = true;
                }

                const results =
                    document.getElementById("availability-results");

                if (results) {
                    results.innerHTML =
                        "<p>Select your state and district to explore crop records.</p>";
                }

            });

            availabilityDistrict.addEventListener("change", function () {
    const button = document.getElementById("check-availability");

    if (button) {
        button.disabled = !this.value;
    }
});

        }

        // ============================================
        // ADVISOR STATE CHANGE
        // ============================================

        const advisorState =
            document.getElementById("advisor-state");

        if (advisorState) {

            advisorState.addEventListener("change", function () {

                const selectedState = this.value;

                const districts =
                    data.districts?.[selectedState] || [];

                populateDropdown(
                    "advisor-district",
                    districts,
                    "Select District"
                );

                const district =
                    document.getElementById("advisor-district");

                if (district) {
                    district.disabled = districts.length === 0;
                }

            });

        }

        console.log("Agricultural dropdowns loaded successfully.");

    } catch (error) {

        console.error("Agricultural options error:", error);

    }

}


// ============================================
// 3. CHECK CROP AVAILABILITY
// ============================================

async function checkCropAvailability() {

    const state =
        document.getElementById("availability-state")?.value;

    const district =
        document.getElementById("availability-district")?.value;

    const resultsContainer =
        document.getElementById("availability-results");

    if (!state || !district || !resultsContainer) {
        return;
    }

    resultsContainer.innerHTML =
        "<p>Checking crop availability...</p>";

    try {

        const url =
            `${API_BASE_URL}/farmer/crop-availability?state=${encodeURIComponent(state)}&district=${encodeURIComponent(district)}`;

        const response = await fetch(url);

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to retrieve crop availability."
            );
        }

        displayCropAvailability(data);

    } catch (error) {

        console.error("Crop availability error:", error);

        resultsContainer.innerHTML = `
            <p class="error-message">
                ${error.message}
            </p>
        `;

    }

}


// ============================================
// 4. DISPLAY CROP AVAILABILITY
// ============================================

function displayCropAvailability(data) {

    const results =
        document.getElementById("availability-results");

    if (!results) return;

    const crops = Array.isArray(data.crops) ? data.crops : [];

    results.innerHTML = `

        <div class="availability-summary">

            <div>
                <h3>Crop Availability Report</h3>
                <p>${data.district || "N/A"}, ${data.state || "N/A"}</p>
            </div>

            <div class="availability-total">
                <span>${data.total_crops ?? crops.length}</span>
                <small>Crops Found</small>
            </div>

        </div>

        <div class="crop-availability-grid">

            ${crops.map(crop => `

                <div class="crop-availability-card">

                    <div class="crop-card-top">
                        <h4>${crop.Crop ?? "Unknown Crop"}</h4>
                        <span class="crop-status">Available</span>
                    </div>

                    <div class="crop-record-count">
                        ${Number(crop.Records || 0).toLocaleString("en-IN")}
                        <small>Records</small>
                    </div>

                    <div class="crop-card-details">

                        <div>
                            <span>Available Seasons</span>
                            <strong>${crop.Available_Seasons ?? "N/A"}</strong>
                        </div>

                        <div>
                            <span>Data Quality</span>
                            <strong>${crop.Data_Quality ?? "N/A"}</strong>
                        </div>

                    </div>

                </div>

            `).join("")}

        </div>

    `;

}


// ============================================
// 5. YIELD PREDICTION FORM
// ============================================

function initializePredictionForm() {

    const predictionForm =
        document.getElementById("prediction-form");

    if (!predictionForm) return;

    predictionForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const resultBox =
            document.getElementById("prediction-result");

        if (!resultBox) return;

        // Convert numerical inputs
        const getValue = (id) => {

            const element = document.getElementById(id);

            if (!element || element.value.trim() === "") {
                return null;
            }

            return Number(element.value);

        };

        const payload = {

            Year: getValue("year"),

            State: document.getElementById("state")?.value || "",

            District: document.getElementById("district")?.value || "",

            Crop: document.getElementById("crop")?.value || "",

            Season: document.getElementById("season")?.value || "",

            "Soil Type":
                document.getElementById("soil-type")?.value || "",

            Temperature: getValue("temperature"),

            Rainfall: getValue("rainfall"),

            Humidity: getValue("humidity"),

            pH: getValue("ph"),

            Nitrogen: getValue("nitrogen"),

            Phosphorus: getValue("phosphorus"),

            Potassium: getValue("potassium"),

            Pesticide: getValue("pesticide")

        };

        // Validate required fields
        if (
            payload.Year === null ||
            !payload.State ||
            !payload.District ||
            !payload.Crop ||
            !payload.Season ||
            !payload["Soil Type"]
        ) {

            resultBox.innerHTML = `
                <p class="error-message">
                    Please complete all required fields.
                </p>
            `;

            return;

        }

        resultBox.innerHTML =
            "<p>Calculating predicted yield...</p>";

        try {

            const response = await fetch(
                `${API_BASE_URL}/predict`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(payload)
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Prediction failed. Please check your inputs."
                );

            }

            displayPredictionResult(data);

        } catch (error) {

            console.error("Prediction error:", error);

            resultBox.innerHTML = `
                <p class="error-message">
                    ${error.message}
                </p>
            `;

        }

    });

}


// ============================================
// 6. DISPLAY PREDICTION RESULTS
// ============================================

function displayPredictionResult(data) {

    const resultBox =
        document.getElementById("prediction-result");

    if (!resultBox) {
        console.error("Prediction result container not found.");
        return;
    }

    if (!data || typeof data !== "object") {

        resultBox.innerHTML = `
            <p class="error-message">
                Unable to display prediction results.
            </p>
        `;

        return;
    }

    // Automatically estimated features
    const estimatedFeatures =
        data.auto_filled_features || {};

    const estimatedNames =
        Object.keys(estimatedFeatures);

    let estimatedHTML = "";

    if (estimatedNames.length > 0) {

        estimatedHTML = `

            <h3>Automatically Estimated Features</h3>

            <p>
                These values were estimated from:
                <strong>${data.default_source || "Historical Dataset"}</strong>
            </p>

            <div class="estimated-feature-grid">

                ${estimatedNames.map(feature => `

                    <div class="estimated-feature">

                        <span>${feature}</span>

                        <strong>
                            ${estimatedFeatures[feature] ?? "N/A"}
                        </strong>

                    </div>

                `).join("")}

            </div>

        `;

    } else {

        estimatedHTML = `
            <p>All numerical features were provided by you.</p>
        `;

    }

    // Format predicted yield
    const predictedYield =
        Number(data.predicted_yield_kg_per_hectare);

    const formattedYield =
        Number.isFinite(predictedYield)
            ? predictedYield.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            })
            : "Not Available";

    // Display result
    resultBox.innerHTML = `

        <div class="prediction-success">

            <h2>Yield Prediction Result</h2>

            <div class="predicted-yield">

                <span>Predicted Agricultural Yield</span>

                <h1>
                    ${formattedYield}
                    <small>kg/ha</small>
                </h1>

            </div>

            <div class="prediction-details">

                <p><strong>State:</strong> ${data.state || "N/A"}</p>

                <p><strong>District:</strong> ${data.district || "N/A"}</p>

                <p><strong>Crop:</strong> ${data.crop || "N/A"}</p>

                <p><strong>Season:</strong> ${data.season || "N/A"}</p>

                <p><strong>Year:</strong> ${data.year ?? "N/A"}</p>

                <p><strong>Model:</strong> ${data.model_used || "N/A"}</p>

            </div>

            ${estimatedHTML}

            <p class="prediction-note">
                Estimated feature values are historical dataset-based
                estimates, not live measurements.
            </p>

        </div>

    `;

}


// ============================================
// 7. INITIALIZE SMART ADVISOR
// ============================================

function initializeSmartAdvisor() {

    const advisorForm =
        document.getElementById("smart-advisor-form");

    if (!advisorForm) return;

    advisorForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const state =
            document.getElementById("advisor-state")?.value;

        const district =
            document.getElementById("advisor-district")?.value;

        const crop =
            document.getElementById("advisor-crop")?.value;

        const season =
            document.getElementById("advisor-season")?.value;

        const message =
            document.getElementById("advisor-message");

        const results =
            document.getElementById("advisor-results");

        if (!state || !district || !crop || !season) {

            if (message) {
                message.textContent =
                    "Please select state, district, crop and season.";
            }

            return;

        }

        if (message) {
            message.textContent =
                "Loading historical agricultural insights...";
        }

        if (results) {
            results.style.display = "none";
        }

        try {

            const params = new URLSearchParams({
                state,
                district,
                crop,
                season
            });

            const response = await fetch(
                `${API_BASE_URL}/farmer/smart-advisor?${params.toString()}`
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Unable to load agricultural insights."
                );

            }

            displayAdvisorInsights(data);

            if (message) {
                message.textContent = "";
            }

        } catch (error) {

            console.error("Smart Advisor error:", error);

            if (message) {
                message.textContent = error.message;
            }

        }

    });

}


// ============================================
// 8. DISPLAY SMART ADVISOR INSIGHTS
// ============================================

function displayAdvisorInsights(data) {

    const results =
        document.getElementById("advisor-results");

    const selection =
        document.getElementById("advisor-selection");

    const recordCount =
        document.getElementById("advisor-record-count");

    const statistics =
        document.getElementById("advisor-statistics");

    const dataNote =
        document.getElementById("advisor-data-note");

    const safetyGuidance =
        document.getElementById("advisor-safety-guidance");

    if (!results || !statistics) {
        console.error("Smart Advisor result elements not found.");
        return;
    }

    // Selected location and crop
    if (selection) {

        selection.textContent =
            `${data.state}, ${data.district} | ${data.crop} | ${data.season}`;

    }

    // Historical records
    if (recordCount) {

        recordCount.textContent =
            `Historical Records: ${Number(data.historical_records || 0).toLocaleString("en-IN")}`;

    }

    // Statistics
    const metrics = [
        {
            key: "Nitrogen",
            label: "Nitrogen"
        },
        {
            key: "Phosphorus",
            label: "Phosphorus"
        },
        {
            key: "Potassium",
            label: "Potassium"
        },
        {
            key: "Fertilizer",
            label: "Fertilizer"
        },
        {
            key: "Pesticide",
            label: "Pesticide"
        }
    ];

    statistics.innerHTML = metrics.map(metric => {

        const item =
            data.statistics?.[metric.key] || {};

        const format = value =>
            Number.isFinite(Number(value))
                ? Number(value).toLocaleString("en-IN", {
                    maximumFractionDigits: 2
                })
                : "N/A";

        return `

            <div class="stat-card">

                <h3>${metric.label}</h3>

                <p>
                    <span>Average</span>
                    <strong>${format(item.average)}</strong>
                </p>

                <p>
                    <span>Median</span>
                    <strong>${format(item.median)}</strong>
                </p>

                <p>
                    <span>Minimum</span>
                    <strong>${format(item.min)}</strong>
                </p>

                <p>
                    <span>Maximum</span>
                    <strong>${format(item.max)}</strong>
                </p>

            </div>

        `;

    }).join("");

    // Dataset note
    if (dataNote) {

        dataNote.textContent =
            data.data_note ||
            "Values represent historical dataset observations.";

    }

    // Safety guidance
    if (safetyGuidance) {

        const guidance =
            Array.isArray(data.safety_guidance)
                ? data.safety_guidance
                : [];

        safetyGuidance.innerHTML = "";

        guidance.forEach(item => {

            const li = document.createElement("li");

            li.textContent = item;

            safetyGuidance.appendChild(li);

        });

    }

    results.style.display = "block";

}



// ============================================
// 10. LOAD CROP PERFORMANCE INSIGHTS
// ============================================

async function loadCropPerformanceInsights() {

    const container = document.getElementById(
        "crop-insights-content"
    );

    if (!container) return;

    container.innerHTML = "<p>Loading crop performance insights...</p>";

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/crop-performance`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to load crop performance."
            );
        }

        const crops = data.crop_performance || [];

        if (!crops.length) {
            container.innerHTML = "<p>No crop performance records available.</p>";
            return;
        }

        const highest = [...crops].sort(
            (a, b) => b.average_yield - a.average_yield
        )[0];

        const lowest = [...crops].sort(
            (a, b) => a.average_yield - b.average_yield
        )[0];

        const totalRecords = crops.reduce(
            (sum, crop) => sum + Number(crop.records || 0),
            0
        );

        const overallAverage = crops.reduce(
            (sum, crop) =>
                sum + Number(crop.average_yield || 0) *
                Number(crop.records || 0),
            0
        ) / totalRecords;

        const format = value =>
            Number(value).toLocaleString("en-IN", {
                maximumFractionDigits: 2
            });

        container.innerHTML = `

            <div class="crop-insights-summary">

                <div class="stat-card">
                    <h3>Total Crop Records</h3>
                    <h2>${totalRecords.toLocaleString("en-IN")}</h2>
                </div>

                <div class="stat-card">
                    <h3>Overall Average Yield</h3>
                    <h2>${format(overallAverage)} kg/ha</h2>
                </div>

                <div class="stat-card">
                    <h3>Highest Average Yield</h3>
                    <h2>${highest.Crop}</h2>
                    <p>${format(highest.average_yield)} kg/ha</p>
                </div>

                <div class="stat-card">
                    <h3>Lowest Average Yield</h3>
                    <h2>${lowest.Crop}</h2>
                    <p>${format(lowest.average_yield)} kg/ha</p>
                </div>

            </div>

            <h3>Crop-wise Performance Comparison</h3>

            <div class="table-responsive">

                <table>

                    <thead>
                        <tr>
                            <th>Crop</th>
                            <th>Records</th>
                            <th>Average Yield (kg/ha)</th>
                            <th>Minimum Yield (kg/ha)</th>
                            <th>Maximum Yield (kg/ha)</th>
                        </tr>
                    </thead>

                    <tbody>

                        ${crops.map(crop => `

                            <tr>
                                <td>${crop.Crop}</td>
                                <td>${Number(crop.records).toLocaleString("en-IN")}</td>
                                <td>${format(crop.average_yield)}</td>
                                <td>${format(crop.minimum_yield)}</td>
                                <td>${format(crop.maximum_yield)}</td>
                            </tr>

                        `).join("")}

                    </tbody>

                </table>

            </div>

            <p class="prediction-note">
                Crop performance is calculated using historical
                agricultural records.
                Yield unit: kg/ha.
            </p>

        `;

    } catch (error) {

        console.error("Crop performance error:", error);

        container.innerHTML = `
            <p class="error-message">${error.message}</p>
        `;

    }
}


// ============================================
// 11. LOAD WEATHER & RAINFALL INSIGHTS
// ============================================

async function loadWeatherInsights() {

    const container = document.getElementById(
        "weather-insights-content"
    );

    if (!container) return;

    container.innerHTML = "<p>Loading weather and rainfall insights...</p>";

    try {

        const response = await fetch(
            `${API_BASE_URL}/farmer/weather-insights`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to load weather insights."
            );
        }

        const summary = data.weather_summary || {};

        const format = value =>
            Number(value).toLocaleString("en-IN", {
                maximumFractionDigits: 2
            });

        const metrics = [
            {
                key: "Temperature",
                label: "Temperature",
                unit: "°C"
            },
            {
                key: "Rainfall",
                label: "Rainfall",
                unit: "mm"
            },
            {
                key: "Humidity",
                label: "Humidity",
                unit: "%"
            }
        ];

        const summaryHTML = metrics.map(metric => {

            const item = summary[metric.key];

            if (!item) return "";

            return `

                <div class="stat-card">

                    <h3>${metric.label}</h3>

                    <p>
                        Average:
                        <strong>${format(item.average)} ${metric.unit}</strong>
                    </p>

                    <p>
                        Minimum:
                        <strong>${format(item.minimum)} ${metric.unit}</strong>
                    </p>

                    <p>
                        Maximum:
                        <strong>${format(item.maximum)} ${metric.unit}</strong>
                    </p>

                </div>

            `;

        }).join("");

        const yearlyTrends = data.yearly_trends || [];

        const yearlyHTML = yearlyTrends.map(item => `

            <tr>
                <td>${item.Year}</td>
                <td>${format(item.average_temperature)} °C</td>
                <td>${format(item.average_rainfall)} mm</td>
                <td>${format(item.average_humidity)} %</td>
                <td>${Number(item.records).toLocaleString("en-IN")}</td>
            </tr>

        `).join("");

        container.innerHTML = `

            <div class="weather-insights-summary">

                ${summaryHTML}

            </div>

            <h3>Historical Weather Trends</h3>

            <div class="table-responsive">

                <table>

                    <thead>
                        <tr>
                            <th>Year</th>
                            <th>Average Temperature</th>
                            <th>Average Rainfall</th>
                            <th>Average Humidity</th>
                            <th>Records</th>
                        </tr>
                    </thead>

                    <tbody>
                        ${yearlyHTML}
                    </tbody>

                </table>

            </div>

            <p class="prediction-note">
                ${data.data_note || "Historical weather statistics from agricultural records."}
            </p>

        `;

    } catch (error) {

        console.error("Weather insights error:", error);

        container.innerHTML = `
            <p class="error-message">${error.message}</p>
        `;

    }
}


// ============================================
// 9. INITIALIZE FARMER DASHBOARD
// ============================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("Initializing Farmer Dashboard...");

    // Load dashboard data
    loadAgriculturalOverview();

    // Load crop performance insights
loadCropPerformanceInsights();

// Load weather and rainfall insights
loadWeatherInsights();

    // Load dropdown options
    loadLocationOptions();

    // Connect prediction form
    initializePredictionForm();

    // Connect Smart Advisor
    initializeSmartAdvisor();

    // Connect crop availability button
    const availabilityButton =
        document.getElementById("check-availability");

    if (availabilityButton) {

        availabilityButton.addEventListener(
            "click",
            checkCropAvailability
        );

    }

    console.log("Farmer Dashboard initialized successfully.");

});
