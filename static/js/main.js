// Tab Switching 
function showTab(name) {
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("tab-" + name).classList.add("active");
  event.target.classList.add("active");
}

// Vote Confirmation 
function confirmVote() {
  const selected = document.querySelector('input[name="candidate_id"]:checked');
  if (!selected) {
    alert("Please select a candidate before confirming.");
    return false;
  }
  const label = document.querySelector(`label[for="${selected.id}"] .candidate-name`);
  const name  = label ? label.textContent.trim() : "this candidate";
  return confirm(`Confirm your vote for "${name}"?\n\nThis action cannot be undone.`);
}

// Live Results Refresh 
function refreshResults(electionId) {
  fetch(`/api/results/${electionId}`)
    .then(r => r.json())
    .then(data => {
      const total = data.reduce((s, c) => s + c.vote_count, 0) || 1;
      const rows  = document.querySelectorAll(".result-row");
      rows.forEach((row, i) => {
        if (!data[i]) return;
        const bar = row.querySelector(".result-bar");
        const pct = ((data[i].vote_count / total) * 100).toFixed(1);
        if (bar) bar.style.width = pct + "%";
        const votes = row.querySelector(".result-votes");
        if (votes) votes.textContent = data[i].vote_count;
        const p = row.querySelector(".result-pct");
        if (p) p.textContent = pct + "%";
      });
      const totalEl = document.querySelector(".result-total strong");
      if (totalEl) totalEl.textContent = total;
    })
    .catch(console.error);
}

// Auto-refresh results every 10 s if on results page
if (typeof electionId !== "undefined") {
  setInterval(() => refreshResults(electionId), 10000);
}

// Alert auto-dismiss
document.querySelectorAll(".alert").forEach(a => {
  setTimeout(() => { a.style.opacity = "0"; a.style.transition = "opacity 1s"; setTimeout(() => a.remove(), 1000); }, 4000);
});
