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
