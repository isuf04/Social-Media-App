import { useEffect, useState } from "react";

import axiosClient from "../api/axiosClient";

export default function HomePage() {
  const [backendStatus, setBackendStatus] = useState("checking");

  useEffect(() => {
    let cancelled = false;

    axiosClient
      .get("/health/")
      .then((response) => {
        if (!cancelled) setBackendStatus(response.data.status);
      })
      .catch(() => {
        if (!cancelled) setBackendStatus("unreachable");
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const statusColor =
    backendStatus === "ok"
      ? "text-green-600"
      : backendStatus === "unreachable"
        ? "text-red-600"
        : "text-gray-500";

  return (
    <section>
      <h1 className="text-2xl font-semibold">Welcome to MiniSocial</h1>
      <p className="mt-2 text-gray-600">
        The feed, profiles and posts will appear here as the project grows.
      </p>

      <div className="mt-6 rounded-lg border border-gray-200 bg-white p-4">
        <p className="text-sm text-gray-500">Backend connection</p>
        <p className={`mt-1 font-medium ${statusColor}`}>
          {backendStatus === "ok"
            ? "Connected — Django API is responding"
            : backendStatus === "unreachable"
              ? "Django API is not reachable"
              : "Contacting Django API…"}
        </p>
      </div>
    </section>
  );
}
