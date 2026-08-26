import React from "react";

// This component is responsible for rendering the error modal
export default function ErrorModal({ message, onClose }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      onClick={onClose}        
    >
      <div
        className="bg-white rounded-lg shadow-lg p-6 max-w-sm w-full"
        onClick={e => e.stopPropagation()}  
      >
        <h2 className="text-xl font-bold text-[#B91C1C] mb-4">Error</h2>
        <p className="text-gray-800 font-semibold text-red">{message}</p>
      </div>
    </div>
  );
}