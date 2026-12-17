import { useEffect, useState } from "react";
import "./App.css";
import Enroll from "./Enroll";

const API = "http://127.0.0.1:8000";

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function Attendance() {
  const [date, setDate] = useState(new Date().toLocaleDateString("en-CA"));
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const res = await fetch(`${API}/attendance?date=${date}`);
        setRows(await res.json());
        setError("");
      } catch {
        setError("Cannot reach the API. Is uvicorn running?");
      }
    }
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, [date]);

  return (
    <div className="page">
      <div className="top">
        <h1>Office Attendance</h1>
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </div>

      {error && <p className="error">{error}</p>}

      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>In time</th>
            <th>Last seen</th>
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan="3" className="empty">
                No attendance for this date
              </td>
            </tr>
          ) : (
            rows.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td>{formatTime(r.in_time)}</td>
                <td>{formatTime(r.last_seen)}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}



export default function App() {
  const [tab, setTab] = useState("attendance");
  return (
    <>
      <div className="tabs">
        <button
          className={tab === "attendance" ? "active" : ""}
          onClick={() => setTab("attendance")}
        >
          Attendance
        </button>
        <button
          className={tab === "enroll" ? "active" : ""}
          onClick={() => setTab("enroll")}
        >
          Enroll employee
        </button>
      </div>
      {tab === "attendance" ? <Attendance /> : <Enroll />}
    </>
  );
}