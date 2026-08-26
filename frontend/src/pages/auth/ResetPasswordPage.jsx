// src/pages/ResetPasswordPage.jsx
import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { resetPassword } from "../../services/apiService";

function useQuery() {
  return new URLSearchParams(useLocation().search);
}

// This component is responsible for rendering the reset password page
export default function ResetPasswordPage() {
  const query = useQuery();
  const navigate = useNavigate();
  const token = query.get("token");
  const email = query.get("email");

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      setMessage("Passwords do not match");
      return;
    }

    try {
      await resetPassword({ email, token, newPassword });
      localStorage.removeItem("token");
      setMessage("Password reset successful! Redirecting to login...");
      setTimeout(() => navigate("/login"), 3000);
    } catch (error) {
      setMessage(error.message || "Reset failed");
    }
  };

  // If token or email are missing show an error
  if (!token || !email) {
    return <p>Invalid reset link.</p>;
  }

  return (
    <div className="min-h-screen flex items-center justify-center">
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <h2 className="text-2xl">Reset Password</h2>
        <input
          type="password"
          placeholder="Enter new password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          required
          className="p-2 border rounded"
        />
        <input
          type="password"
          placeholder="Confirm new password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
          className="p-2 border rounded"
        />
        <button type="submit" className="bg-green-500 text-white p-2 rounded">
          Reset Password
        </button>
        {message && <p>{message}</p>}
      </form>
    </div>
  );
}
