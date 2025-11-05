document.addEventListener("DOMContentLoaded", function () {
  const exportBtn = document.getElementById("exportBtn");
  const searchBox = document.getElementById("search");

  if (exportBtn) {
    exportBtn.addEventListener("click", function () {
      let rows = document.querySelectorAll("table tr");
      let csv = [];
      rows.forEach(row => {
        let cols = row.querySelectorAll("td, th");
        let rowData = [];
        cols.forEach(col => rowData.push(col.innerText.trim()));
        csv.push(rowData.join(","));
      });
      let blob = new Blob([csv.join("\n")], { type: "text/csv" });
      let url = window.URL.createObjectURL(blob);
      let a = document.createElement("a");
      a.href = url;
      a.download = "attendance.csv";
      a.click();
    });
  }

  if (searchBox) {
    searchBox.addEventListener("keyup", function () {
      let filter = this.value.toLowerCase();
      let rows = document.querySelectorAll("#employeeTable tr");
      rows.forEach(row => {
        let name = row.cells[1].innerText.toLowerCase();
        row.style.display = name.includes(filter) ? "" : "none";
      });
    });
  }
});