import React from "react";
import { Link } from "react-router-dom";
import TypingText from "../components/TypingText"; // Adjust path if needed

// This component is responsible for rendering the home page
export default function HomePage() {
  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="relative w-full max-w-screen-lg min-h-screen flex flex-col items-center justify-center text-center">

        {/* Home Page Content */}
        <TypingText text="Welcome to PACE Bot" speed={80} />

        <div className="flex gap-6">
          <Link to="/login">
            <button className="w-36 bg-[#01362D] text-white px-6 py-3 rounded-2xl hover:bg-green-700 transition shadow-md">
              Login
            </button>
          </Link>
          <Link to="/register">
            <button className="w-36 bg-[#01362D] text-white px-6 py-3 rounded-2xl hover:bg-green-700 transition shadow-md">
              Register
            </button>
          </Link>
        </div>
      </div>
    </div>
  );
}
