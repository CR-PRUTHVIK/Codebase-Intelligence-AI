// ==========================================
// CODEBASE INTELLIGENCE — Frontend Script
// ==========================================


// ==========================================
// 1. DOM ELEMENTS
// ==========================================

const chatMessages   = document.getElementById("chat-messages");
const userInput      = document.getElementById("user-input");
const sendButton     = document.getElementById("send-btn");
const newChatButton  = document.getElementById("new-chat-btn");

const githubUrlInput    = document.getElementById("github-url");
const connectRepoButton = document.getElementById("connect-repo-btn");
const connectionStatus  = document.getElementById("connection-status");
const repositorySelect  = document.getElementById("repository-select");

const sidebar         = document.getElementById("sidebar");
const sidebarToggle   = document.getElementById("sidebar-toggle");
const breadcrumbProject = document.getElementById("breadcrumb-project");


// ==========================================
// 2. CONFIGURE MARKED.JS (Markdown)
// ==========================================

if (typeof marked !== "undefined") {
    marked.setOptions({
        highlight: function (code, lang) {
            if (typeof hljs !== "undefined" && lang && hljs.getLanguage(lang)) {
                return hljs.highlight(code, { language: lang }).value;
            }
            return typeof hljs !== "undefined"
                ? hljs.highlightAuto(code).value
                : code;
        },
        breaks: true,
        gfm: true,
    });
}


// ==========================================
// 3. REPOSITORY MANAGEMENT
// ==========================================

const STORAGE_KEY = "codebase_ai_repositories";

let repositories = [];


function saveRepositories() {
    localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(repositories)
    );
}


function loadRepositories() {
    try {
        const saved = JSON.parse(
            localStorage.getItem(STORAGE_KEY) || "[]"
        );
        if (Array.isArray(saved)) {
            repositories = saved;
        }
    } catch (err) {
        console.error("Unable to load repositories:", err);
        repositories = [];
    }

    // Default "requests" repo
    if (!repositories.some(r => r.id === "requests")) {
        repositories.unshift({
            id: "requests",
            name: "Requests Repository",
        });
    }

    renderRepositories();
}


function renderRepositories() {
    const prev = repositorySelect.value;

    repositorySelect.innerHTML = "";

    repositories.forEach(repo => {
        const opt = document.createElement("option");
        opt.value = repo.id;
        opt.textContent = repo.name;
        repositorySelect.appendChild(opt);
    });

    const exists = repositories.some(r => r.id === prev);

    if (exists) {
        repositorySelect.value = prev;
    } else if (repositories.length > 0) {
        repositorySelect.value = repositories[0].id;
    }

    updateBreadcrumb();
}


function addRepository(id, name) {
    if (!repositories.find(r => r.id === id)) {
        repositories.push({ id, name });
    }

    saveRepositories();
    renderRepositories();
    repositorySelect.value = id;
    updateBreadcrumb();
}


function updateBreadcrumb() {
    if (breadcrumbProject) {
        breadcrumbProject.textContent =
            repositorySelect.value || "none";
    }
}


// ==========================================
// 4. CONNECT GITHUB REPOSITORY
// ==========================================

async function connectRepository() {
    const githubUrl = githubUrlInput.value.trim();

    if (!githubUrl) {
        connectionStatus.textContent =
            "Please enter a GitHub repository URL.";
        connectionStatus.className =
            "connection-status error-status";
        return;
    }

    // UI feedback
    connectRepoButton.disabled = true;
    connectRepoButton.classList.add("loading");

    connectionStatus.textContent =
        "Cloning repository and generating embeddings. This may take a moment…";
    connectionStatus.className =
        "connection-status loading-status";

    try {
        const response = await fetch("/api/repository/connect", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ github_url: githubUrl }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Repository connection failed."
            );
        }

        // Register the new repo
        addRepository(data.repository_id, data.repository_id);

        connectionStatus.textContent =
            `Indexed successfully — ${data.total_files} files, ${data.total_chunks} chunks.`;
        connectionStatus.className =
            "connection-status success-status";

        githubUrlInput.value = "";

        addMessage(
            `**Repository connected!**\n\n` +
            `| Metric | Value |\n` +
            `|--------|-------|\n` +
            `| Repository | \`${data.repository_id}\` |\n` +
            `| Files indexed | ${data.total_files} |\n` +
            `| Code chunks | ${data.total_chunks} |\n` +
            `| Embeddings stored | ${data.total_embeddings} |`,
            "assistant"
        );

    } catch (error) {
        connectionStatus.textContent = "Error: " + error.message;
        connectionStatus.className =
            "connection-status error-status";
    } finally {
        connectRepoButton.disabled = false;
        connectRepoButton.classList.remove("loading");
    }
}


// ==========================================
// 5. ADD A CHAT MESSAGE
// ==========================================

function addMessage(text, sender) {
    // Remove welcome screen if still present
    const welcome = chatMessages.querySelector(".welcome-screen");
    if (welcome) welcome.remove();

    const msgDiv = document.createElement("div");
    msgDiv.classList.add("message", sender);

    // Header (avatar + label)
    const header = document.createElement("div");
    header.className = "message-header";

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";

    if (sender === "user") {
        avatar.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';
    } else {
        avatar.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/></svg>';
    }

    const label = document.createElement("span");
    label.className = "message-label";
    label.textContent = sender === "user" ? "You" : "AI Assistant";

    header.appendChild(avatar);
    header.appendChild(label);

    // Content
    const content = document.createElement("div");
    content.className = "message-content";

    if (sender === "assistant" && typeof marked !== "undefined") {
        content.innerHTML = marked.parse(text);
        // Add copy buttons to code blocks
        addCopyButtons(content);
    } else {
        const p = document.createElement("p");
        p.textContent = text;
        content.appendChild(p);
    }

    msgDiv.appendChild(header);
    msgDiv.appendChild(content);

    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// ==========================================
// 6. COPY BUTTON FOR CODE BLOCKS
// ==========================================

function addCopyButtons(container) {
    const pres = container.querySelectorAll("pre");
    pres.forEach(pre => {
        const wrapper = document.createElement("div");
        wrapper.className = "code-block-wrapper";
        pre.parentNode.insertBefore(wrapper, pre);
        wrapper.appendChild(pre);

        const btn = document.createElement("button");
        btn.className = "copy-code-btn";
        btn.innerHTML =
            '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>' +
            " Copy";
        btn.addEventListener("click", () => {
            const code = pre.querySelector("code");
            const textToCopy = code
                ? code.textContent
                : pre.textContent;

            navigator.clipboard.writeText(textToCopy).then(() => {
                btn.innerHTML =
                    '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>' +
                    " Copied!";
                setTimeout(() => {
                    btn.innerHTML =
                        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>' +
                        " Copy";
                }, 2000);
            });
        });

        wrapper.appendChild(btn);
    });
}


// ==========================================
// 7. DISPLAY SOURCE REFERENCES
// ==========================================

function displaySources(sources) {
    if (!sources || sources.length === 0) return;

    const box = document.createElement("div");
    box.classList.add("source-box");

    const header = document.createElement("div");
    header.className = "source-header";
    header.innerHTML =
        '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/></svg>' +
        " Source References";
    box.appendChild(header);

    sources.forEach(source => {
        const item = document.createElement("div");
        item.className = "source-item";
        item.innerHTML =
            '<svg xmlns="http://www.w3.org/2000/svg" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/></svg>' +
            `<span>${source.file_path} <span style="opacity:0.5">L${source.start_line}–${source.end_line}</span></span>`;
        box.appendChild(item);
    });

    chatMessages.appendChild(box);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// ==========================================
// 8. SEND QUESTION
// ==========================================

async function sendQuestion() {
    const question = userInput.value.trim();
    const repositoryId = repositorySelect.value;

    if (!question) return;

    if (!repositoryId) {
        addMessage(
            "Please connect and select a repository first.",
            "assistant"
        );
        return;
    }

    // Show user's message
    addMessage(question, "user");
    userInput.value = "";
    autoResizeTextarea();

    // Disable send
    sendButton.disabled = true;

    // Loading indicator
    const loader = document.createElement("div");
    loader.className = "loading-indicator";
    loader.id = "loading-message";
    loader.innerHTML = `
        <div class="typing-dots">
            <span></span><span></span><span></span>
        </div>
        <span>Analyzing repository…</span>
    `;
    chatMessages.appendChild(loader);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                question: question,
                repository_id: repositoryId,
            }),
        });

        const data = await response.json();

        loader.remove();

        if (!response.ok) {
            throw new Error(
                data.detail || "API request failed."
            );
        }

        addMessage(data.answer, "assistant");
        displaySources(data.sources);

    } catch (error) {
        loader.remove();
        addMessage("**Error:** " + error.message, "assistant");
    } finally {
        sendButton.disabled = false;
        userInput.focus();
    }
}


// ==========================================
// 9. QUICK PROMPTS
// ==========================================

document.querySelectorAll(".quick-action-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        const prompt = btn.getAttribute("data-prompt");
        if (prompt) {
            userInput.value = prompt;
            userInput.focus();
            autoResizeTextarea();

            // On mobile, close sidebar
            if (window.innerWidth <= 768) {
                closeSidebar();
            }
        }
    });
});


// ==========================================
// 10. TEXTAREA AUTO-RESIZE
// ==========================================

function autoResizeTextarea() {
    userInput.style.height = "auto";
    userInput.style.height =
        Math.min(userInput.scrollHeight, 160) + "px";
}

userInput.addEventListener("input", autoResizeTextarea);


// ==========================================
// 11. EVENT LISTENERS
// ==========================================

sendButton.addEventListener("click", sendQuestion);

connectRepoButton.addEventListener("click", connectRepository);

userInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendQuestion();
    }
});

newChatButton.addEventListener("click", function () {
    chatMessages.innerHTML = `
        <div class="welcome-screen">
            <div class="welcome-icon">
                <svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/></svg>
            </div>
            <h1>Understand your codebase.</h1>
            <p class="welcome-subtitle">
                Connect a GitHub repository, select it, and ask anything about its code.
                Get architecture insights, bug analysis, and intelligent explanations.
            </p>
            <div class="welcome-features">
                <div class="feature-card">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/><path d="m11 8-2 4h4l-2 4"/></svg>
                    <h4>Code Search</h4>
                    <p>Semantic search across your entire codebase</p>
                </div>
                <div class="feature-card">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 12.5 8 15l2 2.5"/><path d="m14 12.5 2 2.5-2 2.5"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z"/></svg>
                    <h4>Code Explanation</h4>
                    <p>Understand complex functions and architecture</p>
                </div>
                <div class="feature-card">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/></svg>
                    <h4>Source References</h4>
                    <p>Every answer cites the exact source files</p>
                </div>
            </div>
        </div>
    `;
});

repositorySelect.addEventListener("change", updateBreadcrumb);


// ==========================================
// 12. MOBILE SIDEBAR
// ==========================================

// Create backdrop element
const backdrop = document.createElement("div");
backdrop.className = "sidebar-backdrop";
document.body.appendChild(backdrop);

function openSidebar() {
    sidebar.classList.add("open");
    backdrop.classList.add("show");
}

function closeSidebar() {
    sidebar.classList.remove("open");
    backdrop.classList.remove("show");
}

sidebarToggle.addEventListener("click", () => {
    if (sidebar.classList.contains("open")) {
        closeSidebar();
    } else {
        openSidebar();
    }
});

backdrop.addEventListener("click", closeSidebar);


// ==========================================
// 13. INITIALIZE
// ==========================================

loadRepositories();

// Render Lucide icons
if (typeof lucide !== "undefined") {
    lucide.createIcons();
}
