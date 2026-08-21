// Saves an object to disk as pretty-printed JSON.

export function downloadJson(data, filename) {
  const blob = new Blob([JSON.stringify(data, null, 4)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
