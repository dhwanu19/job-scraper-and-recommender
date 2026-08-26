import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { forgotPasswordRequest } from "../../services/apiService";

// This component is responsible for rendering the forgot password page
export default function ForgotPasswordPage() {
    const [email, setEmail] = useState("");
    const [message, setMessage] = useState("");
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            await forgotPasswordRequest(email);
            setMessage("A reset link has been sent to your email.");
            setTimeout(() => navigate("/login"), 5000);
          } catch (error) {
            setMessage("An error occurred. Please try again later.", error);
          }
    }

    return (
        <div className="min-h-screen flex items-center justify-center">
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <h2 className="text-2xl">Forgot Password</h2>
            <input
              type="email"
              placeholder="Enter your email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="p-2 border rounded"
            />
            <button type="submit" className="bg-blue-500 text-white p-2 rounded">
              Send Reset Link
            </button>
            {message && <p>{message}</p>}
          </form>
        </div>
      );
}   