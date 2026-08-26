import React from 'react';
import MarkdownCode from './MarkdownCode';
import JobCard from '../../components/JobCard';

// This component is responsible for rendering individual chat messages
export default function ChatMessage({ msg, onFollowUpClick, onJobClick }) {
  const isUser = msg.role === 'user';
  return (
    <div className="mb-4">
      <div
        className={`px-4 py-2 rounded max-w-full overflow-hidden ${
          isUser ? 'bg-blue-500 text-white float-right' : 'bg-[#024f36] text-white float-left'
        }`}
        style={{ display: 'inline-block', textAlign: 'left' }}
      >
        {isUser ? (
          <div>{msg.text}</div>
        ) : (
          <MarkdownCode content={msg.text} />
        )}
      </div>
      <div style={{ clear: 'both' }} />
      
      {/* Render follow-up buttons if they exist */}
      {!isUser && msg.followUps && msg.followUps.length > 0 && (
        <div className="mt-2 flex flex-wrap justify-start gap-2">
          {msg.followUps.map((question, index) => (
            <button
              key={index}
              onClick={() => onFollowUpClick(question)}
              className="bg-[#036b4a] text-white px-3 py-1 rounded-full text-sm hover:bg-[#024f36] transition-colors"
            >
              {question}
            </button>
          ))}
        </div>
      )}
      {/* Render job recommendations if they exist */}
      {!isUser && msg.jobRecommendations && msg.jobRecommendations.length > 0 && (
        <div className="mt-3 space-y-3">
          {msg.jobRecommendations.map((job, index) => (
            <JobCard key={index} job={job} onTellMeMore={onJobClick} />
          ))}
        </div>
      )}
    </div>
  );
}
