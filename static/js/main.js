/* ResuGlyph — Frontend Interactions */

document.addEventListener("DOMContentLoaded", () => {
  initPasswordToggles();
  initPasswordStrength();
  initDeleteModal();
  initAnalyzeForm();
  initSkillToggles();
});

/* ---------- Landing Page: Expand / Collapse +X More Skills ---------- */
function initSkillToggles() {
  document.querySelectorAll(".skill-toggle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const container = btn.closest(".skill-group-list");
      if (!container) return;
      const extras = container.querySelectorAll(".extra-skill");
      const expanded = btn.getAttribute("aria-expanded") === "true";

      extras.forEach((pill) => {
        pill.classList.toggle("d-none", expanded);
      });

      if (expanded) {
        btn.setAttribute("aria-expanded", "false");
        btn.textContent = `+${btn.dataset.moreCount} more`;
      } else {
        btn.setAttribute("aria-expanded", "true");
        btn.textContent = "Show less";
      }
    });
  });
}

/* ---------- Password Show/Hide Toggle ---------- */
function initPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const icon = btn.querySelector("i");
      if (input.type === "password") {
        input.type = "text";
        if (icon) {
          icon.classList.remove("bi-eye");
          icon.classList.add("bi-eye-slash");
        }
      } else {
        input.type = "password";
        if (icon) {
          icon.classList.remove("bi-eye-slash");
          icon.classList.add("bi-eye");
        }
      }
    });
  });
}

/* ---------- Password Strength Meter ---------- */
function initPasswordStrength() {
  const input = document.getElementById("registerPassword");
  const fill = document.getElementById("passwordStrengthFill");
  const label = document.getElementById("passwordStrengthLabel");
  if (!input || !fill || !label) return;

  input.addEventListener("input", () => {
    const val = input.value;
    let score = 0;
    if (val.length >= 8) score++;
    if (val.length >= 12) score++;
    if (/[A-Z]/.test(val) && /[a-z]/.test(val)) score++;
    if (/\d/.test(val)) score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;

    if (!val) {
      fill.style.width = "0%";
      label.textContent = "";
      return;
    }

    if (score <= 1) {
      fill.style.width = "25%";
      fill.style.backgroundColor = "#ef4444";
      label.textContent = "Weak — use at least 8 characters with letters and numbers.";
      label.className = "small text-danger mt-1 d-block";
    } else if (score <= 3) {
      fill.style.width = "60%";
      fill.style.backgroundColor = "#f59e0b";
      label.textContent = "Fair — adding uppercase letters or symbols strengthens it.";
      label.className = "small text-warning mt-1 d-block";
    } else {
      fill.style.width = "100%";
      fill.style.backgroundColor = "#10b981";
      label.textContent = "Strong password.";
      label.className = "small text-success mt-1 d-block";
    }
  });
}

/* ---------- Custom Delete Confirmation Modal ---------- */
function initDeleteModal() {
  const modalEl = document.getElementById("deleteConfirmModal");
  if (!modalEl) return;

  const modal = new bootstrap.Modal(modalEl);
  const form = document.getElementById("deleteConfirmForm");
  const nameEl = document.getElementById("deleteTargetName");
  const nextInput = document.getElementById("deleteNextInput");

  document.querySelectorAll("[data-delete-url]").forEach((btn) => {
    btn.addEventListener("click", () => {
      form.action = btn.getAttribute("data-delete-url");
      nameEl.textContent = btn.getAttribute("data-delete-name") || "this analysis";
      if (nextInput) {
        nextInput.value = btn.getAttribute("data-delete-next") || "";
      }
      modal.show();
    });
  });
}

/* ---------- Analyze Page: Dropzone, Live PDF Preview & Validation ---------- */
function initAnalyzeForm() {
  const form = document.getElementById("analyzeForm");
  if (!form) return;

  const dropzone = document.getElementById("pdfDropzone");
  const fileInput = document.getElementById("resumeFile");
  const defaultPrompt = document.getElementById("dropzonePrompt");
  const selectedBox = document.getElementById("fileSelectedBox");
  const selectedName = document.getElementById("selectedFileName");
  const selectedSize = document.getElementById("selectedFileSize");
  const removeBtn = document.getElementById("removeFileBtn");
  const previewBtn = document.getElementById("previewTextBtn");
  const previewPanel = document.getElementById("extractedPreviewPanel");
  const previewStatus = document.getElementById("previewStatusBadge");
  const previewMsg = document.getElementById("previewMessage");
  const previewText = document.getElementById("extractedTextContent");
  const previewMeta = document.getElementById("previewMeta");
  const fileError = document.getElementById("fileClientError");

  const jdTextarea = document.getElementById("jobDescription");
  const jdStats = document.getElementById("jdStats");
  const loadingOverlay = document.getElementById("loadingOverlay");

  const maxBytes = (parseFloat(form.dataset.maxMb || "5") || 5) * 1024 * 1024;
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const formatBytes = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const resetPreview = () => {
    if (previewPanel) previewPanel.classList.add("d-none");
    if (previewText) previewText.textContent = "";
    if (previewMsg) previewMsg.textContent = "";
  };

  const showFileError = (msg) => {
    if (!fileError) return;
    if (msg) {
      fileError.textContent = msg;
      fileError.classList.remove("d-none");
    } else {
      fileError.classList.add("d-none");
    }
  };

  const updateFileUI = (file) => {
    showFileError("");
    resetPreview();

    if (!file) {
      defaultPrompt.classList.remove("d-none");
      selectedBox.classList.add("d-none");
      return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      showFileError("Only PDF files (.pdf) are supported. Please select a valid PDF resume.");
      fileInput.value = "";
      defaultPrompt.classList.remove("d-none");
      selectedBox.classList.add("d-none");
      return;
    }

    if (file.size > maxBytes) {
      showFileError(`File size (${formatBytes(file.size)}) exceeds the maximum limit of ${form.dataset.maxMb || 5} MB.`);
      fileInput.value = "";
      defaultPrompt.classList.remove("d-none");
      selectedBox.classList.add("d-none");
      return;
    }

    selectedName.textContent = file.name;
    selectedSize.textContent = formatBytes(file.size);
    defaultPrompt.classList.add("d-none");
    selectedBox.classList.remove("d-none");
  };

  // Click to pick file
  dropzone.addEventListener("click", (e) => {
    if (e.target.closest("#removeFileBtn") || e.target.closest("#previewTextBtn")) {
      return;
    }
    fileInput.click();
  });

  // Drag & Drop
  ["dragenter", "dragover"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add("dragover");
    });
  });

  ["dragleave", "drop"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove("dragover");
    });
  });

  dropzone.addEventListener("drop", (e) => {
    const dt = e.dataTransfer;
    if (dt && dt.files && dt.files.length > 0) {
      fileInput.files = dt.files;
      updateFileUI(dt.files[0]);
    }
  });

  fileInput.addEventListener("change", () => {
    updateFileUI(fileInput.files[0] || null);
  });

  if (removeBtn) {
    removeBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.value = "";
      updateFileUI(null);
    });
  }

  // Extract & Preview Text via PyMuPDF backend endpoint
  if (previewBtn) {
    previewBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const file = fileInput.files[0];
      if (!file) return;

      const origHtml = previewBtn.innerHTML;
      previewBtn.disabled = true;
      previewBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Extracting...`;

      const formData = new FormData();
      formData.append("resume", file);

      try {
        const res = await fetch(previewBtn.dataset.endpoint, {
          method: "POST",
          headers: { "X-CSRFToken": csrfToken },
          body: formData,
        });
        const data = await res.json();

        previewPanel.classList.remove("d-none");
        if (data.success) {
          if (data.status === "low_text") {
            previewStatus.className = "badge rounded-pill text-bg-warning";
            previewStatus.textContent = "Low Text Extracted";
          } else {
            previewStatus.className = "badge rounded-pill text-bg-success";
            previewStatus.textContent = "Text Extracted";
          }
          previewMeta.textContent = `${data.page_count} page(s) · ${data.word_count} words`;
          previewMsg.textContent = data.message;
          previewMsg.className = data.status === "low_text" ? "small text-warning-emphasis mb-2" : "small text-success mb-2";
          previewText.textContent = data.text || "(No text found)";
          previewText.classList.remove("d-none");
        } else {
          previewStatus.className =
            data.status === "scanned_warning"
              ? "badge rounded-pill text-bg-warning"
              : "badge rounded-pill text-bg-danger";
          previewStatus.textContent =
            data.status === "scanned_warning" ? "OCR May Be Required" : "Extraction Failed";
          previewMeta.textContent = data.page_count ? `${data.page_count} page(s) · ${data.word_count} words` : "";
          previewMsg.textContent = data.message || "Could not extract text from PDF.";
          previewMsg.className = "small text-danger mb-2";
          previewText.textContent = data.text || "";
          previewText.classList.toggle("d-none", !data.text);
        }
      } catch (err) {
        previewPanel.classList.remove("d-none");
        previewStatus.className = "badge rounded-pill text-bg-danger";
        previewStatus.textContent = "Error";
        previewMsg.textContent = "Unable to preview text right now. Please try submitting directly.";
        previewText.classList.add("d-none");
      } finally {
        previewBtn.disabled = false;
        previewBtn.innerHTML = origHtml;
      }
    });
  }

  // Live JD character / word count
  const updateJdStats = () => {
    if (!jdTextarea || !jdStats) return;
    const text = jdTextarea.value.trim();
    const chars = text.length;
    const words = text ? text.split(/\s+/).length : 0;
    jdStats.textContent = `${words.toLocaleString()} words · ${chars.toLocaleString()} characters`;
  };
  if (jdTextarea) {
    jdTextarea.addEventListener("input", updateJdStats);
    updateJdStats();
  }

  // Submit validation + loading overlay
  form.addEventListener("submit", (e) => {
    if (!fileInput.files || fileInput.files.length === 0) {
      e.preventDefault();
      showFileError("Please upload your PDF resume before running the analysis.");
      dropzone.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    if (!form.checkValidity()) {
      return;
    }
    if (loadingOverlay) {
      loadingOverlay.classList.add("active");
    }
  });
}
