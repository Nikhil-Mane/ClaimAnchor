"use strict";

const MAX_FILE_BYTES = 100000;
const LABELS = {
  supported: "Supported",
  partially_supported: "Partially supported",
  unsupported: "Unsupported",
  contradicted: "Contradicted",
  off_topic: "Off topic",
};

const $ = (id) => document.getElementById(id);
let lastReport = null;

// textContent only: user text is never interpreted as HTML.
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

// Old results must not sit next to text they were not computed from.
function clearResults() {
  lastReport = null;
  $("results").hidden = true;
  showError("");
}

function render(report) {
  const counts = {};
  const cards = report.claims.map((item) => {
    counts[item.verdict] = (counts[item.verdict] || 0) + 1;
    const card = element("li", "", `claim ${item.verdict}`);
    card.append(
      element("span", LABELS[item.verdict], "badge"),
      element("p", item.claim),
      element("p", `Evidence: ${item.evidence || "none found"}`, "detail"),
      element("p", `Why: ${item.reason}`, "detail"),
    );
    return card;
  });
  $("claims").replaceChildren(...cards);
  $("summary").replaceChildren(
    ...Object.entries(counts).map(([verdict, count]) =>
      element("li", `${LABELS[verdict]}: ${count}`, `badge ${verdict}`)),
  );

  const missing = report.missing_required_facts || [];
  $("missing-list").replaceChildren(...missing.map((fact) => element("li", fact)));
  $("missing").hidden = missing.length === 0;
  $("results").hidden = false;
}

async function requestJson(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Could not reach the server. Is it still running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status}).`);
  return data;
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  clearResults();
  $("submit").disabled = true;
  try {
    lastReport = await requestJson("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        reference: $("reference").value,
        answer: $("answer").value,
        extended: $("extended").checked,
      }),
    });
    render(lastReport);
    $("results").scrollIntoView({ block: "nearest" });
  } catch (error) {
    showError(error.message);
  } finally {
    $("submit").disabled = false;
  }
});

$("example").addEventListener("click", async () => {
  clearResults();
  try {
    const example = await requestJson("/api/example");
    $("reference").value = example.reference;
    $("answer").value = example.answer;
  } catch (error) {
    showError(error.message);
  }
});

$("clear").addEventListener("click", () => {
  $("form").reset();
  clearResults();
});

for (const id of ["reference", "answer", "extended"]) {
  $(id).addEventListener("input", clearResults);
}

for (const input of document.querySelectorAll("input[type=file]")) {
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    clearResults();
    if (file.size > MAX_FILE_BYTES) {
      showError(`${file.name} is too large (limit 100 KB).`);
    } else {
      $(input.dataset.target).value = await file.text();
    }
    input.value = "";
  });
}

$("download").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(lastReport, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "claimanchor-report.json";
  link.click();
  URL.revokeObjectURL(link.href);
});
