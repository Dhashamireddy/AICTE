import { useEffect, useState } from "react";
import StatusBadge from "./StatusBadge.jsx";
import { getHealth } from "../services/api.js";

export default function Footer() {
  const [status, setStatus] = useState({ state: "loading", message: "Checking backend..." });

  useEffect(() => {
    getHealth()
      .then(() => setStatus({ state: "ok", message: "System online" }))
      .catch((error) => {
        console.error("Health check failed:", error);
        setStatus({ state: "error", message: "Backend not reachable" });
      });
  }, []);

  return (
    <footer className="footer">
      <div className="container footer-inner">
        <p className="footer-disclaimer">
          <strong>Academic assistance prototype.</strong> This is not an official AICTE approval
          system and does not make approval decisions. Always confirm requirements with the
          official AICTE handbook.
        </p>
        <StatusBadge state={status.state} message={status.message} />
      </div>
    </footer>
  );
}