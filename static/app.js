const $ = (id) => document.getElementById(id);
let allPatients = [];

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2600);
}
function initials(name) {
  return name.split(/\s+/).slice(0, 2).map(x => x[0]).join("").toUpperCase();
}
function renderPatients(rows) {
  $("patientRows").innerHTML = rows.length ? rows.map(p => `
    <tr>
      <td><span class="patient-avatar">${initials(p.full_name)}</span>${escapeHtml(p.full_name)}</td>
      <td>${escapeHtml(p.patient_number)}</td><td>${p.age}</td>
      <td>${escapeHtml(p.gender)}</td><td>${escapeHtml(p.phone || "—")}</td>
    </tr>`).join("") : `<tr><td colspan="5">No matching records found.</td></tr>`;
  $("patientCount").textContent = `${rows.length} record${rows.length === 1 ? "" : "s"}`;
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
async function loadPatients() {
  const res = await fetch("/api/patients");
  if (!res.ok) throw new Error("Could not load patient records.");
  allPatients = await res.json();
  renderPatients(allPatients);
  const dash = await fetch("/api/dashboard").then(r => r.json());
  $("totalPatients").textContent = dash.total_patients;
}
$("search").addEventListener("input", e => {
  const q = e.target.value.toLowerCase();
  renderPatients(allPatients.filter(p => p.full_name.toLowerCase().includes(q) || p.patient_number.toLowerCase().includes(q)));
});
$("openForm").onclick = () => $("patientDialog").showModal();
$("closeForm").onclick = $("cancelForm").onclick = () => $("patientDialog").close();
$("patientForm").addEventListener("submit", async e => {
  e.preventDefault();
  const form = new FormData(e.currentTarget);
  const body = Object.fromEntries(form.entries());
  body.age = Number(body.age);
  const res = await fetch("/api/patients", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const data = await res.json();
  if (!res.ok) { toast(data.detail || "Could not save patient."); return; }
  $("patientDialog").close(); e.currentTarget.reset();
  await loadPatients(); toast("Demo patient registered.");
});
$("askButton").onclick = async () => {
  const question = $("question").value.trim();
  if (question.length < 3) { toast("Enter a question first."); return; }
  const button = $("askButton");
  button.disabled = true; button.textContent = "Sending question…";
  $("answerBox").classList.remove("hidden");
  $("answerText").textContent = "Waiting for Healthcare GenAI…";
  try {
    const res = await fetch("/api/genai/ask", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question})});
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed.");
   
const answer = data.result.answer || "No answer received.";

const metricsContainer = $("genaiMetrics");
const summary = $("answerText");

metricsContainer.innerHTML = "";
summary.textContent = "";

const staysMatch = answer.match(/"inpatient_stays"\s*:\s*(\d+)/i);
const readmittedMatch = answer.match(/"readmitted"\s*:\s*(\d+)/i);
const claimCostMatch = answer.match(/total claim cost is\s*([\d,.]+)/i);

const metrics = [];

if (staysMatch) {
  metrics.push({
    label: "Inpatient stays",
    value: staysMatch[1]
  });
}

if (readmittedMatch) {
  metrics.push({
    label: "Readmitted",
    value: readmittedMatch[1]
  });
}

if (claimCostMatch) {
  metrics.push({
    label: "Total claim cost",
    value: claimCostMatch[1]
  });
}

metrics.forEach(metric => {
  const card = document.createElement("div");
  card.className = "genai-metric-card";

  const label = document.createElement("div");
  label.className = "genai-metric-label";
  label.textContent = metric.label;

  const value = document.createElement("strong");
  value.className = "genai-metric-value";
  value.textContent = metric.value;

  card.append(label, value);
  metricsContainer.appendChild(card);
});

summary.textContent = answer
  .replace(/\[\s*\{[\s\S]*?\}\s*\]/, "")
  .replace(/\n*Agents used:.*$/i, "")
  .trim();

    $("genaiStatus").textContent = "Connected";
  } catch (err) {
    $("answerText").textContent = err.message;
    $("genaiStatus").textContent = "Needs setup";
  } finally {
    button.disabled = false; button.innerHTML = 'Ask Healthcare GenAI <span>→</span>';
  }
};
loadPatients().catch(err => toast(err.message));
