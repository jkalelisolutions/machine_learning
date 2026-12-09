const fileInput = document.getElementById("file-input");
    const dropZone = document.getElementById("drop-zone");
    const selectedFile = document.getElementById("selected-file");
    const fileName = document.getElementById("file-name");
    const summarizeButton = document.getElementById("summarize-button");
    const uploadStatus = document.getElementById("upload-status");
    const results = document.getElementById("results");
    const researchText = document.getElementById("research-text");
    const keyPointsText = document.getElementById("key-points-text");
    const summaryText = document.getElementById("summary-text");
    const downloadButton = document.getElementById("download-button");
    const workspace = document.querySelector(".workspace");
    const chatForm = document.getElementById("chat-form");
    const questionInput = document.getElementById("question-input");
    const sendButton = document.getElementById("send-button");
    const chatHistory = document.getElementById("chat-history");
    const chatError = document.getElementById("chat-error");
    let activeFile = null;
    let activeSummary = "";

    function showUploadStatus(message, isError = false) {
      uploadStatus.textContent = message;
      uploadStatus.classList.toggle("error", isError);
    }

    function setFile(file) {
      if (!file) return;
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        activeFile = null;
        activeSummary = "";
        selectedFile.hidden = true;
        summarizeButton.disabled = true;
        workspace.classList.remove("has-results");
        results.hidden = true;
        chatHistory.replaceChildren();
        showUploadStatus("Please choose a PDF file.", true);
        return;
      }

      activeFile = file;
      activeSummary = "";
      fileName.textContent = file.name;
      selectedFile.hidden = false;
      summarizeButton.disabled = false;
      workspace.classList.remove("has-results");
      results.hidden = true;
      chatHistory.replaceChildren();
      showUploadStatus("");
    }

    function appendMessage(text, kind) {
      const message = document.createElement("div");
      message.className = `chat-message ${kind}`;
      message.textContent = text;
      chatHistory.append(message);
      message.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    async function readJsonResponse(response) {
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
      return data;
    }

    dropZone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => setFile(fileInput.files[0]));

    for (const eventName of ["dragenter", "dragover"]) {
      dropZone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropZone.classList.add("is-dragging");
      });
    }
    for (const eventName of ["dragleave", "drop"]) {
      dropZone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropZone.classList.remove("is-dragging");
      });
    }
    dropZone.addEventListener("drop", (event) => {
      setFile(event.dataTransfer.files[0]);
    });

    summarizeButton.addEventListener("click", async () => {
      if (!activeFile) return;
      summarizeButton.disabled = true;
      summarizeButton.textContent = "Working through the stages…";
      showUploadStatus("Researching the document, finding key points, and preparing the final summary.");
      const formData = new FormData();
      formData.append("file", activeFile);

      try {
        const response = await fetch("/api/output", { method: "POST", body: formData });
        const data = await readJsonResponse(response);
        researchText.textContent = data.research;
        keyPointsText.textContent = data.key_points;
        activeSummary = data.summary;
        summaryText.replaceChildren();
        for (const paragraph of activeSummary.split(/\n+/).filter((part) => part.trim())) {
          const element = document.createElement("p");
          element.textContent = paragraph;
          summaryText.append(element);
        }
        workspace.classList.add("has-results");
        results.hidden = false;
        showUploadStatus("Your summary is ready.");
        questionInput.focus();
      } catch (error) {
        showUploadStatus(error.message, true);
      } finally {
        summarizeButton.disabled = false;
        summarizeButton.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v3m0 12v3M3 12h3m12 0h3M5.64 5.64l2.12 2.12m8.48 8.48 2.12 2.12m0-12.72-2.12 2.12m-8.48 8.48-2.12 2.12"></path><circle cx="12" cy="12" r="4"></circle></svg>Create my summary`;
      }
    });

    downloadButton.addEventListener("click", async () => {
      downloadButton.disabled = true;
      try {
        const response = await fetch("/api/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ summary: activeSummary, filename: activeFile.name })
        });
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.error || "Could not create the download.");
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = activeFile.name.replace(/\.pdf$/i, "-summary.docx");
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (error) {
        showUploadStatus(error.message, true);
      } finally {
        downloadButton.disabled = false;
      }
    });

    chatForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const question = questionInput.value.trim();
      if (!question || !activeFile) return;

      chatError.hidden = true;
      sendButton.disabled = true;
      questionInput.disabled = true;
      appendMessage(question, "user");
      questionInput.value = "";

      const formData = new FormData();
      formData.append("file", activeFile);
      formData.append("question", question);
      try {
        const response = await fetch("/api/ask", { method: "POST", body: formData });
        const data = await readJsonResponse(response);
        appendMessage(data.answer, "assistant");
      } catch (error) {
        chatError.textContent = error.message;
        chatError.hidden = false;
      } finally {
        sendButton.disabled = false;
        questionInput.disabled = false;
        questionInput.focus();
      }
    });