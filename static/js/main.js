async function addExpense() {
    const title = document.getElementById("title").value.trim();
    const amount = document.getElementById("amount").value;
    const type = document.getElementById("type").value;
    const category = document.getElementById("category").value;
    const date = document.getElementById("date").value;

    if (!title || !amount || !date) {
        alert("Please fill all fields!");
        return;
    }

    await fetch("/add_expense", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, amount, type, category, date })
    });

    location.reload();
}

async function deleteExpense(id) {
    if (!confirm("Delete this transaction?")) return;
    
    await fetch(`/delete_expense/${id}`, {
        method: "DELETE"
    });

    location.reload();
}