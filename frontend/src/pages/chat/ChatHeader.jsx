import React from 'react'; 

// This component is responsible for rendering the chat header
export default function ChatHeader({ conversationId }) {
  return (
    <header className="relative px-6 py-4 grid grid-cols-3 items-center bg-white">
      <div></div>
      <div className="text-center">
        <h1 className="text-4xl font-bold text-[#02362d]">PACE BOT</h1>
        {conversationId && (
          <p className="text-sm text-gray-500">
            Conversation ID: {conversationId}
          </p>
        )}
      </div>
      <div></div>
    </header>
  );
}