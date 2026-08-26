import React, { useEffect, useState, useRef } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { verifyEmail } from "../../services/apiService";

//This component is responsible for rendering the email verification page
export default function VerifyEmailPage() {
  const navigate = useNavigate();
  const query = new URLSearchParams(useLocation().search);
  const token = query.get("token");
  const email = query.get("email");
  const [message, setMessage] = useState("Verifying email...");
  const hasRun = useRef(false); // prevent double-run

  useEffect(() => {
    if (hasRun.current) return;
    hasRun.current = true;

    if (!token || !email) {
      setMessage("Invalid verification link.");
      return;
    }

    const verify = async () => {
      try {
        const data = await verifyEmail({ token, email });
        if (data.message === "Email verification successful") {
          setMessage("Email verified successfully!");
          setTimeout(() => navigate("/login"), 3000);
        } else {
          setMessage("Unexpected response from server.");
        }
      } catch (error) {
        console.error("Verification error:", error);
        setMessage("An error occurred. Please try again later.");
        setTimeout(() => navigate("/login"), 3000);
      }
    };

    verify();
  }, [token, email, navigate]);

  return (
    <div style={{ maxWidth: 600, margin: "auto", padding: 20, textAlign: "center" }}>
      <h2>Email Verification</h2>
      <p>{message}</p>
      <p>Redirecting to login page - please hold...</p>
    </div>
  );
}
