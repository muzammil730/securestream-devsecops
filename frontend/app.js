let accessToken = null;

const authPanel = document.getElementById("auth-panel");
const dashboard = document.getElementById("dashboard");
const logout = document.getElementById("logout");
const message = document.getElementById("message");
const form = document.getElementById("auth-form");

async function api(path, method = "GET", data = null) {
    const headers = {"Content-Type": "application/json"};

    if (accessToken) {
        headers.Authorization = `Bearer ${accessToken}`;
    }

    const options = {method, headers};

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(`/api${path}`, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof result.detail === "string"
                ? result.detail
                : "Invalid request. Check your details."
        );
    }

    return result;
}

async function loadProfile() {
    const user = await api("/me");

    document.getElementById("user-email").textContent = user.email;
    document.getElementById("available-credits").textContent =
        user.available_credits;
    document.getElementById("reserved-credits").textContent =
        user.reserved_credits;
    document.getElementById("user-role").textContent = user.role;

    authPanel.hidden = true;
    dashboard.hidden = false;
    logout.hidden = false;
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const action = event.submitter?.value || "login";
    const data = {
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
    };

    const buttons = form.querySelectorAll("button");
    buttons.forEach(button => button.disabled = true);
    message.textContent = "Please wait...";

    try {
        if (action === "register") {
            await api("/register", "POST", data);
            message.textContent = "Account created. Please sign in.";
        } else {
            const result = await api("/login", "POST", data);
            accessToken = result.access_token;
            await loadProfile();
            message.textContent = "";
        }

        document.getElementById("password").value = "";

    } catch (error) {
        message.textContent = error.message;
    } finally {
        buttons.forEach(button => button.disabled = false);
    }
});

logout.addEventListener("click", () => {
    accessToken = null;
    dashboard.hidden = true;
    authPanel.hidden = false;
    logout.hidden = true;
    message.textContent = "Signed out.";
});


// Background generation workspace
const generationWorkspace = document.getElementById("generation-panel");

generationWorkspace.innerHTML = `
    <h2>Video generation</h2>
    <p>Create a simulated product video generation job.</p>

    <form id="generate-form">
        <label for="product-name">Product name</label>
        <input id="product-name" maxlength="200"
               placeholder="Wireless headphones" required>

        <label for="product-description">Product description</label>
        <textarea id="product-description" maxlength="4000"
                  placeholder="Describe your product and advertisement..."
                  required></textarea>

        <button type="submit" id="generate-button">
            Generate video
        </button>
    </form>

    <p id="generation-message" role="status"></p>

    <h2>Your generation history</h2>
    <div id="generation-jobs"></div>
`;

let generationSession = null;
let generationBusy = false;
let generationRefreshing = false;
let pendingGeneration = null;

const generationMessage = document.getElementById("generation-message");
const generateButton = document.getElementById("generate-button");
const generationJobs = document.getElementById("generation-jobs");

function generationKey() {
    return Array.from(
        crypto.getRandomValues(new Uint8Array(16)),
        value => value.toString(16).padStart(2, "0")
    ).join("");
}

async function generationApi(path, token, method = "GET", data = null, key = null) {
    const headers = {
        Authorization: `Bearer ${token}`
    };

    if (data !== null) {
        headers["Content-Type"] = "application/json";
    }

    if (key) {
        headers["Idempotency-Key"] = key;
    }

    const response = await fetch(`/api${path}`, {
        method,
        headers,
        cache: "no-store",
        body: data !== null ? JSON.stringify(data) : undefined
    });

    if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw new Error(
            typeof result.detail === "string"
                ? result.detail
                : `Request failed (${response.status})`
        );
    }

    return response.json();
}

async function refreshGenerationWorkspace() {
    if (generationSession !== accessToken) {
        generationSession = accessToken;
        pendingGeneration = null;
        generationJobs.replaceChildren();
        generationMessage.textContent = "";
        document.getElementById("generate-form").reset();
    }

    if (!accessToken || generationRefreshing) return;

    generationRefreshing = true;
    const token = accessToken;

    try {
        const [jobs, account] = await Promise.all([
            generationApi("/jobs", token),
            generationApi("/me", token)
        ]);

        if (token !== accessToken) return;

        document.getElementById("available-credits").textContent =
            account.available_credits;

        document.getElementById("reserved-credits").textContent =
            account.reserved_credits;

        renderGenerationJobs(jobs);

    } catch (error) {
        if (token === accessToken) {
            generationMessage.textContent = error.message;
        }
    } finally {
        generationRefreshing = false;
    }
}

function addJobText(parent, tag, value, className = "") {
    const element = document.createElement(tag);
    element.textContent = value;
    element.className = className;
    parent.appendChild(element);
    return element;
}

function renderGenerationJobs(jobs) {
    generationJobs.replaceChildren();

    if (!jobs.length) {
        addJobText(generationJobs, "p", "No generation jobs yet.");
        return;
    }

    for (const job of jobs) {
        const card = document.createElement("article");
        card.className = "generation-job";
        card.dataset.jobId = job.job_id;
        card.dataset.status = job.status;

        addJobText(card, "h3", job.product_name);

        addJobText(
            card, "span",
            job.status.toUpperCase(),
            `job-status status-${job.status}`
        );

        addJobText(card, "p", job.description);
        addJobText(card, "small", `Job ID: ${job.job_id}`);
        addJobText(card, "p", `Attempts: ${job.attempts} | Cost: ${job.cost} credit`);

        if (job.status === "succeeded") {
            const button = addJobText(
                card, "button", "Download simulated output"
            );

            button.type = "button";
            button.onclick = () => downloadGeneration(job.job_id);
        }

        if (job.status === "failed") {
            addJobText(
                card, "p",
                job.error_message || "Generation failed."
            );

            const alreadyRetried = jobs.some(
                other => other.retry_of === job.job_id
            );

            if (!alreadyRetried) {
                const retry = addJobText(card, "button", "Retry generation");
                retry.type = "button";

                retry.onclick = () => submitGeneration({
                    product_name: job.product_name,
                    description: job.description,
                    retry_of: job.job_id
                });
            }
        }

        generationJobs.appendChild(card);
    }
}

async function submitGeneration(payload) {
    if (generationBusy || !accessToken) return;

    generationBusy = true;
    generateButton.disabled = true;

    const token = accessToken;
    const serialized = JSON.stringify(payload);

    if (
        !pendingGeneration
        || pendingGeneration.payload !== serialized
        || pendingGeneration.token !== token
    ) {
        pendingGeneration = {
            payload: serialized,
            token: token,
            key: generationKey()
        };
    }

    generationMessage.textContent = "Submitting generation job...";

    try {
        const job = await generationApi(
            "/generate",
            token,
            "POST",
            payload,
            pendingGeneration.key
        );

        if (accessToken !== token) return;

        pendingGeneration = null;

        generationMessage.textContent =
            `Job accepted: ${job.job_id}`;

        document.getElementById("generate-form").reset();

        await refreshGenerationWorkspace();

    } catch (error) {
        if (accessToken === token) {
            generationMessage.textContent = error.message;
        }
    } finally {
        generationBusy = false;
        generateButton.disabled = false;
    }
}

async function downloadGeneration(jobId) {
    const token = accessToken;
    if (!token) return;

    try {
        const response = await fetch(
            `/api/jobs/${encodeURIComponent(jobId)}/output`,
            {
                headers: { Authorization: `Bearer ${token}` },
                cache: "no-store"
            }
        );

        if (!response.ok) {
            throw new Error("Output download failed");
        }

        const blob = await response.blob();
        if (token !== accessToken) return;

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download = `securestream-${jobId}.json`;
        link.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);

    } catch (error) {
        generationMessage.textContent = error.message;
    }
}

document.getElementById("generate-form").addEventListener(
    "submit",
    event => {
        event.preventDefault();

        submitGeneration({
            product_name: document.getElementById("product-name").value.trim(),
            description: document.getElementById("product-description").value.trim()
        });
    }
);

setInterval(refreshGenerationWorkspace, 3000);
