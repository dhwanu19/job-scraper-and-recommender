import React from 'react';

// This component is responsible for rendering the chat input field
export default function ChatInput({ inputValue, isLoading, onChange, onKeyDown }) {
  return (
    <footer className="px-6 py-4">
      <div className="flex justify-center">
        <input
          className={`w-[600px] h-[50px] rounded-3xl px-4 py-2 bg-[#044e36] text-white text-center border-0 focus:outline-none text-lg ${
            isLoading ? 'opacity-50 cursor-not-allowed' : ''
          }`}
          type="text"
          placeholder={isLoading ? "Waiting for response..." : "Type your message..."}
          value={inputValue}
          onChange={onChange}
          onKeyDown={onKeyDown}
          disabled={isLoading}
        />
      </div>
    </footer>
  );
}
