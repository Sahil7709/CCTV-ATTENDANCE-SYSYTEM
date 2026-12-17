import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

export default function Enroll() {
  const [name, setName] = useState("");
  const [files, setFiles] = useState([]);
  const [inputKey, setInputKey] = useState(0);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [enrolled, setEnrolled] = useState([]);

  async function loadEnrolled() {
    try {
      const res = await fetch(`${API}/enrolled`);
      setEnrolled(await res.json());
    } catch {
      setError("Cannot reach the API. Is uvicorn running?");
    }
  }

  useEffect(() => {
    loadEnrolled();
  }, []);

  async function submit() {
    if (!name.trim() || files.length === 0) {
      setError("Enter a name and choose at least one photo.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);

    const body = new FormData();
    body.append("name", name.trim());
    files.forEach((f) => body.append("files", f));

    try {
      const res = await fetch(`${API}/enroll`, { method: "POST", body });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Enrollment failed");
      } else {
        setResult(data);
        setFiles([]);
        setInputKey((k) => k + 1);
        loadEnrolled();
      }
    } catch {
      setError("Cannot reach the API. Is uvicorn running?");
    }
    setBusy(false);
  }

  return (
    <div className="page">
      <h1>Enroll employee</h1>

      <div className="card">
        <label>Employee name</label>
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Rahul Sharma"
        />

        <label>Photos (5 to 10, different angles)</label>
        <input
          key={inputKey}
          type="file"
          accept="image/*"
          multiple
          onChange={(e) => setFiles(Array.from(e.target.files))}
        />
        <p className="hint">
          Tips: front, slightly left, slightly right, slightly up and down, with
          and without glasses, different lighting. One face per photo, face
          clearly visible.
        </p>

        <button onClick={submit} disabled={busy}>
          {busy ? "Processing..." : `Upload ${files.length} photo(s)`}
        </button>
      </div>

      {error && <p className="error">{error}</p>}

      {result && (
        <div className="card">
          <p>
            <b>{result.name}</b>: {result.saved} photo(s) accepted, total samples
            now {result.total_samples}
          </p>
          <ul>
            {result.results.map((r, i) => (
              <li key={i}>
                {r.file}: {r.status}
              </li>
            ))}
          </ul>
        </div>
      )}

      <h2>Enrolled employees</h2>
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Samples</th>
          </tr>
        </thead>
        <tbody>
          {enrolled.length === 0 ? (
            <tr>
              <td colSpan="2" className="empty">
                Nobody enrolled yet
              </td>
            </tr>
          ) : (
            enrolled.map((p) => (
              <tr key={p.name}>
                <td>{p.name}</td>
                <td>{p.samples}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}