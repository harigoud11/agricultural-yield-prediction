
const API_BASE_URL = "https://agricultural-yield-prediction-9n4a.onrender.com";


// ============================================
// CHART.JS LIGHT / DARK THEME INTEGRATION
// ============================================

function getChartThemeColors() {
    const isDark =
        document.documentElement.getAttribute("data-theme") === "dark";

    return {
        text: isDark ? "#e6f1e9" : "#304b39",
        muted: isDark ? "#a9bbae" : "#718176",
        grid: isDark
            ? "rgba(220, 240, 225, 0.13)"
            : "rgba(40, 75, 50, 0.10)",
        tooltipBackground: isDark ? "#183729" : "#ffffff",
        tooltipText: isDark ? "#ffffff" : "#243b2d"
    };
}


// Apply theme colors to Chart.js defaults and existing charts.
function applyChartTheme() {

    if (typeof Chart === "undefined") {
        return;
    }

    const colors = getChartThemeColors();

    Chart.defaults.color = colors.text;
    Chart.defaults.borderColor = colors.grid;

    Chart.defaults.plugins.legend.labels.color = colors.text;
    Chart.defaults.plugins.title.color = colors.text;

    Chart.defaults.plugins.tooltip.backgroundColor =
        colors.tooltipBackground;

    Chart.defaults.plugins.tooltip.titleColor =
        colors.tooltipText;

    Chart.defaults.plugins.tooltip.bodyColor =
        colors.tooltipText;


    // Update charts that already exist.
    Object.values(Chart.instances).forEach(chart => {

        const isDark =
            document.documentElement.getAttribute("data-theme") === "dark";

        const palette = isDark
            ? [
                "#34d399",
                "#60a5fa",
                "#fbbf24",
                "#c084fc",
                "#fb7185",
                "#22d3ee"
            ]
            : [
                "#16834f",
                "#2563eb",
                "#d97706",
                "#9333ea",
                "#e11d48",
                "#0891b2"
            ];

        chart.data.datasets.forEach((dataset, index) => {

            const color = palette[index % palette.length];
            const chartType = dataset.type || chart.config.type;

            if (chartType === "line") {

                dataset.borderColor = color;
                dataset.backgroundColor = isDark
                    ? "rgba(52, 211, 153, 0.15)"
                    : "rgba(22, 131, 79, 0.12)";

                dataset.pointBackgroundColor = color;
                dataset.pointBorderColor = isDark ? "#14251c" : "#ffffff";
                dataset.pointRadius = 4;
                dataset.borderWidth = 3;

            } else {

                dataset.backgroundColor = color + "CC";
                dataset.borderColor = color;
                dataset.borderWidth = 1.5;
            }
        });


        // Update axis labels and gridlines.
        Object.values(chart.scales).forEach(scale => {

            scale.options.ticks.color = colors.muted;
            scale.options.grid.color = colors.grid;

            if (scale.options.title) {
                scale.options.title.color = colors.text;
            }

        });


        // Update chart title.
        if (chart.options.plugins.title) {
            chart.options.plugins.title.color = colors.text;
        }


        // Update legend.
        if (
            chart.options.plugins.legend &&
            chart.options.plugins.legend.labels
        ) {
            chart.options.plugins.legend.labels.color = colors.text;
        }


        // Update tooltips.
        chart.options.plugins.tooltip.backgroundColor =
            colors.tooltipBackground;

        chart.options.plugins.tooltip.titleColor =
            colors.tooltipText;

        chart.options.plugins.tooltip.bodyColor =
            colors.tooltipText;

        chart.update();
    });

}


// Listen for theme changes from theme.js.
window.addEventListener("platform-theme-change", () => {
    applyChartTheme();
});


let factorOptions = null;

let cropChart = null;
let cropDistributionChart = null;
let stateChart = null;
let factorChart = null;


// ==========================================
// BACKEND CONNECTION
// ==========================================

async function checkBackendConnection() {

    try {

        const response = await fetch(`${API_BASE_URL}/health`);

        if (!response.ok) {
            throw new Error("Backend connection failed.");
        }

        return true;

    } catch (error) {

        console.error("Backend connection error:", error);

        return false;
    }
}


// ==========================================
// AGRICULTURAL OVERVIEW
// ==========================================

async function loadAgriculturalOverview() {

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/overview`
        );

        if (!response.ok) {
            throw new Error("Unable to load overview.");
        }

        const data = await response.json();

        document.getElementById("totalRecords").textContent =
            Number(data.total_records).toLocaleString("en-IN");

        document.getElementById("totalStates").textContent =
            data.total_states;

        document.getElementById("totalDistricts").textContent =
            data.total_districts;

        document.getElementById("totalCrops").textContent =
            data.total_crops;

        document.getElementById("startingYear").textContent =
            data.starting_year;

        document.getElementById("latestYear").textContent =
            data.latest_year;

    } catch (error) {

        console.error("Overview error:", error);
    }
}


// ==========================================
// CROP PERFORMANCE
// ==========================================

async function loadCropPerformance() {

    const status = document.getElementById("cropChartStatus");

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/crop-performance`
        );

        if (!response.ok) {
            throw new Error("Unable to load crop performance.");
        }

        const data = await response.json();

        createCropYieldChart(data.crop_performance);

        if (status) {
            status.textContent =
                "Crop performance loaded successfully.";
        }

    } catch (error) {

        console.error("Crop performance error:", error);

        if (status) {
            status.textContent =
                "Unable to load crop performance.";
        }
    }
}


function createCropYieldChart(crops) {

    const canvas = document.getElementById("cropYieldChart");

    if (!canvas || typeof Chart === "undefined") return;

    if (cropChart) {
        cropChart.destroy();
    }

    cropChart = new Chart(canvas, {

        type: "bar",

        data: {
            labels: crops.map(item => item.Crop),

            datasets: [{
                label: "Average Yield (kg/ha)",
                data: crops.map(item => Number(item.average_yield) || 0),
                backgroundColor: "#16834f",
                borderColor: "#126b40",
                borderWidth: 1,
                borderRadius: 5
            }]
        },

        options: {

            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: "Average Yield (kg/ha)"
                    }
                }
            }
        }
    });
}


// ==========================================
// STATE PERFORMANCE
// ==========================================

async function loadStatePerformance() {

    const status = document.getElementById("stateChartStatus");

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/state-performance`
        );

        if (!response.ok) {
            throw new Error("Unable to load state performance.");
        }

        const data = await response.json();

        createStateYieldChart(data.state_performance);

        if (status) {
            status.textContent =
                "State performance loaded successfully.";
        }

    } catch (error) {

        console.error("State performance error:", error);

        if (status) {
            status.textContent =
                "Unable to load state performance.";
        }
    }
}


function createStateYieldChart(states) {

    const canvas = document.getElementById("stateYieldChart");

    if (!canvas || typeof Chart === "undefined") return;

    if (stateChart) {
        stateChart.destroy();
    }

    stateChart = new Chart(canvas, {

        type: "bar",

        data: {
            labels: states.map(item => item.State),

            datasets: [{
                label: "Average Yield (kg/ha)",
                data: states.map(item => Number(item.average_yield) || 0),
                backgroundColor: "#2563eb",
                borderColor: "#1d4ed8",
                borderWidth: 1,
                borderRadius: 5
            }]
        },

        options: {

            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,

            plugins: {

                legend: {
                    display: false
                },

                tooltip: {
                    callbacks: {
                        afterLabel: function(context) {

                            const item = states[context.dataIndex];

                            return [
                                `Records: ${item.records}`,
                                `Total Crops: ${item.total_crops}`
                            ];
                        }
                    }
                }
            },

            scales: {
                x: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: "Average Yield (kg/ha)"
                    }
                }
            }
        }
    });
}


// ==========================================
// CROP DISTRIBUTION
// ==========================================

async function loadCropDistribution() {

    const canvas = document.getElementById("cropDistributionChart");
    const status = document.getElementById("cropDistributionStatus");

    if (!canvas || typeof Chart === "undefined") return;

    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/crop-performance`
        );

        if (!response.ok) {
            throw new Error(`API Error: ${response.status}`);
        }

        const data = await response.json();
        const crops = data.crop_performance;

        if (!Array.isArray(crops) || crops.length === 0) {

            if (status) {
                status.textContent =
                    "No crop distribution data available.";
            }

            return;
        }

        if (cropDistributionChart) {
            cropDistributionChart.destroy();
        }

        cropDistributionChart = new Chart(canvas, {

            type: "doughnut",

            data: {

                labels: crops.map(item => item.Crop),

                datasets: [{

                    label: "Crop Records",

                    data: crops.map(item => Number(item.records)),

                    backgroundColor: [
                        "#16834f", "#2563eb", "#f59e0b",
                        "#dc2626", "#8b5cf6", "#0891b2",
                        "#db2777", "#65a30d", "#ea580c",
                        "#14b8a6", "#6366f1", "#d946ef",
                        "#84cc16", "#f97316", "#06b6d4",
                        "#a855f7", "#eab308", "#0d9488",
                        "#be123c", "#4f46e5", "#64748b"
                    ],

                    borderWidth: 2,
                    borderColor: "#ffffff"
                }]
            },

            options: {

                responsive: true,
                maintainAspectRatio: false,

                plugins: {

                    legend: {
                        position: "right"
                    },

                    tooltip: {
                        callbacks: {
                            label: function(context) {

                                return `${context.label}: ${Number(context.raw).toLocaleString()} records`;
                            }
                        }
                    }
                }
            }
        });

        if (status) {
            status.textContent =
                "Crop distribution loaded successfully.";
        }

    } catch (error) {

        console.error("Crop distribution error:", error);

        if (status) {
            status.textContent =
                "Unable to load crop distribution.";
        }
    }
}


// ==========================================
// PRODUCTIVITY FACTOR FILTERS
// ==========================================

async function loadFactorOptions() {

    const status = document.getElementById("factorAnalysisStatus");

    const stateSelect = document.getElementById("factorState");
    const districtSelect = document.getElementById("factorDistrict");
    const cropSelect = document.getElementById("factorCrop");
    const seasonSelect = document.getElementById("factorSeason");

    try {

        status.textContent = "Loading regional options...";

        const response = await fetch(
            `${API_BASE_URL}/indian-options`
        );

        if (!response.ok) {
            throw new Error("Unable to load regional options.");
        }

        factorOptions = await response.json();


        // LOAD STATES

        stateSelect.innerHTML =
            '<option value="">Select State</option>';

        factorOptions.states.forEach(state => {

            const option = document.createElement("option");

            option.value = state;
            option.textContent = state;

            stateSelect.appendChild(option);
        });


        // LOAD CROPS

        cropSelect.innerHTML =
            '<option value="">All Crops</option>';

        factorOptions.crops.forEach(crop => {

            const option = document.createElement("option");

            option.value = crop;
            option.textContent = crop;

            cropSelect.appendChild(option);
        });


        // LOAD SEASONS

        seasonSelect.innerHTML =
            '<option value="">All Seasons</option>';

        factorOptions.seasons.forEach(season => {

            const option = document.createElement("option");

            option.value = season;
            option.textContent = season;

            seasonSelect.appendChild(option);
        });


        // RESET DISTRICT

        districtSelect.innerHTML =
            '<option value="">Select a state first</option>';

        districtSelect.disabled = true;

        status.textContent =
            "Select a state to load its districts.";

    } catch (error) {

        console.error("Factor options error:", error);

        status.textContent =
            "Unable to load states and districts. Check the backend.";
    }
}


// ==========================================
// LOAD DISTRICTS BASED ON STATE
// ==========================================

function loadDistrictsForState() {

    const stateSelect = document.getElementById("factorState");
    const districtSelect = document.getElementById("factorDistrict");

    const selectedState = stateSelect.value;

    districtSelect.innerHTML = "";

    if (!selectedState || !factorOptions) {

        districtSelect.disabled = true;

        districtSelect.innerHTML =
            '<option value="">Select a state first</option>';

        return;
    }

    const districts =
        factorOptions.districts[selectedState] || [];

    districtSelect.innerHTML =
        '<option value="">All Districts</option>';

    districts.forEach(district => {

        const option = document.createElement("option");

        option.value = district;
        option.textContent = district;

        districtSelect.appendChild(option);
    });

    districtSelect.disabled = false;

    document.getElementById("factorAnalysisStatus").textContent =
        `${districts.length} districts loaded for ${selectedState}.`;
}


// ==========================================
// PRODUCTIVITY FACTOR ANALYSIS
// ==========================================

async function handleFactorAnalysis() {

    const state = document.getElementById("factorState").value;
    const district = document.getElementById("factorDistrict").value;
    const crop = document.getElementById("factorCrop").value;
    const season = document.getElementById("factorSeason").value;

    const status = document.getElementById("factorAnalysisStatus");
    const summary = document.getElementById("factorAnalysisSummary");


    // VALIDATE STATE

    if (!state) {

        status.textContent =
            "Please select a state first.";

        return;
    }


    status.textContent =
        "Calculating regional permutation importance...";

    summary.textContent =
        "Analyzing historical agricultural records...";


    // BUILD API PARAMETERS

    const params = new URLSearchParams({
        state: state
    });

    if (district) params.append("district", district);
    if (crop) params.append("crop", crop);
    if (season) params.append("season", season);


    try {

        const response = await fetch(
            `${API_BASE_URL}/analytics/productivity-factor-analysis?${params.toString()}`
        );

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.detail || "Productivity factor analysis failed."
            );
        }


        // CREATE FACTOR CHART

        createFactorImpactChart(data.feature_impacts);


        // TOP THREE FACTORS

        const topFactors = [...data.feature_impacts]

            .filter(item => item.permutation_importance > 0)

            .sort(
                (a, b) =>
                    b.permutation_importance -
                    a.permutation_importance
            )

            .slice(0, 3);


        const topFactorsHTML = topFactors.length

            ? topFactors.map((item, index) => `

                <p>
                    <strong>${index + 1}. ${item.feature}</strong>
                    — ${item.permutation_importance} kg/ha
                </p>

            `).join("")

            : "<p>No positive feature importance values found.</p>";


        // DISPLAY SUMMARY

        summary.innerHTML = `

            <h3>Regional Analysis Summary</h3>

            <p>
                <strong>State:</strong>
                ${data.location.state}
            </p>

            <p>
                <strong>District:</strong>
                ${data.location.district}
            </p>

            <p>
                <strong>Crop:</strong>
                ${data.filters.crop}
            </p>

            <p>
                <strong>Season:</strong>
                ${data.filters.season}
            </p>

            <p>
                <strong>Historical Records Matched:</strong>
                ${Number(data.records_matched).toLocaleString("en-IN")}
            </p>

            <p>
                <strong>Records Analyzed:</strong>
                ${Number(data.records_analyzed).toLocaleString("en-IN")}
            </p>

            <p>
                <strong>Analysis Method:</strong>
                ${data.analysis_type}
            </p>

            <p>
                <strong>Model Samples:</strong>
                ${Object.entries(data.model_sample_counts)
                    .map(([model, count]) => `${model}: ${count}`)
                    .join(", ")}
            </p>

            <hr>

            <h3>Top Three Productivity Factors</h3>

            ${topFactorsHTML}

            <hr>

            <p>
                <strong>Interpretation:</strong>
                ${data.interpretation.positive_value}
            </p>

            <p>
                <em>${data.interpretation.warning}</em>
            </p>

        `;

        status.textContent =
            "Regional productivity factor analysis completed successfully.";

    } catch (error) {

        console.error("Factor analysis error:", error);

        status.textContent = error.message;

        summary.textContent =
            "Unable to complete regional factor analysis.";
    }
}


// ==========================================
// FACTOR IMPACT CHART
// ==========================================

function createFactorImpactChart(features) {

    const canvas = document.getElementById("factorImpactChart");

    if (!canvas || typeof Chart === "undefined") return;

    if (factorChart) {
        factorChart.destroy();
    }

    const sortedFeatures = [...features].sort(
        (a, b) =>
            a.permutation_importance -
            b.permutation_importance
    );

    const isDark =
        document.documentElement.getAttribute("data-theme") === "dark";

    const barColor = isDark ? "#34d399" : "#16834f";
    const borderColor = isDark ? "#6ee7b7" : "#126b40";

    factorChart = new Chart(canvas, {

        type: "bar",

        data: {

            labels: sortedFeatures.map(
                item => item.feature
            ),

            datasets: [{

                label: "Permutation Importance (kg/ha)",

                data: sortedFeatures.map(
                    item => item.permutation_importance
                ),

                backgroundColor: barColor,
                borderColor: borderColor,
                borderWidth: 1.5,
                borderRadius: 5,
                barPercentage: 0.7,
                categoryPercentage: 0.8

            }]
        },

        options: {

            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,

            plugins: {

                legend: {
                    display: false
                },

                tooltip: {

                    callbacks: {

                        label: function(context) {

                            const item =
                                sortedFeatures[context.dataIndex];

                            return [
                                `Importance: ${item.permutation_importance} kg/ha`,
                                `Variation: ${item.importance_std} kg/ha`
                            ];
                        }
                    }
                }
            },

            scales: {

                x: {

                    ticks: {
                        color: isDark ? "#e6f1e9" : "#304b39"
                    },

                    grid: {
                        color: isDark
                            ? "rgba(220,240,225,0.18)"
                            : "rgba(40,75,50,0.15)"
                    },

                    title: {
                        display: true,
                        text: "Increase in MAE after feature shuffling (kg/ha)",
                        color: isDark ? "#e6f1e9" : "#304b39"
                    }
                },

                y: {

                    ticks: {
                        color: isDark ? "#e6f1e9" : "#304b39"
                    },

                    grid: {
                        color: isDark
                            ? "rgba(220,240,225,0.12)"
                            : "rgba(40,75,50,0.10)"
                    },

                    title: {
                        display: true,
                        text: "Agricultural Input Features",
                        color: isDark ? "#e6f1e9" : "#304b39"
                    }
                }
            }
        }
    });
}


// ==========================================
// FUTURE YIELD FORECASTING
// ==========================================

let forecastOptions = null;


async function loadForecastingData() {

    const status = document.getElementById("forecastStatus");

    try {

        const [filtersResponse, summaryResponse] = await Promise.all([

            fetch(`${API_BASE_URL}/forecasting/filters`),

            fetch(`${API_BASE_URL}/forecasting/summary`)

        ]);

        if (!filtersResponse.ok || !summaryResponse.ok) {
            throw new Error("Unable to load forecasting data.");
        }

        forecastOptions = await filtersResponse.json();

        const summary = await summaryResponse.json();


        document.getElementById("forecastTotalRecords").textContent =
            Number(summary.total_records).toLocaleString("en-IN");

        document.getElementById("forecastCombinations").textContent =
            Number(summary.total_combinations).toLocaleString("en-IN");

        document.getElementById("forecastPeriod").textContent =
            `${summary.start_year}–${summary.end_year}`;

        document.getElementById("forecastAverage").textContent =
            `${Number(summary.average_predicted_yield).toLocaleString("en-IN")} kg/ha`;


        // POPULATE DROPDOWNS

        populateForecastSelect("forecastState", forecastOptions.states);

        populateForecastSelect("forecastDistrict", forecastOptions.districts);

        populateForecastSelect("forecastCrop", forecastOptions.crops);

        populateForecastSelect("forecastSeason", forecastOptions.seasons);


        document.getElementById("forecastDistrict").disabled = true;

        document.getElementById("forecastCrop").disabled = true;

        document.getElementById("forecastSeason").disabled = true;


        status.textContent =
            "Forecasting data loaded. Select your filters.";

    } catch (error) {

        console.error("Forecast loading error:", error);

        status.textContent = error.message;
    }
}


// ==========================================
// POPULATE FORECAST DROPDOWNS
// ==========================================

function populateForecastSelect(id, values) {

    const select = document.getElementById(id);

    select.innerHTML = '<option value="">Select</option>';

    values.forEach(value => {

        const option = document.createElement("option");

        option.value = value;
        option.textContent = value;

        select.appendChild(option);
    });
}


// ==========================================
// DEPENDENT FORECAST DROPDOWNS
// ==========================================

function setupForecastFilters() {

    const state = document.getElementById("forecastState");

    const district = document.getElementById("forecastDistrict");

    const crop = document.getElementById("forecastCrop");

    const season = document.getElementById("forecastSeason");

    const combinations = forecastOptions.combinations;


    function updateSelect(select, values, placeholder) {

        select.innerHTML = `<option value="">${placeholder}</option>`;

        [...new Set(values)].sort().forEach(value => {

            const option = document.createElement("option");

            option.value = value;
            option.textContent = value;

            select.appendChild(option);
        });

        select.disabled = values.length === 0;
    }


    // STATE CHANGE

    state.addEventListener("change", () => {

        const rows = combinations.filter(
            item => item.State === state.value
        );

        updateSelect(
            district,
            rows.map(item => item.District),
            "Select District"
        );

        updateSelect(crop, [], "Select Crop");

        updateSelect(season, [], "Select Season");
    });


    // DISTRICT CHANGE

    district.addEventListener("change", () => {

        const rows = combinations.filter(
            item =>
                item.State === state.value &&
                item.District === district.value
        );

        updateSelect(
            crop,
            rows.map(item => item.Crop),
            "Select Crop"
        );

        updateSelect(season, [], "Select Season");
    });


    // CROP CHANGE

    crop.addEventListener("change", () => {

        const rows = combinations.filter(
            item =>
                item.State === state.value &&
                item.District === district.value &&
                item.Crop === crop.value
        );

        updateSelect(
            season,
            rows.map(item => item.Season),
            "Select Season"
        );
    });
}


// ==========================================
// GENERATE FORECAST
// ==========================================


async function generateYieldForecast() {

    const state = document.getElementById("forecastState").value;

    const district = document.getElementById("forecastDistrict").value;

    const crop = document.getElementById("forecastCrop").value;

    const season = document.getElementById("forecastSeason").value;

    const status = document.getElementById("forecastStatus");


    if (!state || !district || !crop || !season) {

        status.textContent =
            "Please select all four filters.";

        return;
    }


    status.textContent =
        "Generating agricultural yield forecast...";


    try {

        const params = new URLSearchParams({
            state,
            district,
            crop,
            season
        });

        const response = await fetch(
            `${API_BASE_URL}/forecasting/yield?${params.toString()}`
        );

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.detail || "Forecast generation failed."
            );
        }


        // SAVE FORECAST TO ECONOMIST HISTORY

        saveForecastToHistory({
            state,
            district,
            crop,
            season,
            forecasts: data.forecasts,
            unit: data.unit || "kg/ha"
        });


        // DISPLAY ALL FORECAST YEARS IN TABLE

        displayForecastResults(data);


        status.textContent =
            `Forecast generated successfully for ${state}, ${district}.`;

    } catch (error) {

        console.error("Forecast error:", error);

        status.textContent = error.message;

        document.getElementById("forecastTableBody").innerHTML =
            `<tr><td colspan="2">Unable to load forecast.</td></tr>`;
    }
}


// ==========================================
// DISPLAY ALL FORECAST RESULTS IN TABLE
// NO LINE CHART
// ==========================================

function displayForecastResults(data) {

    const forecasts = data.forecasts;

    const tableBody = document.getElementById("forecastTableBody");

    if (!Array.isArray(forecasts) || forecasts.length === 0) {

        document.getElementById("forecastStatus").textContent =
            "No forecast records available.";

        tableBody.innerHTML =
            '<tr><td colspan="2">No forecast data available.</td></tr>';

        return;
    }


    // DISPLAY EVERY FORECAST YEAR

    tableBody.innerHTML = forecasts.map(item => `

        <tr>

            <td>${item.Year}</td>

            <td>
                ${Number(item.Predicted_Yield).toLocaleString("en-IN", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                })}
            </td>

        </tr>

    `).join("");


    console.log(
        "Forecast years:",
        forecasts[0].Year,
        "to",
        forecasts[forecasts.length - 1].Year
    );

    console.log(
        "Total forecast records:",
        forecasts.length
    );
}


// ==========================================
// MACHINE LEARNING MODEL PERFORMANCE
// ==========================================

async function loadModelPerformance() {

    const container = document.getElementById("performance-content");

    try {

        container.innerHTML =
            "Loading model performance metrics...";

        const response = await fetch(
            `${API_BASE_URL}/model-performance`
        );

        if (!response.ok) {
            throw new Error("Unable to load model performance.");
        }

        const data = await response.json();

        const validation = data.validation_metrics;

        const overall = data.test_metrics.overall;

        const sugarcane = data.test_metrics.sugarcane;

        const otherCrops = data.test_metrics.other_crops;


        const format = value =>
            Number(value).toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 4
            });


        container.innerHTML = `

            <h3>${data.model_name}</h3>

            <p>
                Models: ${data.models.join(" | ")}
            </p>

            <p>
                Target: ${data.target} (${data.unit})
            </p>


            <h3>Validation Performance</h3>

            <div class="overview-grid">

                <div class="overview-card">
                    <h3>MAE</h3>
                    <p>${format(validation.MAE)} ${data.unit}</p>
                </div>

                <div class="overview-card">
                    <h3>RMSE</h3>
                    <p>${format(validation.RMSE)} ${data.unit}</p>
                </div>

                <div class="overview-card">
                    <h3>R² Score</h3>
                    <p>${format(validation.R2)}</p>
                </div>

            </div>


            <h3>Overall Test Performance</h3>

            <div class="overview-grid">

                <div class="overview-card">
                    <h3>MAE</h3>
                    <p>${format(overall.MAE)} ${data.unit}</p>
                </div>

                <div class="overview-card">
                    <h3>RMSE</h3>
                    <p>${format(overall.RMSE)} ${data.unit}</p>
                </div>

                <div class="overview-card">
                    <h3>R² Score</h3>
                    <p>${format(overall.R2)}</p>
                </div>

                <div class="overview-card">
                    <h3>Test Records</h3>
                    <p>${Number(overall.Records).toLocaleString("en-IN")}</p>
                </div>

            </div>


            <h3>Crop-wise Test Performance</h3>

            <div style="overflow-x:auto;">

                <table>

                    <thead>
                        <tr>
                            <th>Metric</th>
                            <th>Sugarcane</th>
                            <th>Other Crops</th>
                        </tr>
                    </thead>

                    <tbody>

                        <tr>
                            <td>MAE (${data.unit})</td>
                            <td>${format(sugarcane.MAE)}</td>
                            <td>${format(otherCrops.MAE)}</td>
                        </tr>

                        <tr>
                            <td>RMSE (${data.unit})</td>
                            <td>${format(sugarcane.RMSE)}</td>
                            <td>${format(otherCrops.RMSE)}</td>
                        </tr>

                        <tr>
                            <td>R² Score</td>
                            <td>${format(sugarcane.R2)}</td>
                            <td>${format(otherCrops.R2)}</td>
                        </tr>

                        <tr>
                            <td>Test Records</td>
                            <td>${Number(sugarcane.Records).toLocaleString("en-IN")}</td>
                            <td>${Number(otherCrops.Records).toLocaleString("en-IN")}</td>
                        </tr>

                    </tbody>

                </table>

            </div>


            <p>
                <strong>Features used:</strong>
                ${data.features.join(", ")}
            </p>

            <p>
                Validation and test metrics are reported separately.
                Test metrics represent performance on unseen test records.
            </p>

        `;

    } catch (error) {

        console.error("Model performance error:", error);

        container.textContent =
            "Unable to load model performance metrics: " + error.message;
    }
}


// ==========================================
// ECONOMIST PREDICTION HISTORY
// ==========================================

const HISTORY_STORAGE_KEY = "economistPredictionHistory";


function saveForecastToHistory(record) {
    const history = JSON.parse(
        localStorage.getItem(HISTORY_STORAGE_KEY) || "[]"
    );

    const newRecord = {
        id: Date.now().toString(),
        date: new Date().toISOString(),
        state: record.state,
        district: record.district,
        crop: record.crop,
        season: record.season,
        unit: record.unit || "kg/ha",
        forecasts: record.forecasts
    };

    history.unshift(newRecord);

    localStorage.setItem(
        HISTORY_STORAGE_KEY,
        JSON.stringify(history)
    );
}


function initializePredictionHistory() {
    const tableBody = document.getElementById("historyTableBody");

    if (!tableBody) return;

    renderPredictionHistory();

    document.getElementById("historySearch")
        ?.addEventListener("input", renderPredictionHistory);

    document.getElementById("historyCropFilter")
        ?.addEventListener("change", renderPredictionHistory);

    document.getElementById("historyStateFilter")
        ?.addEventListener("change", renderPredictionHistory);

    document.getElementById("clearHistoryBtn")
        ?.addEventListener("click", clearPredictionHistory);

    tableBody.addEventListener("click", function (event) {
        const button = event.target.closest("[data-history-action]");

        if (!button) return;

        const id = button.dataset.id;

        if (button.dataset.historyAction === "view") {
            viewHistoryDetails(id);
        }

        if (button.dataset.historyAction === "delete") {
            deleteHistoryRecord(id);
        }
    });
}


function renderPredictionHistory() {
    const tableBody = document.getElementById("historyTableBody");

    if (!tableBody) return;

    const history = JSON.parse(
        localStorage.getItem(HISTORY_STORAGE_KEY) || "[]"
    );

    const search = (
        document.getElementById("historySearch")?.value || ""
    ).toLowerCase();

    const cropFilter =
        document.getElementById("historyCropFilter")?.value || "";

    const stateFilter =
        document.getElementById("historyStateFilter")?.value || "";

    const filteredHistory = history.filter(record => {
        const matchesSearch = [
            record.state,
            record.district,
            record.crop,
            record.season
        ].some(value =>
            String(value || "").toLowerCase().includes(search)
        );

        return matchesSearch &&
            (!cropFilter || record.crop === cropFilter) &&
            (!stateFilter || record.state === stateFilter);
    });

    updateHistoryOverview(history);
    const historyStatus = document.getElementById("historyStatus");

if (historyStatus) {
    historyStatus.textContent = history.length
        ? `${history.length} prediction(s) saved successfully.`
        : "No prediction history available.";
}

    populateHistoryFilters(history);

    if (filteredHistory.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="7">No matching predictions found.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = filteredHistory.map(record => `
        <tr>
            <td>${new Date(record.date).toLocaleString("en-IN")}</td>
            <td>${record.state}</td>
            <td>${record.district}</td>
            <td>${record.crop}</td>
            <td>${record.season}</td>
            <td>${record.forecasts.length}</td>
            <td>
                <button
    class="history-action-btn history-view-btn"
    data-history-action="view"
    data-id="${record.id}">
    View
</button>

<button
    class="history-action-btn history-delete-row-btn"
    data-history-action="delete"
    data-id="${record.id}">
    Delete
</button>
            </td>
        </tr>
    `).join("");
}


function updateHistoryOverview(history) {
    document.getElementById("historyTotalPredictions").textContent =
        history.length;

    document.getElementById("historyTotalStates").textContent =
        new Set(history.map(item => item.state)).size;

    document.getElementById("historyTotalCrops").textContent =
        new Set(history.map(item => item.crop)).size;

    document.getElementById("historyLatestDate").textContent =
        history.length
            ? new Date(history[0].date).toLocaleDateString("en-IN")
            : "--";
}


function populateHistoryFilters(history) {
    const cropSelect = document.getElementById("historyCropFilter");
    const stateSelect = document.getElementById("historyStateFilter");

    if (!cropSelect || !stateSelect) return;

    const selectedCrop = cropSelect.value;
    const selectedState = stateSelect.value;

    const crops = [...new Set(history.map(item => item.crop))].sort();
    const states = [...new Set(history.map(item => item.state))].sort();

    cropSelect.innerHTML =
        '<option value="">All Crops</option>' +
        crops.map(crop =>
            `<option value="${crop}">${crop}</option>`
        ).join("");

    stateSelect.innerHTML =
        '<option value="">All States</option>' +
        states.map(state =>
            `<option value="${state}">${state}</option>`
        ).join("");

    cropSelect.value = selectedCrop;
    stateSelect.value = selectedState;
}


function viewHistoryDetails(id) {
    const history = JSON.parse(
        localStorage.getItem(HISTORY_STORAGE_KEY) || "[]"
    );

    const record = history.find(item => item.id === id);

    if (!record) return;

    document.getElementById("historyDetailsSection").style.display = "block";

    document.getElementById("historyDetails").innerHTML = `
        <p><strong>State:</strong> ${record.state}</p>
        <p><strong>District:</strong> ${record.district}</p>
        <p><strong>Crop:</strong> ${record.crop}</p>
        <p><strong>Season:</strong> ${record.season}</p>
        <p><strong>Prediction Date:</strong>
            ${new Date(record.date).toLocaleString("en-IN")}
        </p>
        <p><strong>Unit:</strong> ${record.unit}</p>
    `;

    document.getElementById("historyForecastTableBody").innerHTML =
        record.forecasts.map(item => `
            <tr>
                <td>${item.Year}</td>
                <td>${Number(item.Predicted_Yield).toLocaleString("en-IN", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                })}</td>
            </tr>
        `).join("");

    document.getElementById("historyDetailsSection")
        .scrollIntoView({ behavior: "smooth" });
}


function deleteHistoryRecord(id) {
    const confirmed = confirm("Delete this prediction record?");

    if (!confirmed) return;

    const history = JSON.parse(
        localStorage.getItem(HISTORY_STORAGE_KEY) || "[]"
    );

    const updatedHistory = history.filter(item => item.id !== id);

    localStorage.setItem(
        HISTORY_STORAGE_KEY,
        JSON.stringify(updatedHistory)
    );

    renderPredictionHistory();
    document.getElementById("historyDetailsSection").style.display = "none";
}


function clearPredictionHistory() {
    const confirmed = confirm(
        "Are you sure you want to delete all prediction history?"
    );

    if (!confirmed) return;

    localStorage.removeItem(HISTORY_STORAGE_KEY);

    document.getElementById("historyDetailsSection").style.display = "none";

    renderPredictionHistory();
}

// ==========================================
// PAGE-WISE ECONOMIST INITIALIZATION
// ==========================================

document.addEventListener("DOMContentLoaded", async function () {

    // APPLY CHART THEME

    applyChartTheme();


    // IDENTIFY CURRENT PAGE

    const hasDashboard =
        document.getElementById("totalRecords") !== null;

    const hasAnalytics =
        document.getElementById("cropYieldChart") !== null;

    const hasFactors =
        document.getElementById("factorState") !== null;

    const hasPerformance =
        document.getElementById("performance-content") !== null;

    const hasForecasting =
        document.getElementById("generateForecastBtn") !== null;

    const hasHistory =
        document.getElementById("historyTableBody") !== null;


    // ======================================
    // PREDICTION HISTORY PAGE
    // LOCAL STORAGE - NO BACKEND REQUIRED
    // ======================================

    if (hasHistory) {
        initializePredictionHistory();
    }


    // CHECK WHETHER THIS PAGE NEEDS THE BACKEND

    const needsBackend =
        hasDashboard ||
        hasAnalytics ||
        hasFactors ||
        hasPerformance ||
        hasForecasting;

    if (!needsBackend) {
        return;
    }


    const backendConnected = await checkBackendConnection();

    if (!backendConnected) {

        console.error(
            "Start the FastAPI backend before using the Economist portal."
        );

        const statusElements = [
            "cropChartStatus",
            "stateChartStatus",
            "factorAnalysisStatus",
            "forecastStatus",
            "performance-content"
        ];

        statusElements.forEach(id => {

            const element = document.getElementById(id);

            if (element) {

                element.textContent =
                    "Backend connection failed. Please start the backend.";
            }
        });

        return;
    }


    // ======================================
    // DASHBOARD PAGE
    // ======================================

    if (hasDashboard) {
        loadAgriculturalOverview();
    }


    // ======================================
    // ANALYTICS PAGE
    // ======================================

    if (hasAnalytics) {

        loadCropPerformance();

        loadStatePerformance();
    }


    // ======================================
    // FACTOR ANALYSIS PAGE
    // ======================================

    if (hasFactors) {

        loadFactorOptions();

        document.getElementById("factorState").addEventListener(
            "change",
            loadDistrictsForState
        );

        document.getElementById("analyzeFactorsBtn").addEventListener(
            "click",
            handleFactorAnalysis
        );
    }


    // ======================================
    // MODEL PERFORMANCE PAGE
    // ======================================

    if (hasPerformance) {
        loadModelPerformance();
    }


    // ======================================
    // FUTURE FORECASTING PAGE
    // ======================================

    if (hasForecasting) {

        loadForecastingData().then(() => {

            if (
                forecastOptions &&
                forecastOptions.combinations
            ) {
                setupForecastFilters();
            }

        });

        document.getElementById("generateForecastBtn").addEventListener(
            "click",
            generateYieldForecast
        );
    }


    // ======================================
    // CROP DISTRIBUTION
    // ======================================

    if (document.getElementById("cropDistributionChart")) {

        loadCropDistribution();
    }

});
