import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../../services/apiService";

// This component is responsible for rendering the login page
export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
  
    try {
      const data = await login({ email, password });

      localStorage.setItem("token", data.access_token);
      navigate("/chat");
    } catch (error) {
      if (error.message === "Email is not verified. Please verify email") {
        setMessage("Email is not verified. Please verify your email and try again!");
      } else if (error.message === "Invalid credentials") {
        setMessage("Incorrect credentials. Please try again!");
      } else {
        setMessage("Login failed. Please try again.");
      }
    }
  };

  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="relative w-full max-w-screen-lg min-h-screen flex items-center justify-center">

        {/* Login Form */}
        <div className="bg-transparent text-center">
          <h2 className="text-4xl font-bold mb-6 pb-10 mt-[-100px] text-[#02382E]">Log In</h2>
          <form
            onSubmit={handleLogin}
            className="flex flex-col items-center gap-4"
          >
            <input
              type="email"
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-80 px-4 py-2 bg-white border border-green-900 rounded-2xl shadow-md focus:outline-none focus:ring-2 focus:ring-green-500"
            />

            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-80 px-4 py-2 bg-white border border-green-900 rounded-2xl shadow-md focus:outline-none focus:ring-2 focus:ring-green-500"
            />

            <p className="text-xs text-gray-600 w-full text-left">
              <button 
                type="button"
                onClick={() => navigate("/forgot-password")} 
                className="underline text-black hover:text-green-800"
                style={{ backgroundColor: 'transparent' }}
              >
                Forgot password?
              </button>
            </p>

            <button
              type="submit"
              className="w-80 text-white px-6 py-3 rounded-2xl hover:bg-green-700 transition shadow-md"
            >
              Continue
            </button>
          </form>

          {message && (
            <p
              className={`mt-4 text-sm ${
                message.includes("success") ? "text-green-600" : "text-red-600"
              }`}
            >
              {message}
            </p>
          )}

          <div className="mt-4 text-sm">
            Don't have an account?{" "}
            <span
              onClick={() => navigate("/register")}
              className="text-green-900 font-semibold cursor-pointer hover:underline"
            >
              Sign Up
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
