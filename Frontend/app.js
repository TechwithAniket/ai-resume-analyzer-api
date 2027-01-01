// Local testing default — swap this one line to your live Render HTTPS URL when deploying
const API_BASE_URL = "https://ai-resume-analyzer-api-1-yvb4.onrender.com";
console.log("app.js loaded");
const form = document.getElementById("analyze-form");
const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("resume-pdf");
const fileLabel = document.getElementById("file-label");
const jdInput = document.getElementById("jd-text");
const mustHaveInput = document.getElementById("must-have");
const submitBtn = document.getElementById("submit-btn");
const statusMsg = document.getElementById("status-msg");
const errorMsg = document.getElementById("error-msg");
const resultsSection = document.getElementById("results");

let selectedFile = null;

function setSelectedFile(file) {
  errorMsg.classList.add("hidden");
  if (!file) {
    selectedFile = null;
    fileLabel.textContent = "Drop a PDF here or browse files";
    return;
  }
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    selectedFile = null;
    showError("Only .pdf files are supported.");
    return;
  }
  selectedFile = file;
  fileLabel.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
}

dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    fileInput.click();
  }
});

fileInput.addEventListener("change", () => setSelectedFile(fileInput.files[0]));

["dragenter", "dragover"].forEach((evt) => {
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((evt) => {
  dropZone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
  });
});

dropZone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  setSelectedFile(file);
});

function showError(message) {
  errorMsg.textContent = message;
  errorMsg.classList.remove("hidden");
}

function renderChips(containerId, items, className, emptyText) {
  const container = document.getElementById(containerId);
  container.replaceChildren();

  if (!items || items.length === 0) {
    const emptyChip = document.createElement("span");
    emptyChip.className = "chip empty";
    emptyChip.textContent = emptyText;
    container.appendChild(emptyChip);
    return;
  }

  items.forEach((skill) => {
    const chip = document.createElement("span");
    chip.className = `chip ${className}`;
    chip.textContent = skill;
    container.appendChild(chip);
  });
}

function updateScore(valId, barId, score) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  document.getElementById(valId).textContent = `${clamped.toFixed(2)}%`;
  requestAnimationFrame(() => {
    document.getElementById(barId).style.width = `${clamped}%`;
  });
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorMsg.classList.add("hidden");

  if (!selectedFile) {
    showError("Please select a .pdf resume file first.");
    return;
  }

  const jdText = jdInput.value.trim();
  if (!jdText) {
    showError("Job description cannot be empty.");
    return;
  }

  const formData = new FormData();
  formData.append("resume_pdf", selectedFile);
  formData.append("jd_text", jdText);
  if (mustHaveInput.value.trim()) {
    formData.append("must_have_skills", mustHaveInput.value.trim());
  }

  submitBtn.disabled = true;
  statusMsg.textContent = "Analyzing resume...";
  statusMsg.classList.remove("hidden");

  // Inform users cleanly if Render's free tier is waking up from sleep
  const wakeTimer = setTimeout(() => {
    statusMsg.textContent = "Waking up the API server (Render free tier can take ~30–50 seconds)...";
  }, 4000);

  try {
    const response = await fetch(`${API_BASE_URL}/analyze`, {
      method: "POST",
      body: formData,
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      const detail =
        typeof data?.detail === "string"
          ? data.detail
          : `Request failed (HTTP ${response.status}).`;
      showError(detail);
      return;
    }

    document.getElementById("result-filename").textContent = data.filename;
    updateScore("hybrid-val", "hybrid-bar", data.hybrid_score);
    updateScore("skill-val", "skill-bar", data.skill_score);
    updateScore("cosine-val", "cosine-bar", data.cosine_score);

    renderChips("must-have-chips", data.weighted_must_haves, "must-have", "None specified");
    renderChips("matched-chips", data.matched_skills, "matched", "No matched JD skills");
    renderChips("missing-chips", data.missing_skills, "missing", "None missing");
    renderChips("extra-chips", data.extra_skills, "extra", "None detected");

    resultsSection.classList.remove("hidden");
    resultsSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    showError("Could not reach the API. Verify the backend is running, the URL is correct, and CORS is enabled.");
  } finally {
    clearTimeout(wakeTimer);
    submitBtn.disabled = false;
    statusMsg.classList.add("hidden");
  }
});