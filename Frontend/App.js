
let language = "en";

// Navigation
function showView(name) {
    document.querySelectorAll(".view").forEach(section => {
        section.classList.add("hidden");
    });

    document.getElementById(name).classList.remove("hidden");
}

document.querySelectorAll("[data-view]").forEach(button => {
    button.addEventListener("click", () => {
        showView(button.dataset.view);
    });
});

// Module descriptions
const modules = {
    government: "Government schemes and eligibility guidance.",
    agriculture: "Crop cultivation and farming assistance.",
    education: "Scholarships and educational opportunities.",
    healthcare: "General healthcare information.",
    employment: "Jobs, careers and resume assistance."
};

document.querySelectorAll("[data-module]").forEach(button => {
    button.addEventListener("click", () => {
        const module = button.dataset.module;

        showView("module-view");

        document.getElementById("module-title").textContent =
            module.toUpperCase();

        document.getElementById("module-desc").textContent =
            modules[module];

        document.getElementById("module").value = module;

        document.getElementById("ask-module").onclick = () => {
            showView("chat");
        };
    });
});

// Language selection
document.getElementById("language").addEventListener("change", event => {
    language = event.target.value;
    document.documentElement.lang = language;
});

// Display messages
function addMessage(message, type) {
    const p = document.createElement("p");

    p.textContent = message;
    p.className = type;

    document.getElementById("messages").appendChild(p);
}

// AI Chat
async function sendMessage(message) {
    if (!message.trim()) return;

    addMessage(message, "user");

    document.getElementById("question").value = "";

    const waiting = document.createElement("p");
    waiting.textContent = "Preparing answer...";

    document.getElementById("messages").appendChild(waiting);

    try {
        const response = await fetch("/api/chat", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message,
                language: language,
                module: document.getElementById("module").value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Request failed");
        }

        waiting.textContent = data.answer;

    } catch (error) {
        waiting.textContent =
            "Unable to connect. Please try again.";
    }
}

document.getElementById("chat-form")
.addEventListener("submit", event => {
    event.preventDefault();

    const message =
        document.getElementById("question").value;

    sendMessage(message);
});

// Voice Assistant
document.getElementById("voice").onclick = () => {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        document.getElementById("voice-status").textContent =
            "Voice recognition is not supported.";
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang =
        language === "ta" ? "ta-IN" : "en-IN";

    document.getElementById("voice-status").textContent =
        "Listening...";

    recognition.onresult = event => {

        const speech =
            event.results[0][0].transcript;

        document.getElementById("question").value = speech;

        document.getElementById("voice-status").textContent =
            "Voice captured. Press Send.";
    };

    recognition.onerror = () => {
        document.getElementById("voice-status").textContent =
            "Microphone error. Check permissions.";
    };

    recognition.start();
};

// Document Upload
document.getElementById("doc-form")
.addEventListener("submit", async event => {

    event.preventDefault();

    const file =
        document.getElementById("doc-file").files[0];

    if (!file) return;

    const formData = new FormData();

    formData.append("file", file);

    const output =
        document.getElementById("doc-result");

    output.textContent = "Reading document...";

    try {
        const response = await fetch("/api/document", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail);
        }

        output.textContent =
            "File: " + data.filename +
            "\n\n" + data.text;

    } catch (error) {
        output.textContent = error.message;
    }
});

// Nearby Services
document.getElementById("map-form")
.addEventListener("submit", event => {

    event.preventDefault();

    const place =
        document.getElementById("place").value;

    const service =
        document.getElementById("service").value;

    const query = encodeURIComponent(
        service + " near " + place
    );

    window.open(
        "https://www.openstreetmap.org/search?query=" + query,
        "_blank",
        "noopener"
    );
});

// Start application
showView("home");
