import React, { useState } from 'react';
import { useNavigate } from "react-router-dom";
import { register } from "../../services/apiService";

// This component is responsible for rendering the registration page
export default function RegisterPage() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [message, setMessage] = useState('');
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    // Function to check if the password is valid
    const checkValidPassword = (pass) => {
      const validLen = pass.length >= 8 && pass.length <= 20;
      const passHasNum = /\d/.test(pass);
      return validLen && passHasNum;
    }

    // Function to handle the registration process
    const handleRegister = async (e) => {
        e.preventDefault();
        if (password !== confirmPassword) {
          setMessage("Passwords do not match.");
          return;
        }

        if (!checkValidPassword(password)) {
          setMessage("Password must be 8-20 characters and include at least one number.");
          return;
        }

        setLoading(true);
        setMessage('');

        try {
            const data = await register({ email, password });
              setMessage(data.message || 'Registration successful!');
              setTimeout(() => navigate("/login"), 3000);
        } catch (error) {
            setMessage(error.message || 'Registration was unsuccessful!');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex items-center justify-center min-h-screen">
          <div className="relative w-full max-w-screen-lg min-h-screen flex items-center justify-center">

            {/* Register Form */}
            <div className="bg-transparent text-center">
              <h2 className="text-4xl font-bold mb-6 pb-10 mt-[-100px] text-[#02382E]">Sign Up</h2>
              <form
                onSubmit={handleRegister}
                className="flex flex-col items-center gap-4"
              >
                <input
                  type="email"
                  placeholder="Email address"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="w-80 px-4 py-2 bg-white border border-gray-400 rounded-2xl shadow-md focus:outline-none focus:ring-2 focus:ring-green-500"
                />

                <input
                  type="password"
                  placeholder="Create Password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-80 px-4 py-2 bg-white border border-gray-400 rounded-2xl shadow-md focus:outline-none focus:ring-2 focus:ring-green-500"
                />

                <input
                  type="password"
                  placeholder="Retype Password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                  className="w-80 px-4 py-2 bg-white border border-gray-400 rounded-2xl shadow-md focus:outline-none focus:ring-2 focus:ring-green-500"
                />

                <button
                  type="submit"
                  className="w-80 bg-[#01362D] text-white px-6 py-3 rounded-2xl hover:bg-green-700 transition shadow-md"
                  disabled={loading}
                >
                  {loading ? "Registering..." : "Continue"}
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
                Already have an account?{" "}
                <span
                  onClick={() => navigate("/login")}
                  className="text-green-900 font-semibold cursor-pointer hover:underline"
                >
                  Log In
                </span>
              </div>
            </div>
          </div>
        </div>
      );
}
