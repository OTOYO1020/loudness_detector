const form = document.querySelector("#analyzeForm");
const submitButton = document.querySelector("#submitButton");
const downloadButton = document.querySelector("#downloadButton");
const statusPill = document.querySelector("#statusPill");
const resultTitle = document.querySelector("#resultTitle");
const message = document.querySelector("#message");
const segmentsList = document.querySelector("#segments");
const jsonPreview = document.querySelector("#jsonPreview");

let latestPayload = null;

function setStatus(text, className = "") {
  statusPill.textContent = text;
  message.textContent = "";
  message.className = `message ${className}`.trim();
}

function readNumber(id) {
  const rawValue = document.querySelector(`#${id}`).value.trim();
  const value = Number.parseFloat(rawValue);
  if (rawValue === "" || !Number.isFinite(value)) {
    throw new Error(`${id} には数値を入力してください。`);
  }
  return value;
}

function renderResult(payload) {
  latestPayload = payload;
  const segments = payload.segments || [];

  resultTitle.textContent = `${segments.length}件の区間`;
  segmentsList.innerHTML = "";

  if (segments.length === 0) {
    message.textContent = "この閾値に一致する音量超過区間はありませんでした。";
    message.className = "message warning";
  } else {
    message.textContent = "解析が完了しました。";
    message.className = "message";
  }

  for (const segment of segments) {
    const item = document.createElement("li");
    const label = document.createElement("span");
    const range = document.createElement("strong");
    label.textContent = "検出";
    range.textContent = segment.label;
    item.append(label, range);
    segmentsList.appendChild(item);
  }

  jsonPreview.textContent = JSON.stringify(payload, null, 2);
  downloadButton.disabled = false;
}

function downloadJson() {
  if (!latestPayload) return;
  const blob = new Blob([`${JSON.stringify(latestPayload, null, 2)}\n`], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "result.json";
  anchor.click();
  URL.revokeObjectURL(url);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  submitButton.disabled = true;
  downloadButton.disabled = true;
  latestPayload = null;
  setStatus("Running");
  message.textContent = "音声を取得して解析しています。長い動画では時間がかかります。";
  jsonPreview.textContent = "{}";
  segmentsList.innerHTML = "";
  resultTitle.textContent = "解析中...";

  try {
    const payload = {
      url: document.querySelector("#url").value.trim(),
      threshold: readNumber("threshold"),
      window: readNumber("window"),
      minDuration: readNumber("minDuration"),
      mergeGap: readNumber("mergeGap"),
    };

    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Analysis failed");
    }
    setStatus("Done");
    renderResult(data);
  } catch (error) {
    setStatus("Error", "error");
    resultTitle.textContent = "解析失敗";
    message.textContent = error.message;
    message.className = "message error";
    jsonPreview.textContent = "{}";
  } finally {
    submitButton.disabled = false;
  }
});

downloadButton.addEventListener("click", downloadJson);
